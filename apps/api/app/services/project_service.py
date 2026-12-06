"""Project service: CRUD, lifecycle transitions, membership and approvals."""

from app.core.constants import AuditAction, ProjectStatus
from app.core.exceptions import AlreadyExistsError, NotFoundError, WorkflowError
from app.core.logging import get_logger
from app.models.project import Project
from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.project_repository import project_repository
from app.repositories.user_repository import user_repository
from app.workflows import approval_workflow, project_workflow

logger = get_logger(__name__)


class ProjectService:
    # --- Queries -----------------------------------------------------------

    def list_projects(self, db, *, page: int, size: int, status: str | None = None,
                      priority: str | None = None, owner_id: int | None = None,
                      search: str | None = None):
        if search:
            projects = project_repository.search(db, search)
            filtered = [
                p for p in projects
                if (status is None or p.status == status)
                and (priority is None or p.priority == priority)
                and (owner_id is None or p.owner_id == owner_id)
            ]
            total = len(filtered)
            start = (page - 1) * size
            return filtered[start : start + size], total
        filters = {"status": status, "priority": priority, "owner_id": owner_id}
        return project_repository.get_multi(db, page=page, size=size, filters=filters, order_by="-created_at")

    def get_project(self, db, project_id: int) -> Project:
        project = project_repository.get(db, project_id)
        if project is None:
            raise NotFoundError(f"Project {project_id} not found")
        return project

    def list_for_user(self, db, user: User) -> list[Project]:
        return project_repository.list_for_user(db, user.id)

    def overdue_projects(self, db) -> list[Project]:
        return project_repository.overdue(db)

    # --- Mutations ------------------------------------------------------------

    def create_project(self, db, data, *, actor: User, ip: str | None = None, user_agent: str | None = None) -> Project:
        code = self._resolve_code(db, data.name, data.code)
        project = project_repository.create(
            db,
            {
                "name": data.name.strip(),
                "code": code,
                "description": data.description,
                "priority": data.priority.value,
                "budget": data.budget,
                "progress": data.progress,
                "start_date": data.start_date,
                "due_date": data.due_date,
                "owner_id": actor.id,
            },
        )
        for member_id in dict.fromkeys(data.member_ids):
            member = user_repository.get(db, member_id)
            if member is not None:
                project_repository.add_member(db, project, member)

        project_workflow.on_created(db, project, actor=actor, ip=ip, user_agent=user_agent)
        logger.info("Project created: %s (%s)", project.name, project.code)
        return project

    def update_project(self, db, project_id: int, data, *, actor: User,
                       ip: str | None = None, user_agent: str | None = None) -> Project:
        project = self.get_project(db, project_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            raise WorkflowError("No changes provided")

        new_status = changes.pop("status", None)
        if new_status is not None:
            project_workflow.validate_transition(project.status, new_status.value)

        if "progress" in changes and project.status not in (
            ProjectStatus.ACTIVE.value, ProjectStatus.DRAFT.value, ProjectStatus.ON_HOLD.value
        ):
            raise WorkflowError("Progress can only be updated on draft, active or on-hold projects")

        old_status = project.status
        project = project_repository.update(db, db_obj=project, data=changes)
        if new_status is not None:
            project_workflow.on_status_changed(
                db, project, old_status=old_status, new_status=new_status.value,
                actor=actor, ip=ip, user_agent=user_agent,
            )
        else:
            audit_repository.log(
                db,
                action=AuditAction.PROJECT_UPDATED.value,
                resource_type="project",
                resource_id=project.id,
                user_id=actor.id,
                ip_address=ip,
                detail={"changed": sorted(changes)},
            )
        return project

    def delete_project(self, db, project_id: int, *, actor: User, ip: str | None = None) -> None:
        project = self.get_project(db, project_id)
        if project.status not in (ProjectStatus.DRAFT.value, ProjectStatus.ARCHIVED.value):
            raise WorkflowError("Only draft or archived projects can be deleted — archive it first")
        audit_repository.log(
            db,
            action=AuditAction.PROJECT_DELETED.value,
            resource_type="project",
            resource_id=project.id,
            user_id=actor.id,
            ip_address=ip,
            detail={"code": project.code, "name": project.name},
        )
        project_repository.remove(db, entity_id=project.id)

    # --- Membership ---------------------------------------------------------------

    def add_member(self, db, project_id: int, data, *, actor: User, ip: str | None = None) -> Project:
        project = self.get_project(db, project_id)
        member = user_repository.get(db, data.user_id)
        if member is None:
            raise NotFoundError(f"User {data.user_id} not found")
        if member in project.members:
            raise WorkflowError(f"{member.full_name} is already a member of this project")
        project_repository.add_member(db, project, member, role=data.role)
        audit_repository.log(
            db,
            action=AuditAction.PROJECT_MEMBER_ADDED.value,
            resource_type="project",
            resource_id=project.id,
            user_id=actor.id,
            ip_address=ip,
            detail={"member_id": member.id, "member_name": member.full_name},
        )
        return project

    def remove_member(self, db, project_id: int, user_id: int, *, actor: User, ip: str | None = None) -> None:
        project = self.get_project(db, project_id)
        if user_id == project.owner_id:
            raise WorkflowError("The project owner cannot be removed — transfer ownership first")
        removed = project_repository.remove_member(db, project, user_id)
        if not removed:
            raise NotFoundError(f"User {user_id} is not a member of project {project_id}")
        audit_repository.log(
            db,
            action=AuditAction.PROJECT_MEMBER_REMOVED.value,
            resource_type="project",
            resource_id=project.id,
            user_id=actor.id,
            ip_address=ip,
            detail={"member_id": user_id},
        )

    # --- Approval lifecycle -----------------------------------------------------------

    def submit_approval(self, db, project_id: int, *, actor: User, ip: str | None = None,
                        user_agent: str | None = None) -> Project:
        project = self.get_project(db, project_id)
        approval_workflow.submit(db, project, actor=actor, ip=ip, user_agent=user_agent)
        return project

    def decide_approval(self, db, project_id: int, decision, *, actor: User,
                        ip: str | None = None, user_agent: str | None = None) -> Project:
        project = self.get_project(db, project_id)
        approval_workflow.decide(db, project, approved=decision.approved, comment=decision.comment,
                                 actor=actor, ip=ip, user_agent=user_agent)
        return project

    # --- Internals -----------------------------------------------------------------------

    def _resolve_code(self, db, name: str, code: str | None) -> str:
        """Use the supplied code (must be free) or derive a unique one from the name."""
        candidate = code or "".join(ch for ch in name.upper() if ch.isalnum())[:10] or "PROJECT"
        candidate = candidate.upper()
        if code and project_repository.get_by_code(db, candidate) is not None:
            raise AlreadyExistsError(f"Project code {candidate} is already in use")
        final_code, suffix = candidate, 1
        while project_repository.get_by_code(db, final_code) is not None:
            suffix += 1
            final_code = f"{candidate[:24]}-{suffix}"
        return final_code


project_service = ProjectService()

"""Project endpoints: CRUD, membership, approval lifecycle."""

from fastapi import APIRouter, status

from app.api.v1.dependencies import (
    DB,
    CurrentUser,
    Pagination,
    RequireProjectsApprove,
    RequireProjectsRead,
    RequireProjectsWrite,
)
from app.schemas.common import Message, Paginated, paginate
from app.schemas.project import (
    ApprovalDecision,
    MemberAdd,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
)
from app.services.project_service import project_service

router = APIRouter()


@router.get("", response_model=Paginated[ProjectOut], summary="List / search projects")
def list_projects(db: DB, page: Pagination, actor: RequireProjectsRead,
                  status_filter: str | None = None, priority: str | None = None,
                  owner_id: int | None = None, q: str | None = None) -> Paginated[ProjectOut]:
    projects, total = project_service.list_projects(
        db, page=page.page, size=page.size, status=status_filter,
        priority=priority, owner_id=owner_id, search=q,
    )
    return paginate([ProjectOut.from_model(p) for p in projects], page.page, page.size, total)


@router.get("/overdue", response_model=list[ProjectOut], summary="Projects past their due date")
def overdue_projects(db: DB, actor: RequireProjectsRead) -> list[ProjectOut]:
    return [ProjectOut.from_model(p) for p in project_service.overdue_projects(db)]


@router.get("/mine", response_model=list[ProjectOut], summary="Projects owned by or shared with me")
def my_projects(db: DB, actor: CurrentUser) -> list[ProjectOut]:
    return [ProjectOut.from_model(p) for p in project_service.list_for_user(db, actor)]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED,
             summary="Create a project")
def create_project(payload: ProjectCreate, db: DB, actor: RequireProjectsWrite) -> ProjectOut:
    project = project_service.create_project(db, payload, actor=actor)
    return ProjectOut.from_model(project)


@router.get("/{project_id}", response_model=ProjectOut, summary="Get a project")
def get_project(project_id: int, db: DB, actor: RequireProjectsRead) -> ProjectOut:
    return ProjectOut.from_model(project_service.get_project(db, project_id))


@router.patch("/{project_id}", response_model=ProjectOut, summary="Update a project")
def update_project(project_id: int, payload: ProjectUpdate, db: DB,
                   actor: RequireProjectsWrite) -> ProjectOut:
    project = project_service.update_project(db, project_id, payload, actor=actor)
    return ProjectOut.from_model(project)


@router.delete("/{project_id}", response_model=Message, summary="Delete a draft/archived project")
def delete_project(project_id: int, db: DB, actor: RequireProjectsWrite) -> Message:
    project_service.delete_project(db, project_id, actor=actor)
    return Message(message="Project deleted")


@router.post("/{project_id}/members", response_model=ProjectOut, summary="Add a member")
def add_member(project_id: int, payload: MemberAdd, db: DB, actor: RequireProjectsWrite) -> ProjectOut:
    project = project_service.add_member(db, project_id, payload, actor=actor)
    return ProjectOut.from_model(project)


@router.delete("/{project_id}/members/{user_id}", response_model=Message, summary="Remove a member")
def remove_member(project_id: int, user_id: int, db: DB, actor: RequireProjectsWrite) -> Message:
    project_service.remove_member(db, project_id, user_id, actor=actor)
    return Message(message="Member removed")


@router.post("/{project_id}/submit-approval", response_model=ProjectOut,
             summary="Submit a draft project for approval")
def submit_approval(project_id: int, db: DB, actor: RequireProjectsWrite) -> ProjectOut:
    project = project_service.submit_approval(db, project_id, actor=actor)
    return ProjectOut.from_model(project)


@router.post("/{project_id}/approval", response_model=ProjectOut,
             summary="Approve or reject a pending project (manager/admin)")
def decide_approval(project_id: int, payload: ApprovalDecision, db: DB,
                    actor: RequireProjectsApprove) -> ProjectOut:
    project = project_service.decide_approval(db, project_id, payload, actor=actor)
    return ProjectOut.from_model(project)

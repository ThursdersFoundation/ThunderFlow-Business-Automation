"""Domain constants: enums, pagination limits and cached setting keys."""

from enum import Enum


class Role(str, Enum):
    """User roles, from most to least privileged."""

    ADMIN = "admin"
    MANAGER = "manager"
    MEMBER = "member"
    VIEWER = "viewer"


class ProjectStatus(str, Enum):
    """Project lifecycle states (see ``workflows/project_workflow.py`` for transitions)."""

    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ProjectPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NotificationType(str, Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    PROJECT = "project"
    APPROVAL = "approval"
    ANNOUNCEMENT = "announcement"


class AuditAction(str, Enum):
    """Canonical audit log actions used across services."""

    USER_REGISTERED = "user.registered"
    USER_LOGIN = "user.login"
    USER_LOGOUT = "user.logout"
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DEACTIVATED = "user.deactivated"
    PASSWORD_CHANGED = "user.password_changed"
    PROJECT_CREATED = "project.created"
    PROJECT_UPDATED = "project.updated"
    PROJECT_STATUS_CHANGED = "project.status_changed"
    PROJECT_DELETED = "project.deleted"
    PROJECT_MEMBER_ADDED = "project.member_added"
    PROJECT_MEMBER_REMOVED = "project.member_removed"
    PROJECT_APPROVAL_SUBMITTED = "project.approval_submitted"
    PROJECT_APPROVED = "project.approved"
    PROJECT_REJECTED = "project.rejected"
    SETTING_UPDATED = "setting.updated"
    ANNOUNCEMENT_SENT = "announcement.sent"


# --- Pagination -----------------------------------------------------------
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# --- Notifications that also trigger an email dispatch ---------------------
EMAIL_NOTIFICATION_TYPES = {NotificationType.APPROVAL.value, NotificationType.ANNOUNCEMENT.value}

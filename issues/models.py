"""Plain-Python OOP models for DevTrack (no Django ORM, data lives in JSON files)."""
from abc import ABC, abstractmethod
from datetime import datetime

VALID_STATUSES = ('open', 'in_progress', 'resolved', 'closed')
VALID_PRIORITIES = ('low', 'medium', 'high', 'critical')


class BaseEntity(ABC):
    """Abstract base class: every entity must be able to validate itself."""

    @abstractmethod
    def validate(self):
        """Raise ValueError with a readable message if the entity is invalid."""

    def to_dict(self):
        """Return all instance attributes as a JSON-serialisable dict."""
        return dict(self.__dict__)


class Reporter(BaseEntity):
    def __init__(self, id, name, email, team):
        self.id = id
        self.name = name
        self.email = email
        self.team = team

    def validate(self):
        if not isinstance(self.id, int) or isinstance(self.id, bool):
            raise ValueError('ID must be an integer')
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError('Name cannot be empty')
        if not isinstance(self.email, str) or '@' not in self.email:
            raise ValueError('Invalid email')
        if not isinstance(self.team, str) or not self.team.strip():
            raise ValueError('Team cannot be empty')


class Issue(BaseEntity):
    def __init__(self, id, title, description, status, priority, reporter_id,
                 created_at=None):
        self.id = id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id  # 1:many - the Issue stores the Reporter's id
        self.created_at = created_at or str(datetime.now())

    def validate(self):
        if not isinstance(self.id, int) or isinstance(self.id, bool):
            raise ValueError('ID must be an integer')
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError('Title cannot be empty')
        if not isinstance(self.description, str):
            raise ValueError('Description must be a string')
        if self.status not in VALID_STATUSES:
            raise ValueError(
                f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}")
        if self.priority not in VALID_PRIORITIES:
            raise ValueError(
                f"Invalid priority. Must be one of: {', '.join(VALID_PRIORITIES)}")
        if not isinstance(self.reporter_id, int) or isinstance(self.reporter_id, bool):
            raise ValueError('reporter_id must be an integer')

    def describe(self):
        return f"{self.title} [{self.priority}]"


class CriticalIssue(Issue):
    def describe(self):
        return f"[URGENT] {self.title} — needs immediate attention"


class LowPriorityIssue(Issue):
    def describe(self):
        return f"{self.title} — low priority, handle when free"

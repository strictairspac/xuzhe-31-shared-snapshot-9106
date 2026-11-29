from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"


class Status(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class OrderStatus(StrEnum):
    OPEN = "open"
    PUBLISHED = "published"


class Book(StrEnum):
    FIRST = "first"
    SECOND = "second"


class Action(StrEnum):
    NEW_INPUT = "input.created"
    QUEUE = "run.queued"
    COMPLETE = "run.finished"
    ORDER_OPEN = "order.opened"
    ORDER_CONFIRM = "order.confirmed"
    ORDER_PUBLISH = "order.published"


WRITERS = frozenset({Role.ADMIN, Role.OPERATOR})
LEASE_MS = 60_000
MAX_ATTEMPTS = 3

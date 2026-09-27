"""Context variables for request-scoped logging context.

Middleware will populate these for the duration of a request so logging
handlers can include `request_path` and `user_id` when persisting logs.
"""
from contextvars import ContextVar

request_path_var: ContextVar[str | None] = ContextVar("request_path", default=None)
user_id_var: ContextVar[int | None] = ContextVar("user_id", default=None)

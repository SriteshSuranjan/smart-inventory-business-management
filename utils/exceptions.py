# These are our own error types (not Python's built-in ones).
# Why? So the rest of the app can do: except ValidationError
# and show a friendly message instead of a scary crash.

class AppError(Exception):
    """Parent of all app errors. Catch this to catch any of ours."""


class ValidationError(AppError):
    """User typed something invalid, e.g. empty SKU or price = -5."""


class NotFoundError(AppError):
    """We looked in the database and that product / row is not there."""


class InsufficientStockError(AppError):
    """Sale asked for more units than we currently have in stock."""
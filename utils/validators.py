# Small helper functions that check user input BEFORE we save to SQLite.
# If something is wrong, we "raise" ValidationError (defined in exceptions.py).

from utils.exceptions import ValidationError


def require_non_empty(value: str, field: str) -> str:
    """
    Reject blank text like "" or "   ".
    field is only used in the error message, e.g. "SKU cannot be empty."
    Returns the text with extra spaces removed.
    """
    if value is None or not str(value).strip():
        raise ValidationError(f"{field} cannot be empty.")
    return str(value).strip()


def require_positive_number(value, field: str, allow_zero: bool = False) -> float:
    """
    Turn input into a float (decimal number).
    allow_zero=True  → 0 is OK, negatives are not  (good for prices)
    allow_zero=False → must be > 0                 (good for quantities)
    """
    try:
        number = float(value)
    except (TypeError, ValueError):
        # float("abc") fails — we turn that into our own error
        raise ValidationError(f"{field} must be a number.")

    if allow_zero:
        if number < 0:
            raise ValidationError(f"{field} cannot be negative.")
    elif number <= 0:
        raise ValidationError(f"{field} must be greater than 0.")

    return number


def require_positive_int(value, field: str, allow_zero: bool = False) -> int:
    """
    Same idea as require_positive_number, but the value must be a whole
    number (5 is OK, 5.5 is not). Used for quantities and reorder levels.
    """
    number = require_positive_number(value, field, allow_zero=allow_zero)
    if int(number) != number:
        raise ValidationError(f"{field} must be a whole number.")
    return int(number)
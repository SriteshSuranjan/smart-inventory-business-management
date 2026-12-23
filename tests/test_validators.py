# tests/test_validators.py
# These tests do not need a database — they only check helper functions.

import pytest

from utils.exceptions import ValidationError
from utils.validators import require_non_empty, require_positive_int, require_positive_number


def test_require_non_empty_trims_spaces():
    assert require_non_empty("  abc  ", "Name") == "abc"


def test_require_non_empty_rejects_blank():
    with pytest.raises(ValidationError):
        require_non_empty("  ", "Name")


def test_require_positive_number_accepts_decimal():
    assert require_positive_number("12.5", "Price") == 12.5


def test_require_positive_number_rejects_negative():
    with pytest.raises(ValidationError):
        require_positive_number(-1, "Price")


def test_require_positive_int_allows_zero_when_asked():
    assert require_positive_int(0, "Reorder", allow_zero=True) == 0


def test_require_positive_int_rejects_decimal():
    with pytest.raises(ValidationError):
        require_positive_int(1.5, "Qty")
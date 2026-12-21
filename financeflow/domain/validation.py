"""Parsing and validation of raw user input."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from financeflow.config import MAX_NOTE_LENGTH
from financeflow.domain.entities import MONEY_QUANTUM
from financeflow.domain.errors import ValidationError

DATE_FORMAT = "%d.%m.%Y"
MAX_AMOUNT = Decimal("1000000000")

_AMOUNT_HINT = 'amount_invalid'


def parse_amount(raw_value: str) -> Decimal:
    cleaned = raw_value.strip().replace(" ", "").replace("\u00a0", "").replace(",", ".")
    if not cleaned:
        raise ValidationError('amount_required')

    try:
        amount = Decimal(cleaned)
    except InvalidOperation as error:
        raise ValidationError(_AMOUNT_HINT) from error

    if not amount.is_finite():
        raise ValidationError(_AMOUNT_HINT)
    if amount <= 0:
        raise ValidationError('amount_invalid')
    if amount > MAX_AMOUNT:
        raise ValidationError('amount_max')

    try:
        rounded_amount = amount.quantize(MONEY_QUANTUM)
    except InvalidOperation as error:
        raise ValidationError('amount_invalid') from error
    if rounded_amount != amount:
        raise ValidationError('amount_invalid')
    return rounded_amount


def parse_date(raw_value: str) -> date:
    try:
        return datetime.strptime(raw_value.strip(), DATE_FORMAT).date()
    except ValueError as error:
        raise ValidationError('date_invalid') from error


def validate_note(raw_value: str) -> str:
    note = raw_value.strip()
    if len(note) > MAX_NOTE_LENGTH:
        raise ValidationError('note_long')
    return note

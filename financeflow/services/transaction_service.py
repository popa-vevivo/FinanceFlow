"""Transaction use cases: validate raw input, enforce rules, delegate storage."""

from financeflow.data.repository import CategoryRepository, TransactionRepository
from financeflow.domain.entities import NewTransaction, Transaction, TransactionType, YearMonth
from financeflow.domain.errors import ValidationError
from financeflow.domain.validation import parse_amount, parse_date, validate_note
from functools import wraps


def _protect_reserved(method):
    @wraps(method)
    def guarded(self, *args, **kwargs):
        if self._goals is None:
            return method(self, *args, **kwargs)
        with self._goals.connection:
            self._goals.connection.execute('BEGIN IMMEDIATE')
            return method(self, *args, **kwargs)
    return guarded


class TransactionService:
    def __init__(
        self,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        goals=None,
    ) -> None:
        self._transactions = transactions
        self._categories = categories
        self._goals = goals

    @_protect_reserved
    def add_transaction(
        self,
        kind: TransactionType,
        raw_amount: str,
        category_id: int,
        raw_date: str,
        raw_note: str,
    ) -> Transaction:
        amount = parse_amount(raw_amount)
        occurred_on = parse_date(raw_date)
        note = validate_note(raw_note)

        if self._goals is not None and kind is TransactionType.EXPENSE:
            balance = self._goals.balance()
            if balance.reserved > 0 and amount > balance.available:
                raise ValidationError('reserved_money')

        category = self._categories.get(category_id)
        if category is None:
            raise ValidationError('category_error')
        if category.kind is not kind:
            raise ValidationError('category_error')

        return self._transactions.add(
            NewTransaction(
                kind=kind,
                amount=amount,
                category_id=category.id,
                occurred_on=occurred_on,
                note=note,
            )
        )

    @_protect_reserved
    def delete_transaction(self, transaction_id: int) -> None:
        if self._goals is not None:
            connection = self._goals.connection
            row = connection.execute('SELECT kind,amount_minor FROM transactions WHERE id=?',
                                     (transaction_id,)).fetchone()
            balance = self._goals.balance()
            if row and row['kind'] == 'income' and balance.reserved > 0:
                from decimal import Decimal
                if Decimal(row['amount_minor']) / 100 > balance.available:
                    raise ValidationError('reserved_money')
        self._transactions.delete(transaction_id)

    def list_for_month(self, month: YearMonth) -> list[Transaction]:
        return self._transactions.list_in_range(month.first_day, month.shifted(1).first_day)

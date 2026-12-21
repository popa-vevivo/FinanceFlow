"""Savings are internal transfers: ledger total = available cash + reserved cash."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import sqlite3

from financeflow.domain.errors import NotFoundError, ValidationError
from financeflow.domain.validation import parse_amount


@dataclass(frozen=True)
class Goal:
    id: int
    name: str
    target: Decimal
    saved: Decimal

    @property
    def progress(self) -> float:
        return min(1.0, float(self.saved / self.target))


@dataclass(frozen=True)
class Balance:
    total: Decimal
    reserved: Decimal

    @property
    def available(self) -> Decimal:
        return self.total - self.reserved


class GoalService:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def balance(self) -> Balance:
        # One SQLite statement gives a consistent snapshot of both components.
        row = self.connection.execute('''
            SELECT (SELECT COALESCE(SUM(CASE WHEN kind='income' THEN amount_minor
                         ELSE -amount_minor END),0) FROM transactions) AS total,
                   (SELECT COALESCE(SUM(amount_minor),0) FROM goal_transfers) AS reserved
        ''').fetchone()
        return Balance(Decimal(row['total']) / 100, Decimal(row['reserved']) / 100)

    def list(self) -> list[Goal]:
        rows = self.connection.execute('''
            SELECT g.id,g.name,g.target_minor,COALESCE(SUM(t.amount_minor),0) AS saved
            FROM savings_goals g LEFT JOIN goal_transfers t ON t.goal_id=g.id
            GROUP BY g.id ORDER BY g.id DESC
        ''').fetchall()
        return [Goal(r['id'], r['name'], Decimal(r['target_minor']) / 100,
                     Decimal(r['saved']) / 100) for r in rows]

    def create(self, name: str, target: Decimal) -> None:
        name = name.strip()
        if not 1 <= len(name) <= 80:
            raise ValidationError('goal_name_error')
        target = parse_amount(str(target))
        with self.connection:
            self.connection.execute('INSERT INTO savings_goals(name,target_minor,created_on) VALUES(?,?,?)',
                                    (name, int(target * 100), date.today().isoformat()))

    def transfer(self, goal_id: int, amount: Decimal, *, withdraw: bool = False) -> None:
        amount = parse_amount(str(amount))
        minor = int(amount * 100)
        # Lock before checking funds so two windows cannot reserve the same money.
        with self.connection:
            self.connection.execute('BEGIN IMMEDIATE')
            row = self.connection.execute('''
                SELECT g.id,COALESCE(SUM(t.amount_minor),0) AS saved FROM savings_goals g
                LEFT JOIN goal_transfers t ON t.goal_id=g.id WHERE g.id=? AND g.archived=0 GROUP BY g.id
            ''', (goal_id,)).fetchone()
            if row is None:
                raise NotFoundError('goal_missing')
            if withdraw and minor > row['saved']:
                raise ValidationError('insufficient_goal')
            if not withdraw and amount > self.balance().available:
                raise ValidationError('insufficient_funds')
            self.connection.execute('INSERT INTO goal_transfers(goal_id,amount_minor,occurred_on) VALUES(?,?,?)',
                                    (goal_id, -minor if withdraw else minor, date.today().isoformat()))

    def delete(self, goal_id: int) -> None:
        with self.connection:
            self.connection.execute('BEGIN IMMEDIATE')
            row = self.connection.execute('SELECT id FROM savings_goals WHERE id=?', (goal_id,)).fetchone()
            if row is None:
                raise NotFoundError('goal_missing')
            saved = self.connection.execute('SELECT COALESCE(SUM(amount_minor),0) FROM goal_transfers '
                                            'WHERE goal_id=?', (goal_id,)).fetchone()[0]
            if saved:
                raise ValidationError('withdraw_first')
            # Keep the movement history for Excel, even after an empty goal is removed.
            self.connection.execute('UPDATE savings_goals SET archived=1 WHERE id=?', (goal_id,))

    def active(self) -> list[Goal]:
        archived = {r['id'] for r in self.connection.execute('SELECT id FROM savings_goals WHERE archived=1')}
        return [goal for goal in self.list() if goal.id not in archived]

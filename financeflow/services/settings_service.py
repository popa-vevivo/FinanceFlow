"""Preferences live alongside the ledger, with no credentials or subscriptions."""
import json
import sqlite3

LANGUAGES = {'ru': 'Русский', 'uz': 'O‘zbekcha', 'en': 'English', 'es': 'Español', 'de': 'Deutsch'}
CURRENCIES = ('UZS', 'USD', 'EUR', 'RUB', 'KZT')


class SettingsService:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def get(self, key: str, default: str = '') -> str:
        row = self.connection.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return row['value'] if row else default

    def set(self, key: str, value: str) -> None:
        with self.connection:
            self.connection.execute('INSERT INTO settings(key,value) VALUES(?,?) '
                                    'ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))

    @property
    def language(self) -> str:
        value = self.get('language', 'ru')
        return value if value in LANGUAGES else 'ru'

    @property
    def currency(self) -> str:
        value = self.get('currency', 'UZS')
        return value if value in CURRENCIES else 'UZS'

    @property
    def theme(self) -> str:
        value = self.get('theme', 'light')
        return value if value in ('light', 'dark') else 'light'

    def rate_cache(self) -> dict | None:
        try:
            value = json.loads(self.get('exchange_rates', '{}'))
            return value if isinstance(value, dict) else None
        except (TypeError, ValueError):
            return None

"""Free public CBU rates; all stored amounts remain in UZS."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from urllib.request import Request, urlopen

from financeflow.domain.errors import ValidationError
from financeflow.domain.validation import parse_amount
from financeflow.services.settings_service import CURRENCIES

RATES_URL = 'https://cbu.uz/ru/arkhiv-kursov-valyut/json/'
MAX_RESPONSE = 2_000_000


@dataclass(frozen=True)
class RateSnapshot:
    rates: dict[str, Decimal]  # UZS for one unit, not the inverse
    rate_date: str
    fetched_at: str

    def as_dict(self) -> dict:
        return {'rates': {k: str(v) for k, v in self.rates.items()},
                'rate_date': self.rate_date, 'fetched_at': self.fetched_at}

    @classmethod
    def from_dict(cls, data: dict) -> 'RateSnapshot':
        rates = {k: Decimal(str(data['rates'][k])) for k in CURRENCIES}
        if rates['UZS'] != 1 or any(not r.is_finite() or r <= 0 for r in rates.values()):
            raise ValueError('Invalid rate cache')
        datetime.strptime(data['rate_date'], '%Y-%m-%d')
        datetime.fromisoformat(data['fetched_at'])
        return cls(rates, data['rate_date'], data['fetched_at'])


class CurrencyService:
    def __init__(self, cache: dict | None = None):
        self.snapshot: RateSnapshot | None = None
        self.code = 'UZS'
        if cache:
            try:
                self.snapshot = RateSnapshot.from_dict(cache)
            except (KeyError, TypeError, ValueError, InvalidOperation):
                pass

    @staticmethod
    def fetch() -> RateSnapshot:
        request = Request(RATES_URL, headers={'User-Agent': 'FinanceFlow/2.0', 'Accept': 'application/json'})
        with urlopen(request, timeout=10) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError('Oversized exchange rate response')
        return CurrencyService.parse_response(json.loads(raw))

    @staticmethod
    def parse_response(rows: list[dict]) -> RateSnapshot:
        if not isinstance(rows, list):
            raise ValueError('Invalid exchange rate response')
        rates = {'UZS': Decimal(1)}
        dates = set()
        for row in rows:
            code = row.get('Ccy')
            if code not in CURRENCIES or code == 'UZS':
                continue
            nominal, rate = Decimal(str(row['Nominal'])), Decimal(str(row['Rate']))
            if not nominal.is_finite() or not rate.is_finite() or nominal <= 0 or rate <= 0:
                raise ValueError('Invalid exchange rate')
            rates[code] = rate / nominal
            dates.add(datetime.strptime(row['Date'], '%d.%m.%Y').date().isoformat())
        if set(rates) != set(CURRENCIES) or len(dates) != 1:
            raise ValueError('Incomplete or inconsistent exchange rates')
        return RateSnapshot(rates, dates.pop(), datetime.now(timezone.utc).isoformat())

    def select(self, code: str) -> None:
        if code not in CURRENCIES:
            raise ValidationError('currency_error')
        if code != 'UZS' and self.snapshot is None:
            raise ValidationError('rates_unavailable')
        self.code = code

    def rate(self, code: str | None = None) -> Decimal:
        code = code or self.code
        if code == 'UZS':
            return Decimal(1)
        if self.snapshot is None or code not in self.snapshot.rates:
            raise ValidationError('rates_unavailable')
        return self.snapshot.rates[code]

    def from_base(self, amount: Decimal) -> Decimal:
        return (amount / self.rate()).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def to_base(self, raw: str) -> Decimal:
        amount = (parse_amount(raw) * self.rate()).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        return parse_amount(str(amount))

    def format(self, amount: Decimal) -> str:
        value = self.from_base(amount)
        return f'{value:,.2f}'.replace(',', '\u00a0').replace('-', '−') + f' {self.code}'

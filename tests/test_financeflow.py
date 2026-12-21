"""Financial invariants, legacy data, exchange-rate failure and workbook contents."""
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import load_workbook
from financeflow.data.database import Database
from financeflow.data.sqlite_repository import SqliteCategoryRepository, SqliteTransactionRepository
from financeflow.domain.entities import TransactionType, YearMonth
from financeflow.domain.errors import ValidationError, NotFoundError
from financeflow.domain.validation import parse_amount
from financeflow.services.analytics_service import AnalyticsService
from financeflow.services.category_service import CategoryService
from financeflow.services.currency_service import CurrencyService, RateSnapshot
from financeflow.services.export_service import ExportService
from financeflow.services.goal_service import GoalService
from financeflow.services.i18n import I18n, ROWS, MONTHS, LANGUAGE_NAMES
from financeflow.services.settings_service import SettingsService
from financeflow.services.transaction_service import TransactionService


def demo_rates():
    # Synthetic values exclusively for deterministic tests.
    return RateSnapshot({code:Decimal(value) for code,value in
                         {'UZS':'1','USD':'12500','EUR':'13750','RUB':'125','KZT':'25'}.items()},
                        '2026-12-22',datetime.now(timezone.utc).isoformat())


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name)/'ledger.db'
        self.db = Database(self.path)
        self.db.initialize()
        self.cr = SqliteCategoryRepository(self.db.connection)
        self.tr = SqliteTransactionRepository(self.db.connection)
        CategoryService(self.cr).ensure_defaults()
        self.goals = GoalService(self.db.connection)
        self.service = TransactionService(self.tr,self.cr,self.goals)

    def tearDown(self):
        self.db.close()
        self.folder.cleanup()

    def add(self,amount='1000',kind=TransactionType.INCOME,note=''):
        return self.service.add_transaction(kind,amount,self.cr.list_by_kind(kind)[0].id,'22.12.2026',note)

    def test_reserving_and_withdrawing_preserve_total_and_expenses(self):
        self.add()
        self.goals.create('Laptop',Decimal('2000'))
        goal = self.goals.active()[0]
        self.goals.transfer(goal.id,Decimal('400'))
        balance = self.goals.balance()
        self.assertEqual((balance.total,balance.reserved,balance.available),(1000,400,600))
        self.goals.transfer(goal.id,Decimal('125.25'),withdraw=True)
        balance = self.goals.balance()
        self.assertEqual((balance.total,balance.reserved,balance.available),(1000,Decimal('274.75'),Decimal('725.25')))
        self.assertEqual(AnalyticsService(self.tr).month_summary(YearMonth(2026,12)).expense,0)

    def test_overdraw_is_rejected_and_rolled_back(self):
        self.add()
        self.goals.create('Trip',Decimal('2000'))
        goal = self.goals.active()[0]
        self.goals.transfer(goal.id,Decimal('900'))
        for amount,withdraw in [(Decimal('101'),False),(Decimal('900.01'),True)]:
            with self.assertRaises(ValidationError):
                self.goals.transfer(goal.id,amount,withdraw=withdraw)
        self.assertEqual(self.goals.balance().reserved,900)
        self.assertEqual(self.db.connection.execute('SELECT COUNT(*) FROM goal_transfers').fetchone()[0],1)

    def test_reserved_funds_cannot_be_spent_or_deleted(self):
        income = self.add()
        self.goals.create('Laptop',Decimal('2000'))
        self.goals.transfer(self.goals.active()[0].id,Decimal('900'))
        with self.assertRaises(ValidationError):
            self.add('100.01',TransactionType.EXPENSE)
        with self.assertRaises(ValidationError):
            self.service.delete_transaction(income.id)
        self.add('100',TransactionType.EXPENSE)
        self.assertEqual(self.goals.balance().available,0)

    def test_multiple_goals_and_archival_keep_transfer_history(self):
        self.add()
        for name in ('A','B'):
            self.goals.create(name,Decimal('1000'))
        first,second = self.goals.active()
        self.goals.transfer(first.id,Decimal('600'))
        with self.assertRaises(ValidationError):
            self.goals.transfer(second.id,Decimal('401'))
        with self.assertRaises(ValidationError):
            self.goals.delete(first.id)
        self.goals.transfer(first.id,Decimal('600'),withdraw=True)
        self.goals.delete(first.id)
        self.assertEqual(len(self.goals.active()),1)
        with self.assertRaises(NotFoundError):
            self.goals.transfer(first.id,Decimal('1'))
        self.assertEqual(self.db.connection.execute('SELECT COUNT(*) FROM goal_transfers').fetchone()[0],2)

    def test_goals_and_preferences_survive_restart(self):
        self.add()
        self.goals.create('Laptop',Decimal('2000'))
        self.goals.transfer(self.goals.active()[0].id,Decimal('500'))
        preferences = SettingsService(self.db.connection)
        for key,value in [('language','uz'),('currency','USD'),('theme','dark')]:
            preferences.set(key,value)
        self.db.close()
        self.db.initialize()
        self.assertEqual(GoalService(self.db.connection).balance().available,500)
        preferences = SettingsService(self.db.connection)
        self.assertEqual((preferences.language,preferences.currency,preferences.theme),('uz','USD','dark'))

    def test_excel_numbers_range_and_literal_user_text(self):
        self.add('12500',note='=HYPERLINK("https://example.invalid")')
        self.add('2500',TransactionType.EXPENSE)
        self.goals.create('=A1',Decimal('20000'))
        self.goals.transfer(self.goals.active()[0].id,Decimal('5000'))
        money = CurrencyService(demo_rates().as_dict())
        money.select('USD')
        path = Path(self.folder.name)/'report.xlsx'
        ExportService(self.tr,self.goals,money,I18n('en')).export(path,date(2026,12,1),date(2026,12,31))
        wb = load_workbook(path)
        self.assertEqual(len(wb.sheetnames),6)
        ws = wb['Transactions']
        self.assertEqual(ws.max_row,3)
        notes = [ws.cell(row,6) for row in (2,3)]
        self.assertTrue(any(c.value.startswith('=') and c.data_type=='s' for c in notes if c.value))
        self.assertEqual(wb['Savings goals']['A2'].data_type,'s')
        self.assertEqual(wb['Summary']['C7'].value,10000)
        self.assertEqual(wb['Summary']['B7'].value,.8)
        self.assertEqual(wb['Summary']['C8'].value,5000)
        wb.close()
        empty = Path(self.folder.name)/'empty.xlsx'
        ExportService(self.tr,self.goals,money,I18n('de')).export(empty,date(2025,1,1),date(2025,1,31))
        wb = load_workbook(empty)
        self.assertEqual(wb[I18n('de').t('transactions')].max_row,1)
        wb.close()

    def test_excel_failure_does_not_destroy_existing_file(self):
        path = Path(self.folder.name)/'report.xlsx'
        path.write_bytes(b'previous-report')
        with patch('financeflow.services.export_service.Workbook.save',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                ExportService(self.tr,self.goals,CurrencyService(),I18n()).export(path,date(2026,1,1),date(2026,1,31))
        self.assertEqual(path.read_bytes(),b'previous-report')
        self.assertEqual(list(Path(self.folder.name).glob('.financeflow-*')),[])


class CompatibilityTests(unittest.TestCase):
    def test_old_ledger_is_backed_up_and_migrated_without_changing_money(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'financeflow.db'
            con = sqlite3.connect(path)
            con.executescript('''CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT,kind TEXT,color TEXT);
                CREATE TABLE transactions(id INTEGER PRIMARY KEY,kind TEXT,amount_minor INTEGER,
                category_id INTEGER,occurred_on TEXT,note TEXT);
                INSERT INTO categories VALUES(1,'Зарплата','income','#000000');
                INSERT INTO transactions VALUES(1,'income',125025,1,'2026-12-22','old');''')
            con.close()
            db = Database(path)
            db.initialize()
            self.assertEqual(GoalService(db.connection).balance().total,Decimal('1250.25'))
            self.assertTrue(path.with_name('financeflow.before-v2.db').exists())
            self.assertEqual(db.connection.execute('PRAGMA user_version').fetchone()[0],2)
            db.close()

    def test_rate_direction_nominal_and_switching_do_not_change_base_amount(self):
        rows = [{'Ccy':code,'Nominal':'10','Rate':str(value*10),'Date':'22.12.2026'}
                for code,value in demo_rates().rates.items() if code!='UZS']
        snapshot = CurrencyService.parse_response(rows)
        money = CurrencyService(snapshot.as_dict())
        for code in ('USD','EUR','RUB','KZT','UZS','USD'):
            money.select(code)
        self.assertEqual(money.from_base(Decimal('12500')),1)
        self.assertEqual(money.to_base('2.50'),Decimal('31250.00'))
        self.assertEqual(money.snapshot.rates['USD'],12500)

    def test_offline_no_invented_rates_and_corrupt_cache(self):
        for cache in (None,{'rates':{'USD':'NaN'}},{'rates':[]}):
            money = CurrencyService(cache)
            self.assertEqual(money.from_base(Decimal('2500')),2500)
            with self.assertRaises(ValidationError):
                money.select('USD')
        money = CurrencyService(demo_rates().as_dict())
        money.select('EUR')
        self.assertEqual(money.from_base(Decimal('13750')),1)

    def test_invalid_rates_and_money(self):
        with self.assertRaises(ValueError):
            CurrencyService.parse_response([])
        for raw in ('NaN','Infinity','-1','0','1.001','1e1000000','1e-1000000'):
            with self.assertRaises(ValidationError,msg=raw):
                parse_amount(raw)

    def test_every_translation_is_complete(self):
        for key,row in ROWS.items():
            self.assertEqual(len(row),5,key)
            self.assertTrue(all(row),key)
        for code in LANGUAGE_NAMES:
            self.assertEqual(len(MONTHS[code]),12)
            self.assertNotEqual(I18n(code).t('available'),'available')


if __name__=='__main__':
    unittest.main()

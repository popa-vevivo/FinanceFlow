"""Isolated checks used to verify the packaged and installed desktop application."""
import argparse
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import platform
import tempfile
import traceback


def run_checks():
    from openpyxl import load_workbook
    from financeflow import __version__
    from financeflow.data.database import Database
    from financeflow.data.sqlite_repository import SqliteCategoryRepository, SqliteTransactionRepository
    from financeflow.domain.entities import TransactionType
    from financeflow.services.analytics_service import AnalyticsService
    from financeflow.services.category_service import CategoryService
    from financeflow.services.currency_service import CurrencyService
    from financeflow.services.export_service import ExportService
    from financeflow.services.goal_service import GoalService
    from financeflow.services.i18n import I18n
    from financeflow.services.settings_service import SettingsService
    from financeflow.services.transaction_service import TransactionService
    from financeflow.ui.app import FinanceFlowApp

    checks = []
    with tempfile.TemporaryDirectory(prefix='financeflow-package-test-') as folder:
        folder = Path(folder)
        db = Database(folder/'test.db')
        app = None
        try:
            db.initialize()
            cr = SqliteCategoryRepository(db.connection)
            tr = SqliteTransactionRepository(db.connection)
            categories = CategoryService(cr)
            categories.ensure_defaults()
            goals = GoalService(db.connection)
            settings = SettingsService(db.connection)
            service = TransactionService(tr,cr,goals)
            service.add_transaction(TransactionType.INCOME,'1000',cr.list_by_kind(TransactionType.INCOME)[0].id,
                                    date.today().strftime('%d.%m.%Y'),'packaging check')
            assert goals.balance().total==1000
            checks.append('sqlite_ledger')
            goals.create('Packaging check',Decimal('2000'))
            goals.transfer(goals.active()[0].id,Decimal('400'))
            goals.transfer(goals.active()[0].id,Decimal('125.25'),withdraw=True)
            assert goals.balance().available==Decimal('725.25')
            checks.append('savings_transfers')
            report = folder/'report.xlsx'
            ExportService(tr,goals,CurrencyService(),I18n('en')).export(report,date.today(),date.today())
            workbook = load_workbook(report)
            assert len(workbook.sheetnames)==6
            assert workbook['Summary']['C8'].value==725.25
            workbook.close()
            checks.append('excel_export')
            app = FinanceFlowApp(service,categories,AnalyticsService(tr),goals,settings,auto_rates=False)
            app.withdraw()
            errors = []
            app.report_callback_exception=lambda exc,value,tb:errors.append(str(value))
            app.update_idletasks()
            app.update()
            assert not errors,errors
            assert app.suggestions.predict('такси домой').category=='transport'
            checks.append('offline_model')
            for page in ('overview','goals','reports','settings'):
                app.show_page(page)
                app.update_idletasks()
            checks.append('desktop_gui')
            assert db.connection.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        finally:
            if app is not None:
                app._close()
            db.close()
    return {'ok':True,'version':__version__,'system':platform.system(),
            'architecture':platform.machine(),'checks':checks}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--result',type=Path,required=True)
    args = parser.parse_args(argv)
    try:
        result = run_checks()
    except BaseException:
        result = {'ok':False,'traceback':traceback.format_exc()}
    args.result.parent.mkdir(parents=True,exist_ok=True)
    args.result.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0 if result['ok'] else 1

"""Formatted .xlsx reports; no Office installation, macros or paid APIs."""
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
import os
from pathlib import Path
import tempfile

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

from financeflow.domain.entities import TransactionType
from financeflow.domain.errors import ValidationError


class ExportService:
    def __init__(self, transactions, goals, currency, i18n):
        self.transactions, self.goals = transactions, goals
        self.currency, self.i18n = currency, i18n

    def export(self, path: Path, first: date, last: date) -> None:
        if first > last or last == date.max:
            raise ValidationError('date_range_error')
        t, money = self.i18n.t, self.currency
        items = self.transactions.list_in_range(first, last + timedelta(days=1))
        wb = Workbook()
        wb.remove(wb.active)

        def sheet(key, headers, rows):
            ws = wb.create_sheet(t(key)[:31])
            ws.append(headers)
            for row in rows:
                ws.append(row)
            for cell in ws[1]:
                cell.fill = PatternFill('solid', fgColor='5046E5')
                cell.font = Font(name='Calibri', bold=True, color='FFFFFF', size=11)
                cell.alignment = Alignment(vertical='center')
            ws.row_dimensions[1].height = 28
            ws.freeze_panes = 'A2'
            if ws.max_row > 1:
                ws.auto_filter.ref = ws.dimensions
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    if isinstance(cell.value, str):
                        cell.value = ILLEGAL_CHARACTERS_RE.sub('',cell.value)
                        cell.data_type = 's'  # User notes must never become Excel formulas.
                    elif isinstance(cell.value, (int, float, Decimal)):
                        cell.number_format = '#,##0.00;[Red]-#,##0.00'
                    elif isinstance(cell.value, date):
                        cell.number_format = 'dd.mm.yyyy'
                    cell.font = Font(name='Calibri', size=11)
                    cell.alignment = Alignment(vertical='top')
                    if cell.row % 2 == 0:
                        cell.fill = PatternFill('solid', fgColor='F4F5FA')
            for column in ws.columns:
                width = max(len(str(cell.value or '')) for cell in column) + 3
                ws.column_dimensions[column[0].column_letter].width = min(64, max(16, width))
            ws.sheet_view.showGridLines = False
            return ws

        income = sum((x.amount for x in items if x.kind is TransactionType.INCOME), Decimal(0))
        expense = sum((x.amount for x in items if x.kind is TransactionType.EXPENSE), Decimal(0))
        balance = self.goals.balance()
        sheet('summary', [t('type'), money.code, 'UZS'], [
            [t('period'), f'{first:%d.%m.%Y} – {last:%d.%m.%Y}', None],
            [t('income_total'), float(money.from_base(income)), float(income)],
            [t('expense_total'), float(money.from_base(expense)), float(expense)],
            [t('net'), float(money.from_base(income-expense)), float(income-expense)],
            [t('snapshot'), datetime.now().isoformat(timespec='seconds'), None],
            [t('ledger_total'), float(money.from_base(balance.total)), float(balance.total)],
            [t('available'), float(money.from_base(balance.available)), float(balance.available)],
            [t('reserved'), float(money.from_base(balance.reserved)), float(balance.reserved)],
        ])
        sheet('transactions', [t('date'),t('type'),t('category'),t('amount')+' '+money.code,
                               t('base_amount'),t('note')],
              [[x.occurred_on,t('income_single' if x.kind is TransactionType.INCOME else 'expense_single'),
                self.i18n.category(x.category.name),float(money.from_base(x.amount)),float(x.amount),x.note]
               for x in items])
        totals = defaultdict(Decimal)
        for x in items:
            if x.kind is TransactionType.EXPENSE:
                totals[self.i18n.category(x.category.name)] += x.amount
        ws = sheet('breakdown', [t('category'),money.code,'UZS'],
                   [[name,float(money.from_base(value)),float(value)]
                    for name,value in sorted(totals.items(), key=lambda item:item[1], reverse=True)])
        if totals:
            chart = BarChart()
            chart.title = t('breakdown')
            chart.add_data(Reference(ws,min_col=2,min_row=1,max_row=ws.max_row),titles_from_data=True)
            chart.set_categories(Reference(ws,min_col=1,min_row=2,max_row=ws.max_row))
            chart.legend = None
            ws.add_chart(chart,'E2')
        sheet('goals', [t('goal_name'),t('goal_target')+' '+money.code,t('goal_saved')+' '+money.code,
                       t('goal_target')+' UZS',t('goal_saved')+' UZS'],
              [[g.name,float(money.from_base(g.target)),float(money.from_base(g.saved)),
                float(g.target),float(g.saved)] for g in self.goals.list()])
        transfers = self.goals.connection.execute('''
            SELECT t.occurred_on,t.amount_minor,g.name FROM goal_transfers t
            JOIN savings_goals g ON t.goal_id=g.id WHERE t.occurred_on>=? AND t.occurred_on<=?
            ORDER BY t.occurred_on,t.id
        ''',(first.isoformat(),last.isoformat())).fetchall()
        sheet('transfers',[t('date'),t('goal_name'),t('type'),money.code,'UZS'],
              [[date.fromisoformat(r['occurred_on']),r['name'],t('deposit' if r['amount_minor']>0 else 'withdraw'),
                float(money.from_base(Decimal(r['amount_minor'])/100)),r['amount_minor']/100]
               for r in transfers])
        rates = money.snapshot.rates if money.snapshot else {'UZS':Decimal(1)}
        sheet('rates',[t('currency'),t('rate'),t('date')],
              [[code,float(value),money.snapshot.rate_date if money.snapshot else 'UZS']
               for code,value in rates.items()])
        path = Path(path)
        fd, temporary = tempfile.mkstemp(prefix='.financeflow-',suffix='.xlsx',dir=path.parent)
        os.close(fd)
        try:
            wb.save(temporary)
            os.replace(temporary,path)
        finally:
            wb.close()
            Path(temporary).unlink(missing_ok=True)

"""FinanceFlow desktop: overview, savings goals, reports and preferences."""
from datetime import date, timedelta
from decimal import Decimal
import json
import logging
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from financeflow.domain.entities import YearMonth, TransactionType
from financeflow.domain.errors import FinanceFlowError, ValidationError
from financeflow.domain.validation import parse_date
from financeflow.services.currency_service import CurrencyService
from financeflow.services.export_service import ExportService
from financeflow.services.i18n import I18n, LANGUAGE_NAMES
from financeflow.services.settings_service import CURRENCIES
from financeflow.services.suggestion_service import SuggestionService
from financeflow.ui import theme
from financeflow.ui.dialogs.forms import TransactionForm, GoalForm, TransferForm

logger = logging.getLogger(__name__)


class FinanceFlowApp(ctk.CTk):
    def __init__(self, transactions, categories, analytics, goals, settings, *, auto_rates=True):
        theme.apply_global_theme(settings.theme)
        super().__init__(fg_color=theme.BACKGROUND)
        self.transactions, self.categories, self.analytics = transactions, categories, analytics
        self.goals, self.settings = goals, settings
        self.i18n = I18n(settings.language)
        self.suggestions = SuggestionService(settings)
        self.money = CurrencyService(settings.rate_cache())
        try:
            self.money.select(settings.currency)
        except ValidationError:
            pass
        self.month = YearMonth.today()
        self.page = 'overview'
        self.last_export = None
        self._dialog = None
        self._rate_queue = queue.Queue()
        self._rate_busy = False
        self._rate_error = False
        self._closing = False
        self._toast_job = None
        self._figures = []
        self.title('FinanceFlow')
        self.geometry('1280x850')
        self.minsize(1060, 740)
        self.protocol('WM_DELETE_WINDOW', self._close)
        self.bind('<Control-n>', lambda event: self._open(TransactionForm))
        self.bind('<Control-e>', lambda event: self.show_page('reports'))
        self.bind('<Control-f>', lambda event: self.search.focus_set() if self.page == 'overview' else None)
        self._build()
        self._poll_job = self.after(150, self._poll_rates)
        self._rate_timer = self.after(250, self.refresh_rates) if auto_rates else None
        self._auto_rates = auto_rates

    def _close(self):
        self._closing = True
        for job in (self._poll_job, self._rate_timer, self._toast_job):
            if job:
                self.after_cancel(job)
        if self._dialog is not None and self._dialog.winfo_exists():
            self._dialog.destroy()
        self.destroy()

    def report_callback_exception(self, exc, val, tb):
        logger.error('UI callback failed', exc_info=(exc,val,tb))
        self.toast(self.i18n.t('error_generic'), error=True)

    def label(self, parent, text, size=14, bold=False, color=None, **kwargs):
        kwargs.setdefault('anchor','w')
        return ctk.CTkLabel(parent,text=text,font=theme.font(size,'bold' if bold else 'normal'),
                           text_color=color or theme.TEXT_PRIMARY,**kwargs)

    def button(self,parent,text,command,secondary=False,**kwargs):
        return ctk.CTkButton(parent,text=text,command=command,height=42,corner_radius=11,
                            font=theme.font(13,'bold'),
                            fg_color=theme.HOVER_SURFACE if secondary else theme.ACCENT,
                            hover_color=theme.BORDER if secondary else theme.ACCENT_HOVER,
                            text_color=theme.TEXT_PRIMARY if secondary else theme.ON_COLOR,**kwargs)

    def panel(self,parent,**kwargs):
        return ctk.CTkFrame(parent,fg_color=theme.SURFACE,corner_radius=18,
                           border_width=1,border_color=theme.BORDER,**kwargs)

    def _build(self):
        if self._toast_job:
            self.after_cancel(self._toast_job)
            self._toast_job = None
        for figure in self._figures:
            figure.clear()
        self._figures.clear()
        for child in self.winfo_children():
            if not isinstance(child, ctk.CTkToplevel):
                child.destroy()
        self.configure(fg_color=theme.BACKGROUND)
        self.grid_columnconfigure(1,weight=1)
        self.grid_rowconfigure(0,weight=1)
        self._sidebar()
        shell = ctk.CTkFrame(self,fg_color='transparent')
        shell.grid(row=0,column=1,sticky='nsew',padx=28,pady=(24,24))
        shell.grid_columnconfigure(0,weight=1)
        shell.grid_rowconfigure(1,weight=1)
        header = ctk.CTkFrame(shell,fg_color='transparent')
        header.grid(row=0,column=0,sticky='ew',pady=(0,20))
        header.grid_columnconfigure(0,weight=1)
        self.label(header,self.i18n.t(self.page),28,True).grid(row=0,column=0,sticky='w')
        self.label(header,self.i18n.t(self.page+'_sub'),13,color=theme.TEXT_SECONDARY).grid(
            row=1,column=0,sticky='w',pady=(4,0))
        self.rate_badge = self.label(header,self.money.code,13,True,color=theme.ACCENT)
        self.rate_badge.grid(row=0,column=1,sticky='e',padx=(12,0))
        self.body = ctk.CTkFrame(shell,fg_color='transparent')
        self.body.grid(row=1,column=0,sticky='nsew')
        self.body.grid_columnconfigure(0,weight=1)
        {'overview':self._overview,'goals':self._goals_page,
         'reports':self._reports_page,'settings':self._settings_page}[self.page]()
        self.notification = ctk.CTkLabel(self,text='',font=theme.font(13),text_color='#FFFFFF',
                                         fg_color=theme.SUCCESS_SURFACE,corner_radius=10,
                                         wraplength=720,padx=18,pady=12)

    def _sidebar(self):
        t = self.i18n.t
        sidebar = ctk.CTkFrame(self,width=196,fg_color=theme.SIDEBAR,corner_radius=0)
        sidebar.grid(row=0,column=0,sticky='ns')
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0,weight=1)
        sidebar.grid_rowconfigure(8,weight=1)
        badge = ctk.CTkLabel(sidebar,text='F',width=44,height=44,fg_color=theme.ACCENT,
                             corner_radius=14,text_color='white',font=theme.font(26,'bold'))
        badge.grid(row=0,column=0,sticky='w',padx=22,pady=(30,10))
        self.label(sidebar,'FinanceFlow',21,True,color='#FFFFFF').grid(
            row=1,column=0,sticky='w',padx=22)
        self.label(sidebar,t('tagline'),12,color=theme.SIDEBAR_TEXT).grid(
            row=2,column=0,sticky='w',padx=22,pady=(2,34))
        for index,key in enumerate(('overview','goals','reports','settings')):
            ctk.CTkButton(sidebar,text=t(key),anchor='w',height=46,corner_radius=12,
                font=theme.font(14,'bold'),fg_color='#303451' if self.page==key else 'transparent',
                text_color='#FFFFFF' if self.page==key else theme.SIDEBAR_TEXT,
                hover_color='#303451',command=lambda page=key:self.show_page(page)).grid(
                    row=index+3,column=0,sticky='ew',padx=14,pady=4)
        self.label(sidebar,t('free'),12,color='#B4A9FF').grid(row=9,column=0,sticky='w',padx=22)
        self.label(sidebar,t('local'),11,color=theme.SIDEBAR_TEXT,wraplength=155,justify='left').grid(
            row=10,column=0,sticky='w',padx=22,pady=(6,6))
        self.label(sidebar,'v2.0.0',11,color=theme.SIDEBAR_TEXT).grid(
            row=11,column=0,sticky='w',padx=22,pady=(0,24))

    def show_page(self,page):
        self.page = page
        self._build()

    def _cards(self,parent):
        t = self.i18n.t
        summary = self.analytics.month_summary(self.month)
        balance = self.goals.balance()
        cards = ctk.CTkFrame(parent,fg_color='transparent')
        cards.grid_columnconfigure((0,1,2,3),weight=1,uniform='money')
        data = [('available',balance.available,'all_time',theme.ACCENT),
                ('reserved',balance.reserved,'all_time',theme.ACCENT),
                ('income',summary.income,'month_total',theme.INCOME),
                ('expense',summary.expense,'month_total',theme.EXPENSE)]
        for col,(key,value,caption,color) in enumerate(data):
            featured = col==0
            card = self.panel(cards)
            if featured:
                card.configure(fg_color=theme.ACCENT,border_color=theme.ACCENT)
            card.grid(row=0,column=col,sticky='ew',padx=(0 if col==0 else 6,0 if col==3 else 6))
            self.label(card,t(key),12,color='#E3DEFF' if featured else theme.TEXT_SECONDARY).pack(
                fill='x',padx=16,pady=(16,8))
            formatted = self.money.format(value)
            self.label(card,formatted,18 if len(formatted)>19 else 21,True,
                       color='#FFFFFF' if featured else color).pack(fill='x',padx=16)
            self.label(card,t(caption),10,color='#E3DEFF' if featured else theme.TEXT_SECONDARY).pack(
                fill='x',padx=16,pady=(6,16))
        return cards

    def _overview(self):
        t = self.i18n.t
        self.body.grid_rowconfigure(2,weight=1)
        toolbar = ctk.CTkFrame(self.body,fg_color='transparent')
        toolbar.grid(row=0,column=0,sticky='ew',pady=(0,16))
        toolbar.grid_columnconfigure(3,weight=1)
        self.button(toolbar,'‹',lambda:self._change_month(-1),secondary=True,width=36).grid(row=0,column=0)
        self.label(toolbar,self.i18n.month(self.month),16,True,width=190,anchor='center').grid(
            row=0,column=1,padx=4)
        self.button(toolbar,'›',lambda:self._change_month(1),secondary=True,width=36).grid(row=0,column=2)
        self.button(toolbar,t('add'),lambda:self._open(TransactionForm),width=148).grid(row=0,column=4,sticky='e')
        self._cards(self.body).grid(row=1,column=0,sticky='ew',pady=(0,18))
        content = ctk.CTkFrame(self.body,fg_color='transparent')
        content.grid(row=2,column=0,sticky='nsew')
        content.grid_columnconfigure(0,weight=5,uniform='content')
        content.grid_columnconfigure(1,weight=4,uniform='content')
        content.grid_rowconfigure(0,weight=1)
        ledger = self.panel(content)
        ledger.grid(row=0,column=0,sticky='nsew',padx=(0,9))
        ledger.grid_columnconfigure(0,weight=1)
        ledger.grid_rowconfigure(2,weight=1)
        self.label(ledger,t('transactions'),16,True).grid(row=0,column=0,sticky='w',padx=20,pady=(18,12))
        self.search = ctk.CTkEntry(ledger,placeholder_text=t('search'),height=36,
                                  fg_color=theme.BACKGROUND,border_width=0,font=theme.font(12))
        self.search.grid(row=1,column=0,sticky='ew',padx=16,pady=(0,8))
        self.search.bind('<KeyRelease>',lambda event:self._rows())
        self.rows = ctk.CTkScrollableFrame(ledger,fg_color='transparent')
        self.rows.grid(row=2,column=0,sticky='nsew',padx=8,pady=(0,8))
        self.rows.grid_columnconfigure(0,weight=1)
        self._rows()
        charts = ctk.CTkFrame(content,fg_color='transparent')
        charts.grid(row=0,column=1,sticky='nsew',padx=(9,0))
        charts.grid_columnconfigure(0,weight=1)
        charts.grid_rowconfigure((0,1),weight=1,uniform='charts')
        self._chart(charts,0,True)
        self._chart(charts,1,False)

    def _rows(self):
        for child in self.rows.winfo_children():
            child.destroy()
        items = self.transactions.list_for_month(self.month)
        query = self.search.get().strip().casefold()
        if query:
            items = [x for x in items if query in (self.i18n.category(x.category.name)+' '+x.note).casefold()]
        if not items:
            self.label(self.rows,self.i18n.t('no_results' if query else 'no_transactions'),13,
                       color=theme.TEXT_SECONDARY,wraplength=330,justify='center').grid(
                           row=0,column=0,padx=16,pady=60)
        for index,x in enumerate(items):
            row = ctk.CTkFrame(self.rows,fg_color='transparent')
            row.grid(row=index,column=0,sticky='ew')
            row.grid_columnconfigure(1,weight=1)
            ctk.CTkFrame(row,width=8,height=8,corner_radius=4,fg_color=x.category.color).grid(
                row=0,column=0,padx=(6,10),pady=(18,0))
            self.label(row,self.i18n.category(x.category.name),13,True).grid(
                row=0,column=1,sticky='w',pady=(12,0))
            sign = '+' if x.kind is TransactionType.INCOME else '−'
            self.label(row,sign+self.money.format(x.amount),12,True,
                       color=theme.INCOME if x.kind is TransactionType.INCOME else theme.EXPENSE).grid(
                           row=0,column=2,padx=(4,5),pady=(12,0),sticky='e')
            detail = x.occurred_on.strftime('%d.%m.%Y') + (' · '+x.note if x.note else '')
            detail = detail if len(detail)<=49 else detail[:48]+'…'
            self.label(row,detail,11,color=theme.TEXT_SECONDARY).grid(
                row=1,column=1,columnspan=2,sticky='w',pady=(3,12))
            self.button(row,'×',lambda item=x:self._delete_transaction(item),secondary=True,width=27).grid(
                row=0,column=3,rowspan=2,padx=(4,3))
            ctk.CTkFrame(row,height=1,fg_color=theme.BORDER).grid(
                row=2,column=0,columnspan=4,sticky='ew',padx=6)

    def _chart(self,parent,row,donut):
        t = self.i18n.t
        panel = self.panel(parent)
        panel.grid(row=row,column=0,sticky='nsew',pady=(0,8) if row==0 else (8,0))
        self.label(panel,t('breakdown' if donut else 'trend'),13,True).pack(
            fill='x',padx=16,pady=(16,0))
        fig = Figure(figsize=(3.5,2.15),dpi=100,facecolor=theme.SURFACE)
        self._figures.append(fig)
        ax = fig.add_subplot(111)
        ax.set_facecolor(theme.SURFACE)
        if donut:
            data = self.analytics.expense_breakdown(self.month)
            fig.subplots_adjust(left=.02,right=.53,top=.95,bottom=.08)
            if data:
                total = sum((x.total for x in data),Decimal(0))
                wedges,_ = ax.pie([float(x.total) for x in data],colors=[x.category.color for x in data],
                    startangle=90,counterclock=False,wedgeprops={'width':.32,'edgecolor':theme.SURFACE,'linewidth':2})
                ax.legend(wedges,[self.i18n.category(x.category.name)+f'  {x.total/total:.0%}' for x in data],
                    loc='center left',bbox_to_anchor=(1.0,.5),frameon=False,fontsize=8,
                    labelcolor=theme.TEXT_PRIMARY)
            else:
                ax.axis('off')
                ax.text(.5,.5,t('no_data'),ha='center',color=theme.TEXT_SECONDARY,transform=ax.transAxes)
        else:
            data = self.analytics.monthly_trend(self.month)
            fig.subplots_adjust(left=.15,right=.98,top=.85,bottom=.18)
            positions = list(range(len(data)))
            ax.bar([p-.18 for p in positions],[float(self.money.from_base(x.income)) for x in data],
                width=.34,color=theme.INCOME,label=t('income'),zorder=3)
            ax.bar([p+.18 for p in positions],[float(self.money.from_base(x.expense)) for x in data],
                width=.34,color=theme.EXPENSE,label=t('expense'),zorder=3)
            ax.set_xticks(positions,[self.i18n.month(x.month,short=True) for x in data])
            ax.tick_params(colors=theme.TEXT_SECONDARY,labelsize=8,length=0)
            ax.yaxis.set_major_formatter(FuncFormatter(
                lambda value,pos:f'{value/1e6:g}M' if abs(value)>=1e6 else f'{value/1000:g}k' if abs(value)>=1000 else f'{value:g}'))
            ax.grid(axis='y',color=theme.BORDER,linewidth=.7,zorder=0)
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.legend(loc='lower left',bbox_to_anchor=(0,1.0),ncol=2,frameon=False,fontsize=8,labelcolor=theme.TEXT_PRIMARY)
        canvas = FigureCanvasTkAgg(fig,master=panel)
        canvas.get_tk_widget().pack(fill='both',expand=True,padx=6,pady=6)
        canvas.draw_idle()

    def _change_month(self,offset):
        try:
            next_month = self.month.shifted(offset)
            if next_month < YearMonth(2,1) or next_month > YearMonth(9999,11):
                raise ValidationError('month_error')
        except ValidationError as error:
            self.toast(self.i18n.error(error),error=True)
            return
        self.month = next_month
        self.show_page('overview')

    def _open(self,form,*args,**kwargs):
        if self._dialog is not None and self._dialog.winfo_exists():
            self._dialog.lift()
            return
        self._dialog = form(self,*args,**kwargs)

    def _delete_transaction(self,item):
        if messagebox.askyesno(self.i18n.t('delete'),self.i18n.t('confirm_delete'),parent=self):
            try:
                self.transactions.delete_transaction(item.id)
                self.show_page('overview')
                self.toast(self.i18n.t('deleted'))
            except FinanceFlowError as error:
                self.toast(self.i18n.error(error),error=True)

    def _goals_page(self):
        t = self.i18n.t
        self.body.grid_rowconfigure(2,weight=1)
        intro = ctk.CTkFrame(self.body,fg_color='transparent')
        intro.grid(row=0,column=0,sticky='ew',pady=(0,16))
        intro.grid_columnconfigure(0,weight=1)
        self.label(intro,t('goal_hint'),12,color=theme.TEXT_SECONDARY,
                   wraplength=590,justify='left').grid(row=0,column=0,sticky='w',padx=(0,14))
        self.button(intro,t('new_goal'),lambda:self._open(GoalForm),width=180).grid(row=0,column=1)
        self._cards(self.body).grid(row=1,column=0,sticky='ew',pady=(0,18))
        scroll = ctk.CTkScrollableFrame(self.body,fg_color='transparent')
        scroll.grid(row=2,column=0,sticky='nsew')
        scroll.grid_columnconfigure((0,1),weight=1,uniform='goal')
        goals = self.goals.active()
        if not goals:
            self.label(scroll,t('no_goals'),16,color=theme.TEXT_SECONDARY).grid(
                row=0,column=0,columnspan=2,pady=80)
        for index,goal in enumerate(goals):
            panel = self.panel(scroll)
            panel.grid(row=index//2,column=index%2,sticky='new',padx=6,pady=6)
            name = goal.name if len(goal.name)<=32 else goal.name[:31]+'…'
            self.label(panel,name,18,True).pack(fill='x',padx=20,pady=(20,12))
            self.label(panel,self.money.format(goal.saved),25,True,color=theme.ACCENT).pack(fill='x',padx=20)
            self.label(panel,t('goal_target')+': '+self.money.format(goal.target),12,
                       color=theme.TEXT_SECONDARY).pack(fill='x',padx=20,pady=(4,14))
            progress = ctk.CTkProgressBar(panel,height=8,corner_radius=4,progress_color=theme.ACCENT,
                                         fg_color=theme.HOVER_SURFACE)
            progress.set(goal.progress)
            progress.pack(fill='x',padx=20)
            caption = t('goal_done') if goal.saved>=goal.target else t('goal_remaining',amount=self.money.format(goal.target-goal.saved))
            self.label(panel,f'{goal.progress:.0%}  ·  '+caption,11,color=theme.TEXT_SECONDARY).pack(
                fill='x',padx=20,pady=(8,16))
            actions = ctk.CTkFrame(panel,fg_color='transparent')
            actions.pack(fill='x',padx=20,pady=(0,18))
            actions.grid_columnconfigure((0,1),weight=1)
            self.button(actions,t('deposit'),lambda g=goal:self._open(TransferForm,g),width=100).grid(
                row=0,column=0,sticky='ew',padx=(0,5))
            self.button(actions,t('withdraw'),lambda g=goal:self._open(TransferForm,g,withdraw=True),
                        secondary=True,width=100).grid(row=0,column=1,sticky='ew',padx=(5,5))
            self.button(actions,'×',lambda g=goal:self._archive_goal(g),secondary=True,width=28).grid(
                row=0,column=2)

    def _archive_goal(self,goal):
        t = self.i18n.t
        if goal.saved:
            self.toast(t('withdraw_first'),error=True)
        elif messagebox.askyesno(t('delete'),t('archive_goal'),parent=self):
            self.goals.delete(goal.id)
            self.show_page('goals')

    def _reports_page(self):
        t = self.i18n.t
        panel = self.panel(self.body)
        panel.grid(row=0,column=0,sticky='ew')
        self.label(panel,t('export'),22,True).pack(fill='x',padx=26,pady=(24,8))
        self.label(panel,t('export_hint'),13,color=theme.TEXT_SECONDARY,wraplength=720,
                   justify='left').pack(fill='x',padx=26,pady=(0,24))
        form = ctk.CTkFrame(panel,fg_color='transparent')
        form.pack(fill='x',padx=26)
        form.grid_columnconfigure((0,1),weight=1)
        last = self.month.shifted(1).first_day-timedelta(days=1)
        self.report_dates = []
        for col,(key,value) in enumerate([('date_from',self.month.first_day),('date_to',last)]):
            self.label(form,t(key),13,color=theme.TEXT_SECONDARY).grid(row=0,column=col,sticky='w')
            entry = ctk.CTkEntry(form,height=44,font=theme.font(14),fg_color=theme.BACKGROUND,
                                 border_color=theme.BORDER,text_color=theme.TEXT_PRIMARY)
            entry.insert(0,value.strftime('%d.%m.%Y'))
            entry.grid(row=1,column=col,sticky='ew',padx=(0,10) if col==0 else (10,0),pady=(6,0))
            self.report_dates.append(entry)
        self.label(panel,'DD.MM.YYYY',11,color=theme.TEXT_SECONDARY).pack(fill='x',padx=26,pady=(8,22))
        for key in ('transactions','summary','breakdown','goals','transfers','rates'):
            self.label(panel,'•  '+t(key),14).pack(fill='x',padx=30,pady=3)
        self.button(panel,t('export')+'  .xlsx',self._export,width=250).pack(
            anchor='w',padx=26,pady=24)
        if self.last_export:
            self.label(self.body,str(self.last_export),12,color=theme.TEXT_SECONDARY,
                       wraplength=760,justify='left').grid(row=1,column=0,sticky='w',pady=14)

    def _export(self):
        try:
            first,last = [parse_date(entry.get()) for entry in self.report_dates]
            if first>last:
                raise ValidationError('date_range_error')
            path = filedialog.asksaveasfilename(parent=self,defaultextension='.xlsx',
                initialfile=f'FinanceFlow_{first:%Y-%m-%d}_{last:%Y-%m-%d}.xlsx',
                filetypes=[('Excel','*.xlsx')])
            if not path:
                return
            ExportService(self.transactions._transactions,self.goals,self.money,self.i18n).export(
                Path(path),first,last)
            self.last_export = Path(path)
            self.show_page('reports')
            self.toast(self.i18n.t('export_ready'))
        except FinanceFlowError as error:
            self.toast(self.i18n.error(error),error=True)
        except Exception:
            logger.exception('Export failed')
            self.toast(self.i18n.t('export_failed'),error=True)

    def _settings_page(self):
        t = self.i18n.t
        self.body.grid_rowconfigure(0,weight=1)
        scroll = ctk.CTkScrollableFrame(self.body,fg_color='transparent')
        scroll.grid(row=0,column=0,sticky='nsew')
        scroll.grid_columnconfigure(0,weight=1)
        panel = self.panel(scroll)
        panel.grid(row=0,column=0,sticky='ew',padx=2)
        panel.grid_columnconfigure(0,weight=1)
        self._preference_row(panel,0,t('language'),list(LANGUAGE_NAMES.values()),
                             LANGUAGE_NAMES[self.i18n.language],self._set_language)
        self._preference_row(panel,1,t('currency'),list(CURRENCIES),self.money.code,self._set_currency)
        self._preference_row(panel,2,t('appearance'),[t('light'),t('dark')],
                             t(self.settings.theme),self._set_theme)
        self.label(panel,t('currency_hint'),12,color=theme.TEXT_SECONDARY,wraplength=720,
                   justify='left').grid(row=3,column=0,columnspan=2,sticky='ew',padx=24,pady=(4,24))
        rates = self.panel(scroll)
        rates.grid(row=1,column=0,sticky='ew',padx=2,pady=16)
        self.label(rates,t('rates'),17,True).pack(fill='x',padx=24,pady=(20,8))
        self.rate_status = self.label(rates,self._rate_text(),13,color=theme.TEXT_SECONDARY,
                                      wraplength=720,justify='left')
        self.rate_status.pack(fill='x',padx=24)
        self.label(rates,t('rates_hint'),12,color=theme.TEXT_SECONDARY,wraplength=720,
                   justify='left').pack(fill='x',padx=24,pady=(10,14))
        if self.money.snapshot:
            values = '    ·    '.join(f'1 {code} = {self.money.rate(code):,.2f} UZS'
                                     for code in CURRENCIES if code!='UZS')
            self.label(rates,values,12,color=theme.TEXT_SECONDARY,wraplength=720,
                       justify='left').pack(fill='x',padx=24,pady=(0,12))
        self.rate_refresh_button = self.button(rates,t('refresh_rates'),self.refresh_rates,width=190)
        self.rate_refresh_button.pack(anchor='w',padx=24,pady=(0,20))
        if self._rate_busy:
            self.rate_refresh_button.configure(state='disabled')
        report = self.panel(scroll)
        report.grid(row=2,column=0,sticky='ew',padx=2,pady=(0,16))
        self.label(report,t('reports'),17,True).pack(fill='x',padx=24,pady=(20,8))
        self.label(report,t('export_hint'),12,color=theme.TEXT_SECONDARY,wraplength=720,
                   justify='left').pack(fill='x',padx=24,pady=(0,14))
        self.button(report,t('export'),lambda:self.show_page('reports'),width=190).pack(
            anchor='w',padx=24,pady=(0,20))

        smart = self.panel(scroll)
        smart.grid(row=3,column=0,sticky='ew',padx=2,pady=(0,16))
        self.label(smart,t('smart_categories'),17,True).pack(fill='x',padx=24,pady=(20,8))
        self.label(smart,t('imported_model' if self.suggestions.imported else 'demo_model'),12,
                   color=theme.TEXT_SECONDARY).pack(fill='x',padx=24)
        self.label(smart,t('suggestion_hint'),12,color=theme.TEXT_SECONDARY,wraplength=720,
                   justify='left').pack(fill='x',padx=24,pady=(8,12))
        enabled = tk.IntVar(value=int(self.suggestions.enabled))
        ctk.CTkSwitch(smart,text=t('enable_suggestions'),variable=enabled,
                      command=lambda:self.settings.set('category_suggestions',str(enabled.get())),
                      font=theme.font(13),text_color=theme.TEXT_PRIMARY,progress_color=theme.ACCENT).pack(
                          anchor='w',padx=24,pady=(0,16))
        actions = ctk.CTkFrame(smart,fg_color='transparent')
        actions.pack(fill='x',padx=24,pady=(0,14))
        self.button(actions,t('import_model'),self._import_model,width=220).pack(side='left',padx=(0,12))
        self.button(actions,t('restore_demo'),self._reset_model,secondary=True,width=210).pack(side='left')
        self.button(smart,t('kaggle_guide'),self._open_kaggle_guide,secondary=True,width=300).pack(
            anchor='w',padx=24,pady=(0,20))

    def _import_model(self):
        path = filedialog.askopenfilename(parent=self,filetypes=[('FinanceFlow model','*.json')])
        if not path:
            return
        try:
            self.suggestions.import_model(path)
            self.show_page('settings')
            self.toast(self.i18n.t('model_imported'))
        except (OSError,ValueError,TypeError,KeyError,RecursionError):
            logger.warning('Could not import category model')
            self.toast(self.i18n.t('model_invalid'),error=True)

    def _reset_model(self):
        self.suggestions.reset()
        self.show_page('settings')
        self.toast(self.i18n.t('saved'))

    def _open_kaggle_guide(self):
        import webbrowser
        webbrowser.open('https://github.com/popa-vevivo/FinanceFlow/blob/main/notebooks/README.md')

    def _preference_row(self,panel,row,title,values,current,command):
        self.label(panel,title,14,True).grid(row=row,column=0,sticky='w',padx=24,pady=20)
        menu = ctk.CTkOptionMenu(panel,values=values,command=command,width=210,height=40,
            fg_color=theme.HOVER_SURFACE,button_color=theme.ACCENT,text_color=theme.TEXT_PRIMARY,
            font=theme.font(13),dropdown_font=theme.font(13),dropdown_fg_color=theme.SURFACE,
            dropdown_text_color=theme.TEXT_PRIMARY,dropdown_hover_color=theme.HOVER_SURFACE)
        menu.set(current)
        menu.grid(row=row,column=1,sticky='e',padx=24,pady=16)

    def _set_language(self,value):
        language = next(key for key,name in LANGUAGE_NAMES.items() if name==value)
        self.settings.set('language',language)
        self.i18n = I18n(language)
        self._build()

    def _set_theme(self,value):
        mode = 'light' if value==self.i18n.t('light') else 'dark'
        self.settings.set('theme',mode)
        theme.apply_global_theme(mode)
        self._build()

    def _set_currency(self,value):
        try:
            self.money.select(value)
            self.settings.set('currency',value)
            self._build()
            self.refresh_rates()
        except FinanceFlowError as error:
            self._build()
            self.toast(self.i18n.error(error),error=True)
            self.refresh_rates()

    def _rate_text(self):
        if self._rate_busy:
            return self.i18n.t('rates_loading')
        if not self.money.snapshot:
            return self.i18n.t('rates_unavailable' if self._rate_error else 'rate_none')
        key = 'offline_rates' if self._rate_error else 'rate_date'
        return self.i18n.t(key,date=self.money.snapshot.rate_date)

    def refresh_rates(self):
        if self._closing or self._rate_busy:
            return
        self._rate_busy = True
        if self.page=='settings':
            self.rate_status.configure(text=self._rate_text())
            self.rate_refresh_button.configure(state='disabled')
        def worker():
            try:
                self._rate_queue.put((CurrencyService.fetch(),None))
            except Exception as error:
                self._rate_queue.put((None,error))
        threading.Thread(target=worker,daemon=True,name='financeflow-rates').start()

    def _poll_rates(self):
        if self._closing:
            return
        try:
            snapshot,error = self._rate_queue.get_nowait()
        except queue.Empty:
            pass
        else:
            self._rate_busy = False
            self._rate_error = error is not None
            if snapshot:
                self.money.snapshot = snapshot
                self.settings.set('exchange_rates',json.dumps(snapshot.as_dict()))
                self.money.select(self.settings.currency)
                # Do not discard a report range or an unfinished search.
                if self.page in ('settings','goals') or (self.page=='overview' and not self.search.get()):
                    self._build()
                self.rate_badge.configure(text=self.money.code)
            elif self.page=='settings':
                self.rate_status.configure(text=self._rate_text())
                self.rate_refresh_button.configure(state='normal')
            if self._auto_rates:
                if self._rate_timer:
                    self.after_cancel(self._rate_timer)
                self._rate_timer = self.after(30*60*1000,self.refresh_rates)
        self._poll_job = self.after(150,self._poll_rates)

    def toast(self,text,error=False):
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self.notification.configure(text=text,fg_color=theme.ERROR_SURFACE if error else theme.SUCCESS_SURFACE)
        self.notification.place(relx=.58,rely=1,anchor='s',y=-20)
        self.notification.lift()
        self._toast_job = self.after(4500,self.notification.place_forget)

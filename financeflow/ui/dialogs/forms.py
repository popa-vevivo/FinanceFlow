"""Localized modal forms that use a fixed currency snapshot while open."""
from datetime import date
import customtkinter as ctk

from financeflow.domain.entities import TransactionType
from financeflow.domain.errors import FinanceFlowError
from financeflow.services.currency_service import CurrencyService
from financeflow.services.i18n import CAT_KEYS
from financeflow.ui import theme


class Form(ctk.CTkToplevel):
    def __init__(self, app, title, height=540):
        super().__init__(app, fg_color=theme.SURFACE)
        self.app = app
        self.i18n, self.t = app.i18n, app.i18n.t
        self.money = CurrencyService(app.money.snapshot.as_dict() if app.money.snapshot else None)
        self.money.select(app.money.code)
        self.title(title)
        self.resizable(False, False)
        self.transient(app)
        app.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - 460)//2
        y = app.winfo_rooty() + (app.winfo_height() - height)//2
        self.geometry(f'460x{height}+{max(0,x)}+{max(0,y)}')
        ctk.CTkLabel(self,text=title,font=theme.font(22,'bold'),text_color=theme.TEXT_PRIMARY,
                     anchor='w').pack(fill='x',padx=28,pady=(24,18))
        self.bind('<Escape>',lambda event:self.destroy())
        self.bind('<Return>',lambda event:self.save())
        self._activation = self.after(150,self._activate)

    def _activate(self):
        self._activation = None
        self.lift()
        self.grab_set()
        self.focus_force()

    def destroy(self):
        if self._activation is not None:
            self.after_cancel(self._activation)
        super().destroy()

    def label(self,text):
        ctk.CTkLabel(self,text=text,font=theme.font(13),text_color=theme.TEXT_SECONDARY,
                     anchor='w').pack(fill='x',padx=28,pady=(8,4))

    def entry(self,text,value=''):
        self.label(text)
        entry = ctk.CTkEntry(self,height=42,font=theme.font(14),fg_color=theme.BACKGROUND,
                             border_color=theme.BORDER,text_color=theme.TEXT_PRIMARY,corner_radius=10)
        entry.pack(fill='x',padx=28)
        entry.insert(0,value)
        return entry

    def buttons(self):
        self.error = ctk.CTkLabel(self,text='',font=theme.font(12),text_color=theme.DANGER,
                                  wraplength=400,justify='left',anchor='w')
        self.error.pack(fill='x',padx=28,pady=(12,6))
        ctk.CTkButton(self,text=self.t('save'),command=self._save_safe,height=44,
                     font=theme.font(14,'bold'),fg_color=theme.ACCENT,hover_color=theme.ACCENT_HOVER,
                     corner_radius=12).pack(fill='x',padx=28,pady=(0,20))
        self.bind('<Return>',lambda event:self._save_safe())

    def _save_safe(self):
        try:
            self.save()
        except FinanceFlowError as error:
            self.error.configure(text=self.i18n.error(error))
        except Exception:
            import logging
            logging.getLogger(__name__).exception('Form submission failed')
            self.error.configure(text=self.t('error_generic'))


class TransactionForm(Form):
    def __init__(self, app):
        super().__init__(app,app.i18n.t('new_transaction'),690)
        self.kind_labels = {app.i18n.t('expense_single'):TransactionType.EXPENSE,
                            app.i18n.t('income_single'):TransactionType.INCOME}
        self.selector = ctk.CTkSegmentedButton(self,values=list(self.kind_labels),height=38,
                        command=self._categories,font=theme.font(14),selected_color=theme.ACCENT,
                        selected_hover_color=theme.ACCENT_HOVER)
        self.selector.set(next(iter(self.kind_labels)))
        self.selector.pack(fill='x',padx=28,pady=(0,8))
        self.amount = self.entry(self.t('amount')+' · '+self.money.code)
        self.label(self.t('category'))
        self.category = ctk.CTkOptionMenu(self,values=[''],height=40,font=theme.font(14),
                         fg_color=theme.HOVER_SURFACE,button_color=theme.ACCENT,
                         text_color=theme.TEXT_PRIMARY,dropdown_fg_color=theme.SURFACE,
                         dropdown_text_color=theme.TEXT_PRIMARY,dropdown_hover_color=theme.HOVER_SURFACE)
        self.category.pack(fill='x',padx=28)
        self.day = self.entry(self.t('date')+' · DD.MM.YYYY',date.today().strftime('%d.%m.%Y'))
        self.note = self.entry(self.t('note'))
        self.suggestion_button = ctk.CTkButton(self,text=self.t('suggest_category'),
            command=self._apply_suggestion,height=34,font=theme.font(12),fg_color=theme.ACCENT_SOFT,
            hover_color=theme.HOVER_SURFACE,text_color=theme.TEXT_PRIMARY,state='disabled')
        self.suggestion_button.pack(fill='x',padx=28,pady=(12,0))
        self.note.bind('<KeyRelease>',lambda event:self._refresh_suggestion())
        self.buttons()
        self._categories()
        self.amount.focus_set()

    def _categories(self,_value=None):
        kind = self.kind_labels[self.selector.get()]
        self.category_ids = {self.i18n.category(c.name):c.id for c in self.app.categories.list_for_kind(kind)}
        self.model_categories = {CAT_KEYS[c.name]:self.i18n.category(c.name)
            for c in self.app.categories.list_for_kind(kind) if c.name in CAT_KEYS}
        self.category.configure(values=list(self.category_ids))
        self.category.set(next(iter(self.category_ids)))
        self._refresh_suggestion()

    def _refresh_suggestion(self):
        self.suggested_category = None
        text = self.t('suggest_category')
        if self.kind_labels[self.selector.get()] is TransactionType.EXPENSE and self.note.get().strip():
            guess = self.app.suggestions.predict(self.note.get())
            if guess and guess.category in self.model_categories:
                self.suggested_category = self.model_categories[guess.category]
                text = self.t('suggestion_use',category=self.suggested_category)
            else:
                text = self.t('suggestion_none')
        self.suggestion_button.configure(text=text,state='normal' if self.suggested_category else 'disabled')

    def _apply_suggestion(self):
        if self.suggested_category:
            self.category.set(self.suggested_category)

    def save(self):
        transaction = self.app.transactions.add_transaction(
            self.kind_labels[self.selector.get()],str(self.money.to_base(self.amount.get())),
            self.category_ids[self.category.get()],self.day.get(),self.note.get())
        from financeflow.domain.entities import YearMonth
        self.app.month = YearMonth.of(transaction.occurred_on)
        self.destroy()
        self.app.show_page('overview')
        self.app.toast(self.t('saved'))


class GoalForm(Form):
    def __init__(self,app):
        super().__init__(app,app.i18n.t('new_goal').removeprefix('+ '),390)
        self.name = self.entry(self.t('goal_name'))
        self.target = self.entry(self.t('goal_target')+' · '+self.money.code)
        self.buttons()

    def save(self):
        self.app.goals.create(self.name.get(),self.money.to_base(self.target.get()))
        self.destroy()
        self.app.show_page('goals')
        self.app.toast(self.t('saved'))


class TransferForm(Form):
    def __init__(self,app,goal,withdraw=False):
        self.goal, self.withdraw = goal, withdraw
        super().__init__(app,app.i18n.t('withdraw' if withdraw else 'deposit'),420)
        self.label(goal.name)
        limit = goal.saved if withdraw else app.goals.balance().available
        self.label(self.t('available')+': '+self.money.format(limit))
        self.amount = self.entry(self.t('amount')+' · '+self.money.code)
        self.buttons()

    def save(self):
        self.app.goals.transfer(self.goal.id,self.money.to_base(self.amount.get()),withdraw=self.withdraw)
        self.destroy()
        self.app.show_page('goals')
        self.app.toast(self.t('saved'))

"""Design tokens shared by the desktop views."""
from decimal import Decimal
from functools import lru_cache
import customtkinter as ctk

PALETTES = {
    'light': dict(BACKGROUND='#F4F5FA', SURFACE='#FFFFFF', HOVER_SURFACE='#EEF0F8',
                  BORDER='#E5E8F1', TEXT_PRIMARY='#19213A', TEXT_SECONDARY='#798299',
                  ACCENT_SOFT='#ECEAFE'),
    'dark': dict(BACKGROUND='#111522', SURFACE='#1B2133', HOVER_SURFACE='#282F46',
                 BORDER='#30384F', TEXT_PRIMARY='#F0F2FC', TEXT_SECONDARY='#A6B0C7',
                 ACCENT_SOFT='#353059'),
}
SIDEBAR = '#171C35'
SIDEBAR_TEXT = '#A4AEC9'
ON_COLOR = '#FFFFFF'
ACCENT = '#7160EF'
ACCENT_HOVER = '#5E4DD8'
INCOME = '#16A180'
EXPENSE = '#E16B7F'
DANGER = '#CC526D'
DANGER_HOVER = '#AC3C55'
SUCCESS_SURFACE = '#166D5D'
ERROR_SURFACE = '#9D3652'
CARD_CORNER_RADIUS = 18


def apply_global_theme(mode='light'):
    globals().update(PALETTES[mode])
    ctk.set_appearance_mode(mode)
    ctk.set_default_color_theme('blue')


@lru_cache(maxsize=None)
def font(size, weight='normal'):
    return ctk.CTkFont(family='Roboto', size=size, weight=weight)


def format_money(amount: Decimal) -> str:
    return f'{amount:,.2f}'.replace(',', '\u00a0').replace('-', '−') + ' UZS'


globals().update(PALETTES['light'])

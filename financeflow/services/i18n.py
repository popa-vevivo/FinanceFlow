"""Complete UI catalogues; user notes and custom goal names are never translated."""
from financeflow.domain.entities import YearMonth

LANGUAGE_NAMES = {'ru': 'Русский', 'uz': 'O‘zbekcha', 'en': 'English', 'es': 'Español', 'de': 'Deutsch'}

# Every row has the same order: ru, uz, en, es, de.
ROWS = {
 'overview': ('Обзор','Umumiy ko‘rinish','Overview','Resumen','Übersicht'),
 'goals': ('Цели','Maqsadlar','Savings goals','Metas de ahorro','Sparziele'),
 'reports': ('Отчёты','Hisobotlar','Reports','Informes','Berichte'),
 'settings': ('Настройки','Sozlamalar','Settings','Ajustes','Einstellungen'),
 'tagline': ('Личные финансы','Shaxsiy moliya','Personal finances','Finanzas personales','Persönliche Finanzen'),
 'local': ('Данные на этом устройстве','Ma’lumotlar shu qurilmada','Data stays on this device','Datos en este dispositivo','Daten auf diesem Gerät'),
 'free': ('Без подписки','Obunasiz','No subscription','Sin suscripción','Ohne Abonnement'),
 'overview_sub': ('Все деньги под контролем','Barcha mablag‘lar nazoratda','A clear view of your money','Una visión clara de tu dinero','Deine Finanzen im Blick'),
 'goals_sub': ('Откладывай на то, что важно','Muhim narsalar uchun jamg‘aring','Make room for what matters','Ahorra para lo que importa','Spare für das, was zählt'),
 'reports_sub': ('Экспорт за выбранный период','Tanlangan davr uchun eksport','Export a selected date range','Exporta un periodo elegido','Export für einen Zeitraum'),
 'settings_sub': ('Сделай FinanceFlow удобным для себя','FinanceFlow’ni o‘zingizga moslang','Make FinanceFlow your own','Adapta FinanceFlow a ti','FinanceFlow persönlich anpassen'),
 'add': ('+ Операция','+ Operatsiya','+ Transaction','+ Operación','+ Buchung'),
 'income': ('Доходы','Daromadlar','Income','Ingresos','Einnahmen'),
 'expense': ('Расходы','Xarajatlar','Expenses','Gastos','Ausgaben'),
 'available': ('Доступно','Mavjud','Available','Disponible','Verfügbar'),
 'reserved': ('В целях','Maqsadlarda','In savings goals','En metas','Für Sparziele'),
 'all_time': ('За всё время','Barcha vaqt uchun','All time','Todo el historial','Gesamter Zeitraum'),
 'month_total': ('За выбранный месяц','Tanlangan oy uchun','Selected month','Mes seleccionado','Gewählter Monat'),
 'ledger_total': ('Общий баланс','Umumiy balans','Total balance','Saldo total','Gesamtsaldo'),
 'cash_hint': ('Доступно = общий баланс − деньги в целях','Mavjud = umumiy balans − maqsadlardagi pul','Available = total balance − reserved savings','Disponible = saldo total − ahorro reservado','Verfügbar = Gesamtsaldo − Rücklagen'),
 'transactions': ('Операции','Operatsiyalar','Transactions','Operaciones','Buchungen'),
 'search': ('Поиск по категории или заметке…','Turkum yoki izoh bo‘yicha qidirish…','Search categories or notes…','Buscar categorías o notas…','Kategorien oder Notizen suchen…'),
 'no_transactions': ('За этот месяц операций пока нет','Bu oy uchun operatsiyalar yo‘q','No transactions for this month','Sin operaciones este mes','Keine Buchungen für diesen Monat'),
 'no_results': ('Ничего не найдено','Hech narsa topilmadi','No matches found','No hay resultados','Keine Treffer'),
 'no_data': ('Пока нет данных','Hozircha ma’lumot yo‘q','No data yet','Aún no hay datos','Noch keine Daten'),
 'breakdown': ('Расходы по категориям','Turkumlar bo‘yicha xarajatlar','Spending by category','Gastos por categoría','Ausgaben nach Kategorie'),
 'trend': ('Доходы и расходы · 6 месяцев','Daromad va xarajat · 6 oy','Income and expenses · 6 months','Ingresos y gastos · 6 meses','Einnahmen und Ausgaben · 6 Monate'),
 'new_transaction': ('Новая операция','Yangi operatsiya','New transaction','Nueva operación','Neue Buchung'),
 'income_single': ('Доход','Daromad','Income','Ingreso','Einnahme'),
 'expense_single': ('Расход','Xarajat','Expense','Gasto','Ausgabe'),
 'amount': ('Сумма','Summa','Amount','Importe','Betrag'),
 'category': ('Категория','Turkum','Category','Categoría','Kategorie'),
 'date': ('Дата','Sana','Date','Fecha','Datum'),
 'note': ('Заметка (необязательно)','Izoh (ixtiyoriy)','Note (optional)','Nota (opcional)','Notiz (optional)'),
 'save': ('Сохранить','Saqlash','Save','Guardar','Speichern'),
 'cancel': ('Отмена','Bekor qilish','Cancel','Cancelar','Abbrechen'),
 'delete': ('Удалить','O‘chirish','Delete','Eliminar','Löschen'),
 'confirm_delete': ('Удалить эту операцию?','Bu operatsiya o‘chirilsinmi?','Delete this transaction?','¿Eliminar esta operación?','Diese Buchung löschen?'),
 'saved': ('Сохранено','Saqlandi','Saved','Guardado','Gespeichert'),
 'deleted': ('Удалено','O‘chirildi','Deleted','Eliminado','Gelöscht'),
 'language': ('Язык интерфейса','Interfeys tili','Interface language','Idioma de la interfaz','Sprache'),
 'currency': ('Валюта отображения и ввода','Ko‘rsatish va kiritish valyutasi','Display and input currency','Moneda de visualización y entrada','Anzeige- und Eingabewährung'),
 'currency_hint': ('Суммы хранятся в UZS. Ввод в выбранной валюте пересчитывается по сохранённому курсу.','Summalar UZS’da saqlanadi. Kiritilgan summa saqlangan kurs bo‘yicha aylantiriladi.','Amounts are stored in UZS. New entries use the saved exchange rate.','Los importes se guardan en UZS. Las entradas usan el cambio guardado.','Beträge werden in UZS gespeichert. Eingaben nutzen den gespeicherten Kurs.'),
 'appearance': ('Оформление','Ko‘rinish','Appearance','Apariencia','Darstellung'),
 'light': ('Светлая','Yorug‘','Light','Claro','Hell'),
 'dark': ('Тёмная','Qorong‘i','Dark','Oscuro','Dunkel'),
 'rates': ('Курсы валют','Valyuta kurslari','Exchange rates','Tipos de cambio','Wechselkurse'),
 'refresh_rates': ('Обновить курс','Kursni yangilash','Refresh rates','Actualizar cambio','Kurse aktualisieren'),
 'rates_loading': ('Обновляю курс…','Kurs yangilanmoqda…','Updating rates…','Actualizando cambio…','Kurse werden geladen…'),
 'rate_date': ('Курс ЦБ от {date}','Markaziy bank kursi: {date}','CBU rate dated {date}','Cambio del BCU del {date}','CBU-Kurs vom {date}'),
 'rates_hint': ('Бесплатный источник: ЦБ Узбекистана. Публикация периодическая, не биржевая трансляция.','Bepul manba: O‘zbekiston Markaziy banki. Kurs davriy e’lon qilinadi.','Free source: Central Bank of Uzbekistan. Periodic official rates, not a live trading feed.','Fuente gratuita: Banco Central de Uzbekistán. Tipos oficiales periódicos.','Kostenlose Quelle: Zentralbank Usbekistans. Regelmäßig veröffentlichte amtliche Kurse.'),
 'rates_unavailable': ('Курс недоступен. Подключись к интернету и обнови его; пока доступен UZS.','Kurs mavjud emas. Internetga ulanib yangilang; hozircha UZS mavjud.','No rates available. Connect and refresh; UZS is available meanwhile.','No hay cambio disponible. Conéctate y actualiza; puedes usar UZS.','Keine Kurse verfügbar. Internet verbinden und aktualisieren; UZS ist verfügbar.'),
 'offline_rates': ('Нет соединения: используется сохранённый курс от {date}','Ulanish yo‘q: {date} sanasidagi kurs ishlatilmoqda','Offline: using saved rates dated {date}','Sin conexión: cambio guardado del {date}','Offline: gespeicherte Kurse vom {date}'),
 'rates_ready': ('Курсы обновлены','Kurslar yangilandi','Rates updated','Cambio actualizado','Kurse aktualisiert'),
 'rate_cached': ('Сохранённый курс','Saqlangan kurs','Saved exchange rate','Cambio guardado','Gespeicherter Kurs'),
 'rate_none': ('Курс ещё не загружен · UZS','Kurs hali yuklanmagan · UZS','Rates not loaded yet · UZS','Cambio aún no cargado · UZS','Kurse noch nicht geladen · UZS'),
 'new_goal': ('+ Создать цель','+ Maqsad yaratish','+ New goal','+ Nueva meta','+ Neues Sparziel'),
 'goal_name': ('Название цели','Maqsad nomi','Goal name','Nombre de la meta','Name des Sparziels'),
 'goal_target': ('Нужно накопить','Jamg‘arish kerak','Target amount','Importe objetivo','Zielbetrag'),
 'goal_saved': ('Накоплено','Jamg‘arilgan','Saved','Ahorrado','Angespart'),
 'goal_remaining': ('Осталось: {amount}','Qoldi: {amount}','Remaining: {amount}','Falta: {amount}','Verbleibend: {amount}'),
 'goal_done': ('Цель достигнута','Maqsadga erishildi','Goal reached','Meta alcanzada','Ziel erreicht'),
 'deposit': ('Пополнить','To‘ldirish','Add savings','Añadir ahorro','Einzahlen'),
 'withdraw': ('Забрать','Qaytarib olish','Withdraw','Retirar','Auszahlen'),
 'no_goals': ('Создай первую цель и начни откладывать','Birinchi maqsadni yarating va jamg‘aring','Create your first goal and start saving','Crea tu primera meta y empieza a ahorrar','Erstelle dein erstes Sparziel'),
 'goal_hint': ('Перевод в цель уменьшает доступный баланс. Возврат увеличивает его. Доходы и расходы не меняются.','Maqsadga o‘tkazma mavjud balansni kamaytiradi. Qaytarish uni oshiradi. Daromad va xarajat o‘zgarmaydi.','Deposits reduce available cash. Withdrawals return it. Income and expenses stay the same.','Los depósitos reducen el saldo disponible. Las retiradas lo devuelven. No cambian ingresos ni gastos.','Einzahlungen verringern den verfügbaren Betrag. Auszahlungen geben ihn frei. Einnahmen und Ausgaben bleiben gleich.'),
 'archive_goal': ('Убрать пустую цель? История переводов останется в отчётах.','Bo‘sh maqsad olib tashlansinmi? O‘tkazmalar hisobotda qoladi.','Remove this empty goal? Transfer history stays in reports.','¿Quitar esta meta vacía? El historial queda en los informes.','Leeres Sparziel entfernen? Der Verlauf bleibt in Berichten.'),
 'withdraw_first': ('Сначала верни все деньги из цели','Avval maqsaddagi barcha pulni qaytaring','Withdraw all savings from this goal first','Primero retira todo el ahorro de esta meta','Zuerst das gesamte Guthaben auszahlen'),
 'insufficient_goal': ('В цели недостаточно денег','Maqsadda mablag‘ yetarli emas','Not enough savings in this goal','Ahorro insuficiente en esta meta','Nicht genügend Guthaben im Sparziel'),
 'insufficient_funds': ('Недостаточно доступных денег','Mavjud mablag‘ yetarli emas','Not enough available cash','Saldo disponible insuficiente','Nicht genügend verfügbares Guthaben'),
 'reserved_money': ('Эти деньги зарезервированы в целях. Сначала верни нужную сумму из цели.','Bu pul maqsadlarda band. Avval kerakli summani qaytaring.','These funds are reserved. Withdraw the needed amount from a goal first.','Estos fondos están reservados. Retira primero el importe necesario de una meta.','Dieses Geld ist reserviert. Zuerst den benötigten Betrag aus einem Sparziel auszahlen.'),
 'goal_name_error': ('Название цели: от 1 до 80 символов','Maqsad nomi: 1–80 belgi','Goal name must contain 1–80 characters','El nombre debe tener entre 1 y 80 caracteres','Der Name muss 1–80 Zeichen enthalten'),
 'goal_missing': ('Цель не найдена','Maqsad topilmadi','Goal not found','Meta no encontrada','Sparziel nicht gefunden'),
 'export': ('Выгрузить в Excel','Excel’ga yuklash','Export to Excel','Exportar a Excel','Als Excel exportieren'),
 'export_hint': ('Операции, итоги, цели и история переводов — в одном файле .xlsx','Operatsiyalar, natijalar, maqsadlar va o‘tkazmalar — bitta .xlsx faylda','Transactions, totals, goals and transfer history in one .xlsx file','Operaciones, totales, metas e historial en un archivo .xlsx','Buchungen, Summen, Sparziele und Verlauf in einer .xlsx-Datei'),
 'date_from': ('С даты','Boshlanish sanasi','From date','Desde','Von'),
 'date_to': ('По дату включительно','Tugash sanasi (shu kun ham)','To date (inclusive)','Hasta (inclusive)','Bis (einschließlich)'),
 'export_ready': ('Отчёт сохранён','Hisobot saqlandi','Report saved','Informe guardado','Bericht gespeichert'),
 'open_folder': ('Открыть папку','Jildni ochish','Open folder','Abrir carpeta','Ordner öffnen'),
 'summary': ('Итоги','Natijalar','Summary','Resumen','Zusammenfassung'),
 'transfers': ('Переводы в цели','Maqsad o‘tkazmalari','Goal transfers','Transferencias a metas','Sparzielbuchungen'),
 'period': ('Период','Davr','Period','Periodo','Zeitraum'),
 'type': ('Тип','Turi','Type','Tipo','Typ'),
 'base_amount': ('Сумма UZS','UZS summasi','Amount UZS','Importe UZS','Betrag UZS'),
 'rate': ('Курс к UZS','UZS kursi','UZS per unit','UZS por unidad','UZS je Einheit'),
 'snapshot': ('Баланс и цели на момент экспорта','Eksport paytidagi balans va maqsadlar','Balance and goals at export time','Saldo y metas al exportar','Saldo und Sparziele zum Exportzeitpunkt'),
 'expense_total': ('Расходы за период','Davrdagi xarajat','Expenses in period','Gastos del periodo','Ausgaben im Zeitraum'),
 'income_total': ('Доходы за период','Davrdagi daromad','Income in period','Ingresos del periodo','Einnahmen im Zeitraum'),
 'net': ('Разница за период','Davrdagi farq','Net for period','Neto del periodo','Differenz im Zeitraum'),
 'amount_required': ('Введи сумму','Summani kiriting','Enter an amount','Introduce un importe','Betrag eingeben'),
 'amount_invalid': ('Введи положительное число, максимум два знака после запятой','Musbat son kiriting, kasrdan keyin ko‘pi bilan 2 raqam','Enter a positive number with at most two decimal places','Introduce un número positivo con hasta dos decimales','Positive Zahl mit höchstens zwei Nachkommastellen eingeben'),
 'amount_max': ('Сумма не должна превышать 1 000 000 000 UZS','Summa 1 000 000 000 UZS’dan oshmasin','Amount must not exceed 1,000,000,000 UZS','El importe no puede superar 1.000.000.000 UZS','Der Betrag darf 1.000.000.000 UZS nicht übersteigen'),
 'date_invalid': ('Дата должна быть в формате ДД.ММ.ГГГГ','Sana KK.OO.YYYY shaklida bo‘lsin','Use DD.MM.YYYY for dates','Usa DD.MM.AAAA para las fechas','Datum im Format TT.MM.JJJJ eingeben'),
 'date_range_error': ('Дата начала должна быть не позже даты окончания','Boshlanish tugash sanasidan kech bo‘lmasin','Start date must not be after end date','La fecha inicial no puede ser posterior a la final','Das Startdatum darf nicht nach dem Enddatum liegen'),
 'note_long': ('Заметка: не более 200 символов','Izoh: ko‘pi bilan 200 belgi','Notes can contain up to 200 characters','La nota puede tener hasta 200 caracteres','Notizen dürfen bis zu 200 Zeichen enthalten'),
 'category_error': ('Выбери подходящую категорию','Mos turkumni tanlang','Choose a matching category','Elige una categoría adecuada','Passende Kategorie wählen'),
 'currency_error': ('Неподдерживаемая валюта','Valyuta qo‘llab-quvvatlanmaydi','Unsupported currency','Moneda no compatible','Nicht unterstützte Währung'),
 'month_error': ('Месяц вне допустимого диапазона','Oy ruxsat etilgan oraliqdan tashqarida','Month is outside the allowed range','Mes fuera del intervalo permitido','Monat außerhalb des gültigen Bereichs'),
 'error_generic': ('Не удалось выполнить действие. Подробности в журнале.','Amal bajarilmadi. Tafsilotlar jurnalda.','Could not complete the action. See the log for details.','No se pudo completar la acción. Consulta el registro.','Aktion fehlgeschlagen. Details stehen im Protokoll.'),
 'export_failed': ('Не удалось сохранить файл. Проверь папку и закрой файл в Excel.','Fayl saqlanmadi. Jildni tekshiring va Excel’dagi faylni yoping.','Could not save the file. Check the folder and close it in Excel.','No se pudo guardar. Comprueba la carpeta y cierra el archivo en Excel.','Datei konnte nicht gespeichert werden. Ordner prüfen und Datei in Excel schließen.'),
 'food': ('Продукты','Oziq-ovqat','Groceries','Alimentación','Lebensmittel'),
 'transport': ('Транспорт','Transport','Transport','Transporte','Verkehr'),
 'housing': ('Жильё','Uy-joy','Housing','Vivienda','Wohnen'),
 'entertainment': ('Развлечения','Ko‘ngilochar','Entertainment','Ocio','Freizeit'),
 'health': ('Здоровье','Salomatlik','Health','Salud','Gesundheit'),
 'other': ('Другое','Boshqa','Other','Otros','Sonstiges'),
 'salary': ('Зарплата','Ish haqi','Salary','Salario','Gehalt'),
 'side_job': ('Подработка','Qo‘shimcha ish','Side income','Ingresos extra','Nebenverdienst'),
}
CAT_KEYS = {'Продукты':'food','Транспорт':'transport','Жильё':'housing','Развлечения':'entertainment',
            'Здоровье':'health','Другое':'other','Зарплата':'salary','Подработка':'side_job'}
MONTHS = {
 'ru': 'Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь'.split(),
 'uz': 'Yanvar Fevral Mart Aprel May Iyun Iyul Avgust Sentabr Oktabr Noyabr Dekabr'.split(),
 'en': 'January February March April May June July August September October November December'.split(),
 'es': 'Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre'.split(),
 'de': 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
}


class I18n:
    def __init__(self, language='ru'):
        self.language = language if language in LANGUAGE_NAMES else 'ru'
        self.index = list(LANGUAGE_NAMES).index(self.language)

    def t(self, key: str, **values) -> str:
        return ROWS.get(key, ROWS['error_generic'])[self.index].format(**values)

    def category(self, name: str) -> str:
        return self.t(CAT_KEYS[name]) if name in CAT_KEYS else name

    def month(self, month: YearMonth, short=False) -> str:
        label = MONTHS[self.language][month.month - 1]
        return label[:3] if short else f'{label} {month.year}'

    def error(self, error: Exception) -> str:
        return self.t(str(error))

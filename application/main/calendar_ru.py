import calendar
from datetime import date, timedelta

# 1. Фиксированные нерабочие праздничные дни РФ по ч. 1 ст. 112 ТК РФ:
# формат: (месяц, день) -> Название праздника
FIXED_HOLIDAYS_RF = {
    (1, 1): 'Новогодние каникулы',
    (1, 2): 'Новогодние каникулы',
    (1, 3): 'Новогодние каникулы',
    (1, 4): 'Новогодние каникулы',
    (1, 5): 'Новогодние каникулы',
    (1, 6): 'Новогодние каникулы',
    (1, 7): 'Рождество Христово',
    (1, 8): 'Новогодние каникулы',
    (2, 23): 'День защитника Отечества',
    (3, 8): 'Международный женский день',
    (5, 1): 'Праздник Весны и Труда',
    (5, 9): 'День Победы',
    (6, 12): 'День России',
    (11, 4): 'День народного единства',
}

# 2. Перенесённые нерабочие дни по Постановлениям Правительства РФ:
# формат: (год, месяц, день) -> Причина переноса
TRANSFERRED_WEEKENDS = {
    # 2026 год
    (2026, 1, 9): 'Перенос выходного с 3 января',
    (2026, 3, 9): 'Перенос выходного с 8 марта',
    (2026, 5, 11): 'Перенос выходного с 9 мая',
    (2026, 12, 31): 'Перенос выходного с 4 января',

    # 2027 год (Постановление Правительства РФ от 17.09.2026 № 1187)
    (2027, 2, 22): 'Перенос выходного с субботы 20 февраля',
    (2027, 11, 5): 'Перенос выходного с 2 января',
    (2027, 12, 31): 'Перенос выходного с 3 января',
}

# 3. Рабочие субботы/воскресенья (дни, с которых выходной перенесён на будний день):
# формат: (год, месяц, день) -> Описание
WORKING_WEEKENDS = {
    (2027, 2, 20): 'Рабочая суббота (перенос выходного на 22 февраля)',
}


def _get_auto_transferred_mondays(year):
    """
    По ч. 2 ст. 112 ТК РФ: если нерабочий праздничный день (кроме 1-8 января)
    совпадает с выходным (сб или вс), выходной переносится на следующий после
    праздничного рабочий день.
    """
    auto_days = {}
    for (m, d), title in FIXED_HOLIDAYS_RF.items():
        if m == 1 and 1 <= d <= 8:
            # Январские каникулы переносятся только отдельным Постановлением Правительства
            continue

        dt = date(year, m, d)
        wd = dt.weekday()  # 5 = суббота, 6 = воскресенье
        if wd in (5, 6):
            shift = 2 if wd == 5 else 1
            target = dt + timedelta(days=shift)
            # Находим ближайший будний день, если следующий день тоже праздник
            while (target.month, target.day) in FIXED_HOLIDAYS_RF:
                target += timedelta(days=1)
            auto_days[(target.year, target.month, target.day)] = f'Перенос выходного ({title})'

    return auto_days


def get_day_calendar_info(year, month, day):
    """
    Возвращает словарь с полной информацией о дне для производственного календаря РФ:
    - is_holiday: True, если это государственный праздник по ст. 112 ТК РФ
    - is_weekend: True, если это выходной (сб/вс или перенесённый выходной)
    - is_non_working: True, если день нерабочий (праздник или выходной)
    - title: название праздника или причина переноса для всплывающей подсказки
    """
    weekday = calendar.weekday(year, month, day)  # 0=Пн ... 5=Сб, 6=Вс
    key_ymd = (year, month, day)
    key_md = (month, day)

    # 1. Проверяем государственный праздник ст. 112 ТК РФ
    if key_md in FIXED_HOLIDAYS_RF:
        return {
            'is_holiday': True,
            'is_weekend': False,
            'is_non_working': True,
            'title': f"Праздничный день: {FIXED_HOLIDAYS_RF[key_md]}",
        }

    # 2. Проверяем, не объявлена ли эта суббота/воскресенье рабочей из-за переноса
    if key_ymd in WORKING_WEEKENDS:
        return {
            'is_holiday': False,
            'is_weekend': False,
            'is_non_working': False,
            'title': WORKING_WEEKENDS[key_ymd],
        }

    # 3. Проверяем ручные и автоматические переносы выходных
    auto_transfers = _get_auto_transferred_mondays(year)
    if key_ymd in TRANSFERRED_WEEKENDS:
        return {
            'is_holiday': False,
            'is_weekend': True,
            'is_non_working': True,
            'title': TRANSFERRED_WEEKENDS[key_ymd],
        }
    if key_ymd in auto_transfers:
        return {
            'is_holiday': False,
            'is_weekend': True,
            'is_non_working': True,
            'title': auto_transfers[key_ymd],
        }

    # 4. Обычные календарные суббота и воскресенье
    if weekday >= 5:
        return {
            'is_holiday': False,
            'is_weekend': True,
            'is_non_working': True,
            'title': 'Выходной день',
        }

    # 5. Обычный рабочий день
    return {
        'is_holiday': False,
        'is_weekend': False,
        'is_non_working': False,
        'title': '',
    }

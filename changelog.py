"""Звіт адмінам після кожного оновлення агента.

Як користуватися: при кожній зміні міняйте VERSION і пишіть пункти в NOTES простими словами.
Після перезапуску агент один раз надішле адмінам «Агента оновлено» з цими пунктами.
"""
import logging

import config as C
import db

log = logging.getLogger("changelog")

VERSION = "2027-01-01-karuseli"
NOTES = [
    "Готові 10 нових каруселей у різних форматах: тест, переписка зі шлунком, детектив, гра, суперечка з бабусею та інші. Приходитимуть щодня о 9:00 з 7 до 16 січня, подивитися їх усі можна вже зараз у «Мій контент»",
    "Валентино, перегляньте, будь ласка, поради у каруселях про вітаміни (10 січня) та аналізи (16 січня). Якщо щось хочете змінити, натисніть «Хочу змінити» під каруселлю",
    "Мультик про 5 продуктів для відтоку жовчі приходить сьогодні, його можна викладати вже зараз ❤",
]


async def send(bot):
    if db.flag_get("changelog") == VERSION:
        return
    db.flag_set("changelog", VERSION)
    text = "🔄 <b>Агента оновлено</b>\n\n" + "\n".join(f"{i}. {n}" for i, n in enumerate(NOTES, 1))
    for a in C.ADMIN_IDS:
        try:
            await bot.send_message(a, text, parse_mode="HTML")
        except Exception as e:
            log.warning("changelog %s: %s", a, e)

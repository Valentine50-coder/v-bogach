"""Звіт адмінам після кожного оновлення агента.

Як користуватися: при кожній зміні міняйте VERSION і пишіть пункти в NOTES простими словами.
Після перезапуску агент один раз надішле адмінам «Агента оновлено» з цими пунктами.
"""
import logging

import config as C
import db

log = logging.getLogger("changelog")

VERSION = "2027-01-01-multyky2"
NOTES = [
    "Два нові мультики: «Що каже ваш шлунок, коли ви починаєте з кави» прийде 2 січня о 12:00, а «Чому з'являються міоми та кісти?» 3 січня о 12:00",
    "Подивитися їх можна вже зараз у «Мій контент», вкладка «Рілс»",
    "Валентино, перегляньте, будь ласка, пораду про міоми, кісти та щитовидку. Якщо щось хочете сказати інакше, натисніть «Хочу змінити» ❤",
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

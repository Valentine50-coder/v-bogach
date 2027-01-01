"""Звіт адмінам після кожного оновлення агента.

Як користуватися: при кожній зміні міняйте VERSION і пишіть пункти в NOTES простими словами.
Після перезапуску агент один раз надішле адмінам «Агента оновлено» з цими пунктами.
"""
import logging

import config as C
import db

log = logging.getLogger("changelog")

VERSION = "2027-01-01-tsina524"
NOTES = [
    "Інтенсив «Здоровий кишківник»: скрізь в агенті тепер 524 грн замість 1748 (знижка 70%) до 7 січня включно",
    "З 8 січня агент сам покаже 1748 грн, нічого міняти не треба. Якщо захочете іншу ціну, напишіть Тетяні",
    "Прибрали старі ціни 350, 499, 750 і 1444 та знижку на консультацію, яка діяла до 31 грудня",
    "Сайт інтенсиву теж оновлено: нова ціна і таймер до 7 січня",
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

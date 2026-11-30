"""Звіт адмінам після кожного оновлення агента.

Як користуватися: при кожній зміні міняйте VERSION і пишіть пункти в NOTES простими словами.
Після перезапуску агент один раз надішле адмінам «Агента оновлено» з цими пунктами.
"""
import logging

import config as C
import db

log = logging.getLogger("changelog")

VERSION = "2026-11-30-shchyt3"
NOTES = [
    "Курс «Ввімкни свою щитовидку»: під кожним пакетом кнопка <b>«🔥 Скористатися знижкою 50%»</b> (до 31 грудня, від повної ціни), оплата через агента.",
    "<b>Оплата частинами</b>: агент питає прізвище, ім'я і телефон, ділить суму зі знижкою на 3 платежі, сам нагадує про наступні. Після оплати вам приходять дані людини, а людині: «Валентина надішле доступ».",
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

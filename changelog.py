"""Звіт адмінам після кожного оновлення агента.

Як користуватися: при кожній зміні міняйте VERSION і пишіть пункти в NOTES простими словами.
Після перезапуску агент один раз надішле адмінам «Агента оновлено» з цими пунктами.
"""
import logging

import config as C
import db

log = logging.getLogger("changelog")

VERSION = "2026-12-12-stock"
NOTES = [
    "Тестовий варіант завтрашньої каруселі: стокові фото і відео-обкладинка, ваше фото на останньому слайді.",
    "Унизу в меню нові кнопки: «📅 МІЙ КОНТЕНТ» (усі каруселі, і заплановані теж), «🎓 УРОКИ ТЕТЯНИ» і «📋 МІЙ ПЛАН».",
    "Кнопка «🎬 МОНТАЖ ВІДЕО»: монтаж ваших відео у вашому шаблоні в агенті Тетяни, 5 відео безкоштовно.",
    "У кожній каруселі на сторінці кнопки «📲 Надіслати слайди в чат» і «✏️ Хочу змінити»: напишіть, що змінити, і агент передасть Тетяні.",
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

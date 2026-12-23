"""23.12.2026 (Тетяна): разово (flag vpage2312) адмінам посилання на сторінку контенту (agents/kyshkivnyk/posts,
вкладки Пости / Рілс / Сторіс / Канал). Кнопка також у «📅 МІЙ КОНТЕНТ»."""
import logging

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M, WebAppInfo
from telegram.constants import ParseMode

import config as C
import db
import vcontent

log = logging.getLogger("vpage2312")
TEXT = ("📖 <b>Валентино, тут увесь ваш контент на одній сторінці</b>\n\n"
        "Нагорі великі кнопки: <b>📸 Пости</b>, <b>🎬 Рілс</b>, <b>📱 Сторіс</b> і <b>✈️ Канал</b>. "
        "У «Рілс» уже є рекламний ролик інтенсиву з описом, у «Постах» усі каруселі з кнопками "
        "<i>«Надіслати слайди в чат»</i> і <i>«Хочу змінити»</i>.\n\n"
        "Кнопка завжди є в «📅 МІЙ КОНТЕНТ» ❤")


async def job(context):
    if db.flag_get("vpage2312") == "1":
        return
    db.flag_set("vpage2312", "1")
    for a in C.ADMIN_IDS:
        try:
            await context.bot.send_message(a, TEXT, parse_mode=ParseMode.HTML,
                                           reply_markup=M([[B("📖 Відкрити мій контент", web_app=WebAppInfo(vcontent.PAGE))]]))
        except Exception as e:
            log.warning("vpage %s: %s", a, e)

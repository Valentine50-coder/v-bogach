"""28.12.2026 (Тетяна): разово (flag ml2812) адмінам: додано ще один мультик «5 продуктів для відтоку жовчі»,
переглянути в повному контент-планері (вкладка «Рілс»). Сам мультик прийде 31.12 о 12:00 як мультик дня (multyky)."""
import logging

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M, WebAppInfo
from telegram.constants import ParseMode

import config as C
import db
from multyky import PAGE

log = logging.getLogger("ml2812")

TEXT = ("🎬 <b>Валентино, у ваш контент додано ще один мультик</b> ❤\n\n"
        "<i>«5 продуктів для відтоку жовчі»</i>: щасливий жовчний міхур, а навколо нього оливкова олія, авокадо, рукола, буряк і оселедець.\n\n"
        "Переглянути його можна в <b>повному контент-планері</b>, у вкладці <b>«Рілс»</b>. Там є відео, опис і кодове слово "
        "<code>КОНСУЛЬТАЦІЯ</code>.\n\n"
        "А <b>31 грудня о 12:00</b> я ще надішлю його вам сюди, як мультик дня 😉")


async def job(context):
    if db.flag_get("ml2812") == "1":
        return
    db.flag_set("ml2812", "1")
    kb = M([[B("📖 Відкрити контент-планер", web_app=WebAppInfo(PAGE))]])
    for a in C.ADMIN_IDS:
        try:
            await context.bot.send_message(a, TEXT, parse_mode=ParseMode.HTML, reply_markup=kb)
        except Exception as e:  # noqa: BLE001
            log.warning("ml2812 %s: %s", a, e)

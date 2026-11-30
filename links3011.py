"""30.11.2026 (Тетяна): адмінам (Валентині й Тетяні) повний список кодових слів Instagram з посиланнями,
закріплюється в їхньому чаті з агентом (бачать тільки вони). flag links3011."""
import logging

import config as C
import db

log = logging.getLogger("links3011")

CHANNEL = "https://t.me/health_vshvets"
WORDS = [
    ("АДВЕНТ", "адвент-календар «Здорові свята»", "advent"),
    ("КОНСУЛЬТАЦІЯ", "консультація", "konsultatsiya"),
    ("КИШКІВНИК", "консультація", "kyshkivnyk"),
    ("АНАЛІЗИ", "розбір аналізів", "analizy"),
    ("ВІТАМІНИ", "підбір вітамінів", "vitaminy"),
    ("ДІТИ", "курс для дітей", "dity"),
    ("ЦУКОР", "гайд «Як позбутися тяги до солодкого»", "cukor"),
    ("МЕТЕЛИК", "курс «Ввімкни свою щитовидку»", "metelyk"),
    ("ЖИВІТ", "діагностика кишківника → січневий інтенсив", "test"),
    ("БУНТ", "відео «Чому бунтує кишківник» → січневий інтенсив", "bunt"),
]
CHAN_WORDS = ["ЩИТОВИДКА", "ЕФІРИ", "СНІДАНОК"]


async def job(ctx):
    if db.flag_get("links3011") == "1":
        return
    db.flag_set("links3011", "1")
    me = await ctx.bot.get_me()
    lines = "\n".join(f"<b>{w}</b> · <i>{what}</i>\n<code>https://t.me/{me.username}?start={s}</code>\n"
                      for w, what, s in WORDS)
    chan = "\n".join(f"<b>{w}</b>" for w in CHAN_WORDS)
    text = ("📌 <b>КОДОВІ СЛОВА В INSTAGRAM</b>\n\n"
            "<i>Це бачите тільки ви.</i> Кожне посилання вставте в ManyChat на своє слово ❤\n\n"
            "<b>Ведуть в агента:</b>\n\n" + lines +
            "\n<b>Ведуть у Telegram-канал:</b>\n" + chan +
            f"\n<code>{CHANNEL}</code>")
    for a in C.ADMIN_IDS:
        try:
            m = await ctx.bot.send_message(a, text, parse_mode="HTML", disable_web_page_preview=True)
            try:
                await ctx.bot.pin_chat_message(a, m.message_id, disable_notification=True)
            except Exception as e:
                log.warning("pin %s: %s", a, e)
        except Exception as e:
            log.warning("links3011 %s: %s", a, e)

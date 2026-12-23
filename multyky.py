"""23.12.2026 (Тетяна): мультики Валентині, один на день о 12:00: відео + опис + кодове слово (адмінам).
Порядок, назви, описи й дата старту в multyky_data. Прапорець kv ml:<key>:<admin>, тому перезапуск не дублює.
Усі мультики видно на спільній сторінці контенту, вкладка «Рілс» (збирач tools/gallery.py).
?start=ml_<key> = надіслати відео в чат, ?start=mz_<key> і кнопка ml:zm:<key> = «Хочу змінити» → збір змін vcontent."""
import datetime as dt
import html
import logging
import os

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M, WebAppInfo
from telegram.constants import ParseMode
from telegram.error import TimedOut
from telegram.ext import ApplicationHandlerStop

import config as C
import db
from instaposts import TZ
from multyky_data import HOUR, POSTS, when
from vcontent import PAGE as CONTENT_PAGE

log = logging.getLogger("multyky")
WINDOW = dt.timedelta(hours=8)  # якщо агент перезапускався опівдні, надішле пізніше, до 20:00
PAGE = CONTENT_PAGE + "&t=reels"
INTRO = ("🎬 <b>Валентино, ваші мультики готові!</b>\n\n"
         "Їх <b>{n}</b>. Перший надсилаю зараз, а далі щодня о {h}:00 приходитиме ще один: відео, опис до нього і кодове слово. "
         "Вам лишається зберегти відео, скопіювати опис і викласти ❤\n\n"
         "Усі мультики одразу можна подивитися на вашій сторінці з контентом, у вкладці <b>«Рілс»</b>.\n\n"
         "<i>Перегляньте, будь ласка, поради в описах перед публікацією. Якщо щось хочете сказати інакше, "
         "натисніть «✏️ Хочу змінити».</i>")


def at(i):
    """Коли приходить мультик номер i (від 0)."""
    return when(i).replace(tzinfo=TZ)


def now():
    return dt.datetime.now(TZ)


def kb(key):
    return M([[B("✏️ Хочу змінити", callback_data=f"ml:zm:{key}")], [B("📖 Усі мультики", web_app=WebAppInfo(PAGE))]])


async def send_one(bot, chat, i):
    p = POSTS[i]
    fid = db.flag_get(f"ml_fid2:{p['key']}")
    cap = f"🎬 <b>Мультик дня {i + 1} з {len(POSTS)}</b>\n«{html.escape(p['title'])}»"
    kw = dict(caption=cap, parse_mode=ParseMode.HTML, supports_streaming=True, read_timeout=180, write_timeout=180)
    if fid:
        await bot.send_video(chat, fid, **kw)
    else:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), p["video"]), "rb") as f:
            m = await bot.send_video(chat, f, **kw)
        if m.video:
            db.flag_set(f"ml_fid2:{p['key']}", m.video.file_id)
    await bot.send_message(chat, "📝 <b>Опис</b> (натисніть, щоб скопіювати):\n\n<code>" + html.escape(p["text"]) + "</code>\n\n"
                           f"🔑 <b>Кодове слово в коментарях:</b> <code>{p['code']}</code>",
                           parse_mode=ParseMode.HTML, reply_markup=kb(p["key"]))


async def job(context):
    t = now()
    for i, p in enumerate(POSTS):
        if not at(i) <= t < at(i) + WINDOW:
            continue
        for a in C.ADMIN_IDS:
            fl = f"ml:{p['key']}:{a}"
            if db.flag_get(fl) == "1":
                continue
            db.flag_set(fl, "1")
            try:
                if i == 0:
                    await context.bot.send_message(a, INTRO.format(n=len(POSTS), h=HOUR), parse_mode=ParseMode.HTML)
                await send_one(context.bot, a, i)
            except TimedOut as e:  # могло дійти, повторно не шлемо
                log.warning("multyky timeout %s %s: %s", p["key"], a, e)
            except Exception as e:
                db.flag_set(fl, "0")  # спробує ще раз за 5 хвилин
                log.warning("multyky %s %s: %s", p["key"], a, e)


async def start_arg(update, ctx, arg):
    """З start(): ml_<key> / mz_<key> зі сторінки. True, якщо оброблено."""
    if not arg.startswith(("ml_", "mz_")) or update.effective_user.id not in C.ADMIN_IDS:
        return False
    i = next((n for n, p in enumerate(POSTS) if p["key"] == arg[3:]), None)
    chat = update.effective_chat.id
    if i is None:
        await ctx.bot.send_message(chat, "Не знайшла цей мультик. Відкрийте «📅 МІЙ КОНТЕНТ» ще раз.")
    elif arg.startswith("mz_"):
        await ask(ctx, chat, POSTS[i])
    else:
        await send_one(ctx.bot, chat, i)
    return True


async def ask(ctx, chat, p):
    ctx.user_data["vc_zm"] = "ml_" + p["key"]
    await ctx.bot.send_message(chat, f"✏️ <b>Що змінити в мультику «{html.escape(p['title'])}»?</b>\n\n"
                               "Напишіть текстом або надиктуйте голосовим, я все передам Тетяні. "
                               "Коли закінчите, натисніть «✅ Готово».", parse_mode=ParseMode.HTML,
                               reply_markup=M([[B("✅ Готово", callback_data="vc:done")], [B("Скасувати", callback_data="vc:cancel")]]))


async def on_cb(update, ctx):
    q = update.callback_query
    if not q or q.from_user.id not in C.ADMIN_IDS:
        return
    await q.answer()
    key = q.data.split(":")[2]
    p = next((p for p in POSTS if p["key"] == key), None)
    if p:
        await ask(ctx, q.message.chat_id, p)
    raise ApplicationHandlerStop

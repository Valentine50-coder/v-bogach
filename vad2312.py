"""23.12.2026 (Тетяна): Валентині рекламний ролик інтенсиву (media/ad_intensyv.mp4) з позначкою «для реклами»,
описом і кодовим словом ЖИВІТ у коментарях (?start=test, діагностика). Разово (flag vad2312) адмінам,
кнопки «✅ Подобається» (vad:ok) і «✏️ Не подобається» (vad:no → збір змін vcontent, key ad_int)."""
import html
import logging

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M
from telegram.constants import ParseMode
from telegram.ext import ApplicationHandlerStop

import config as C
import db

log = logging.getLogger("vad2312")
KEY = "ad_int"
VIDEO = "media/ad_intensyv.mp4"
INTRO = ("📣 <b>ДЛЯ РЕКЛАМИ · ролик на січневий інтенсив</b>\n\n"
         "Валентино, ми з Тетяною зробили рекламний ролик на інтенсив <b>«Здоровий кишківник»</b>.\n\n"
         "Логіка така: спершу <b>біль</b>, який людина впізнає після свят <i>(«Живіт бунтує?»)</i>, далі "
         "<b>рішення</b>: ваш інтенсив і що людина отримає, а в кінці ви <b>особисто запрошуєте</b>.\n\n"
         "Ціни в ролику немає навмисно, щоб людина спершу зацікавилась, а не відсіялась 😉")
CAPTION = ("Живіт бунтує після свят?\n\n"
           "Здуття, важкість, втома після кожного застілля. І здається, що це просто «переїла», мине саме.\n\n"
           "Але якщо таке повторюється знову і знову, це сигнал від кишківника. А від нього залежить і шкіра, "
           "і енергія, і настрій, і навіть вага.\n\n"
           "У січні стартує мій інтенсив «Здоровий кишківник»: 14 тем за 14 днів. Разом знайдемо причину здуття "
           "і важкості, ви отримаєте готове меню і рецепти, а я буду поруч у чаті підтримки.\n\n"
           "Хочете дізнатися, що саме зараз відбувається з вашим кишківником? Напишіть у коментарях слово ЖИВІТ, "
           "і я надішлю вам коротку діагностику ❤\n\n"
           "кишківник здуття харчування нутриціолог здоровя травлення інтенсив")
ASK = ("<b>Чи подобається вам ролик?</b>\n\n"
       "Якщо так, Тетяна запускає рекламу. Якщо щось не те, напишіть або надішліть голосове, що змінити ❤")


def kb():
    return M([[B("✅ Подобається", callback_data="vad:ok")], [B("✏️ Не подобається", callback_data="vad:no")]])


async def job(context):
    if db.flag_get("vad2312") == "1":
        return
    db.flag_set("vad2312", "1")
    fid = None
    for a in C.ADMIN_IDS:
        try:
            await context.bot.send_message(a, INTRO, parse_mode=ParseMode.HTML)
            if fid:
                await context.bot.send_video(a, fid, caption="🎬 Ролик для реклами", supports_streaming=True)
            else:
                with open(VIDEO, "rb") as f:
                    m = await context.bot.send_video(a, f, caption="🎬 Ролик для реклами", supports_streaming=True,
                                                     read_timeout=180, write_timeout=180)
                fid = m.video.file_id if m.video else None
            await context.bot.send_message(
                a, "📝 <b>Опис до ролика</b> (натисніть, щоб скопіювати):\n\n<code>" + html.escape(CAPTION) + "</code>\n\n"
                   "🔑 <b>Кодове слово в коментарях:</b> <code>ЖИВІТ</code>\n"
                   "<i>Воно вже є у вашому ManyChat і веде в агента на діагностику, а після неї людина бачить пропозицію інтенсиву.</i>",
                parse_mode=ParseMode.HTML)
            await context.bot.send_message(a, ASK, parse_mode=ParseMode.HTML, reply_markup=kb())
        except Exception as e:
            log.warning("vad %s: %s", a, e)


async def on_cb(update, ctx):
    q = update.callback_query
    if not q or q.from_user.id not in C.ADMIN_IDS:
        return
    await q.answer()
    u = q.from_user
    who = html.escape(u.full_name or str(u.id))
    if q.data == "vad:ok":
        db.flag_set(f"vad_ok:{u.id}", "1")
        await ctx.bot.send_message(q.message.chat_id, "Дякую! Передаю Тетяні, вона запускає рекламу ❤")
        note = f"✅ {who}: рекламний ролик інтенсиву <b>подобається</b>."
    else:
        ctx.user_data["vc_zm"] = KEY
        await ctx.bot.send_message(q.message.chat_id, "Напишіть або надішліть голосове, що змінити. Я все передам Тетяні ❤",
                                   reply_markup=M([[B("✅ Готово", callback_data="vc:done")]]))
        note = f"✏️ {who}: рекламний ролик інтенсиву <b>не подобається</b>, зараз напише, що змінити."
    for a in C.ADMIN_IDS:
        if a != u.id:
            try:
                await ctx.bot.send_message(a, note, parse_mode=ParseMode.HTML)
            except Exception as e:
                log.warning("vad note %s: %s", a, e)
    raise ApplicationHandlerStop

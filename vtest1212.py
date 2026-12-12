"""12.12.2026 (Тетяна «+»): тестово показати Валентині завтрашню карусель h5 у новому варіанті:
стокові фото й відео з безкоштовних сервісів, її фото тільки на останньому слайді. Разово (flag vtest1212) адмінам,
кнопки «✅ Підходить» (vt:ok) і «✏️ Хочу інакше» (vt:no → збір змін vcontent, key h5)."""
import html
import logging

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M
from telegram.constants import ParseMode
from telegram.ext import ApplicationHandlerStop

import config as C
import db

log = logging.getLogger("vtest1212")
KEY = "h5"
INTRO = ("🧪 <b>Валентино, тестовий варіант завтрашньої каруселі</b>\n\n"
         "Ми з Тетяною спробували новий підхід: замість фото з гайду <b>стокові фото і відео під тему</b>, "
         "а ваше фото тільки на останньому слайді, поруч із закликом.\n\n"
         "Обкладинка тепер ще й <b>відео</b>: жінка ледь прокидається, і поверх напис "
         "<i>«Спите вісім годин, а сил немає?»</i>. Такий рух у стрічці частіше зупиняє погляд 😉\n\n"
         "Подивіться, будь ласка 👇")
ASK = ("<b>Чи підходить вам такий варіант?</b>\n\n"
       "Якщо так, будемо робити так і далі. Якщо щось не те, напишіть або надішліть голосове, що змінити ❤")


def kb():
    return M([[B("✅ Підходить", callback_data="vt:ok")], [B("✏️ Хочу інакше", callback_data="vt:no")]])


async def job(context):
    if db.flag_get("vtest1212") == "1":
        return
    db.flag_set("vtest1212", "1")
    import instaposts as I
    p = next((x for x in I.POSTS if x[0] == KEY), None)
    if not p:
        return
    for a in C.ADMIN_IDS:
        try:
            await context.bot.send_message(a, INTRO, parse_mode=ParseMode.HTML)
            await I.send_post(context.bot, a, KEY, p[2], p[3])
            await context.bot.send_message(a, ASK, parse_mode=ParseMode.HTML, reply_markup=kb())
        except Exception as e:
            log.warning("vtest %s: %s", a, e)


async def on_cb(update, ctx):
    q = update.callback_query
    if not q or q.from_user.id not in C.ADMIN_IDS:
        return
    await q.answer()
    u = q.from_user
    who = html.escape(u.full_name or str(u.id))
    if q.data == "vt:ok":
        db.flag_set(f"vtest_ok:{u.id}", "1")
        await ctx.bot.send_message(q.message.chat_id, "Дякую! Так і будемо робити ❤")
        note = f"✅ {who}: тестовий варіант каруселі зі стоковими фото <b>підходить</b>."
    else:
        ctx.user_data["vc_zm"] = KEY
        await ctx.bot.send_message(q.message.chat_id, "Напишіть або надішліть голосове, що змінити. Я все передам Тетяні ❤",
                                   reply_markup=M([[B("✅ Готово", callback_data="vc:done")]]))
        note = f"✏️ {who}: тестовий варіант каруселі <b>хоче інакше</b>, зараз напише, що змінити."
    for a in C.ADMIN_IDS:
        if a != u.id:
            try:
                await ctx.bot.send_message(a, note, parse_mode=ParseMode.HTML)
            except Exception as e:
                log.warning("vtest note %s: %s", a, e)
    raise ApplicationHandlerStop

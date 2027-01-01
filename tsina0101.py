"""1.01.2027 (слово Тетяни «запитай через агента, хай підтвердить»): Валентині разово (flag tsina0101) два питання:
ціна інтенсиву після 7.01 (кнопки або число → kv price_after, jan.p_after) і дата старту січневої групи (→ kv jan_q:start).
Стан очікування тексту для кожного адміна окремо: kv ts_wait:<uid> = after|start."""
import html
import logging

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M
from telegram.constants import ParseMode
from telegram.ext import ApplicationHandlerStop

import config as C
import db
import jan

log = logging.getLogger("tsina0101")
MSG = ("Валентино, ціну інтенсиву <b>«Здоровий кишківник»</b> поміняли в агенті й на сайті ❤\n\n"
       "Зараз скрізь <s>1748</s> <b>524 грн, знижка 70%</b>. Вона діє <b>до 7 січня включно</b>, оплата в агенті теж 524 грн.\n\n"
       "Підтвердьте, будь ласка, дві речі 👇")
Q1 = "1️⃣ <b>Яка ціна буде з 8 січня?</b>\n\n<i>Поки стоїть повна, 1748 грн.</i>"
Q2 = "2️⃣ <b>Якого числа стартує січнева група?</b>\n\n"


def kb1():
    return M([[B("✅ 1748 грн", callback_data="ts:after:ok")], [B("✏️ Інша ціна", callback_data="ts:after:new")]])


def q2():
    s = (db.flag_get("jan_q:start") or "").strip()
    if s:
        return (Q2 + f"<i>Зараз людям показуємо:</i> <b>{html.escape(s)}</b>",
                M([[B("✅ Так, правильно", callback_data="ts:start:ok")], [B("✏️ Змінити дату", callback_data="ts:start:new")]]))
    return (Q2 + "<i>Дати ще немає, люди бачать просто «січень».</i>", M([[B("✏️ Написати дату", callback_data="ts:start:new")]]))


async def job(context):
    if db.flag_get("tsina0101") == "1":
        return
    db.flag_set("tsina0101", "1")
    t2, k2 = q2()
    for a in C.ADMIN_IDS:
        try:
            await context.bot.send_message(a, MSG, parse_mode=ParseMode.HTML)
            await context.bot.send_message(a, Q1, parse_mode=ParseMode.HTML, reply_markup=kb1())
            await context.bot.send_message(a, t2, parse_mode=ParseMode.HTML, reply_markup=k2)
        except Exception as e:
            log.warning("tsina %s: %s", a, e)


async def _tell(ctx, u, text):
    for a in C.ADMIN_IDS:
        if a == u.id:
            continue
        try:
            await ctx.bot.send_message(a, f"📝 {html.escape(u.full_name or str(u.id))}: {text}", parse_mode=ParseMode.HTML)
        except Exception as e:
            log.warning("tsina tell %s: %s", a, e)


async def on_cb(update, ctx):
    q = update.callback_query
    await q.answer()
    u = q.from_user
    if u.id not in C.ADMIN_IDS:
        raise ApplicationHandlerStop
    _, what, act = q.data.split(":")
    if act == "new":
        db.flag_set(f"ts_wait:{u.id}", what)
        await ctx.bot.send_message(u.id, "Напишіть суму числом, наприклад <code>999</code>" if what == "after"
                                   else "Напишіть дату старту, наприклад <code>12 січня</code>", parse_mode=ParseMode.HTML)
        raise ApplicationHandlerStop
    db.flag_set(f"ts_wait:{u.id}", "")
    if what == "after":
        db.flag_set("price_after", str(jan.P_FULL))
        await q.edit_message_text(f"✅ З 8 січня ціна <b>{jan.P_FULL} грн</b>", parse_mode=ParseMode.HTML)
        await _tell(ctx, u, f"з 8 січня інтенсив коштує <b>{jan.P_FULL} грн</b> ✅")
    else:
        s = html.escape(db.flag_get("jan_q:start") or "")
        await q.edit_message_text(f"✅ Старт січневої групи: <b>{s}</b>", parse_mode=ParseMode.HTML)
        await _tell(ctx, u, f"старт січневої групи <b>{s}</b> ✅")
    raise ApplicationHandlerStop


async def on_text(update, ctx):
    u, m = update.effective_user, update.message
    if not u or not m or u.id not in C.ADMIN_IDS:
        return
    what = db.flag_get(f"ts_wait:{u.id}")
    if not what:
        return
    txt = (m.text or "").strip()
    if txt in _menu():  # натиснула кнопку меню: відповідь не чекаємо
        db.flag_set(f"ts_wait:{u.id}", "")
        return
    if what == "after":
        n = txt.lower().replace("грн", "").replace(" ", "").strip(".,")
        if not n.isdigit() or not 50 <= int(n) <= 20000:
            await m.reply_text("Напишіть, будь ласка, тільки суму числом, наприклад 999")
            raise ApplicationHandlerStop
        db.flag_set("price_after", str(int(n)))
        res = f"з 8 січня інтенсив коштує <b>{int(n)} грн</b>"
    else:
        if len(txt) > 60:
            await m.reply_text("Напишіть, будь ласка, тільки дату, наприклад 12 січня")
            raise ApplicationHandlerStop
        db.flag_set("jan_q:start", txt)
        res = f"старт січневої групи <b>{html.escape(txt)}</b>"
    db.flag_set(f"ts_wait:{u.id}", "")
    await m.reply_text("✅ Записала: " + res + " ❤", parse_mode=ParseMode.HTML)
    await _tell(ctx, u, res + " ✅")
    raise ApplicationHandlerStop


def _menu():
    import crm
    import texts as T
    import vcontent as V
    return ({b for row in T.BTN_BOTTOM for b, _ in row} | set(V.ROW) | set(V.ROW2)
            | {getattr(crm, "BTN", ""), getattr(__import__("vkar"), "BTN", "")})

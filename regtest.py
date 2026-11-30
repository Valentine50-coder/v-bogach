"""19.11.2026: /avtospysannia (адмін) перевіряє, чи в магазині WayForPay Валентини доступні щомісячні автосписання
(регулярні платежі, як у Тетяни: людина платить першу частину, далі WayForPay сам списує щомісяця).

1. Показує, чи задано WFP_PASSWORD (Merchant password, потрібен для regularApi). Значення не показуємо.
2. Питає regularApi STATUS для неіснуючого замовлення: з відповіді видно, чи пароль правильний і чи API відповідає.
3. Кнопка «Пробна оплата 1 грн з автосписанням»: справжня оплата 1 грн з regularOn (наступне списання 1 грн через 30 днів,
   всього 2). Після оплати «Перевірити статус» показує, чи WayForPay створив автосписання (status Active).
   «Вимкнути пробне автосписання» знімає його (regularApi REMOVE), щоб більше нічого не списалось.
Номер пробного замовлення: flag regtest_ref. До звичайних оплат (таблиця payments) не потрапляє, доступів не відкриває.
"""
import logging
import os
import time
from datetime import datetime, timedelta

import httpx
from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

import db
import wfp

log = logging.getLogger("regtest")
PASSWORD = os.environ.get("WFP_PASSWORD", "").strip()
REG_API = "https://api.wayforpay.com/regularApi"
PAY_URL = "https://secure.wayforpay.com/pay?behavior=offline"


def _kb():
    return M([[B("🧪 Пробна оплата 1 грн з автосписанням", callback_data="rg:new")],
              [B("🔎 Перевірити статус", callback_data="rg:st")],
              [B("❌ Вимкнути пробне автосписання", callback_data="rg:off")]])


async def _api(kind, ref, **extra):
    body = {"requestType": kind, "merchantAccount": wfp.ACCOUNT, "merchantPassword": PASSWORD, "orderReference": ref, **extra}
    try:
        async with httpx.AsyncClient(timeout=30) as cl:
            r = await cl.post(REG_API, json=body)
        return r.json()
    except Exception as e:
        return {"reason": f"{type(e).__name__}: {str(e)[:150]}"}


def _d(dt):
    return dt.strftime("%d.%m.%Y")


async def report():
    lines = ["🔁 <b>Перевірка щомісячних автосписань WayForPay</b>\n",
             f"Магазин (WFP_ACCOUNT): <b>{wfp.ACCOUNT or 'не задано'}</b>",
             f"Ключ (WFP_SECRET): {'є ✅' if wfp.SECRET else 'немає ❌'}",
             f"Пароль магазину (WFP_PASSWORD): {'є ✅' if PASSWORD else 'немає ❌'}"]
    if not PASSWORD:
        lines.append("\n❗ Для автосписань агенту потрібен <b>Merchant password</b> з кабінету WayForPay "
                     "(Налаштування магазину). Додайте його в Railway → Variables змінною <code>WFP_PASSWORD</code>, "
                     "агент перезапуститься, і натисніть /avtospysannia ще раз. У чат пароль не надсилайте.")
    else:
        res = await _api("STATUS", f"vbtest_none_{int(time.time())}")
        code, reason = res.get("reasonCode"), res.get("reason", "")
        if str(code) in ("1104", "1102"):
            lines.append(f"\n❌ WayForPay не прийняв пароль або магазин: {reason} (код {code}). Перевірте WFP_PASSWORD.")
        else:
            lines.append(f"\n✅ Сервіс автосписань відповідає (код {code}: {reason}). Пароль підходить.")
    lines.append("\n<b>Як перевірити до кінця:</b> натисніть «Пробна оплата 1 грн», оплатіть карткою, потім «Перевірити статус». "
                 "Якщо статус <b>Active</b>, щомісячні автосписання в магазині Валентини працюють. Після перевірки натисніть "
                 "«Вимкнути пробне автосписання», щоб через 30 днів не списалась ще 1 грн.")
    return "\n".join(lines)


async def cmd(update, ctx, is_admin):
    if not is_admin(update.effective_user.id):
        return
    await update.message.reply_text(await report(), parse_mode="HTML", reply_markup=_kb())


async def on_cb(update, ctx, is_admin):
    from telegram.ext import ApplicationHandlerStop
    try:
        await _on_cb(update, ctx, is_admin)
    finally:
        raise ApplicationHandlerStop


async def _on_cb(update, ctx, is_admin):
    q = update.callback_query
    if not is_admin(q.from_user.id):
        return
    await q.answer()
    data, chat = q.data, q.message.chat_id
    if data == "rg:new":
        if not wfp.configured():
            await ctx.bot.send_message(chat, "❌ Не задано WFP_ACCOUNT або WFP_SECRET у Railway."); return
        ref, odate, name = f"vbreg_{q.from_user.id}_{int(time.time())}", int(time.time()), "Перевірка автосписання"
        now = datetime.now()
        data_ = {"merchantAccount": wfp.ACCOUNT, "merchantAuthType": "SimpleSignature", "merchantDomainName": wfp.DOMAIN,
                 "merchantTransactionSecureType": "AUTO", "orderReference": ref, "orderDate": odate, "amount": 1,
                 "currency": "UAH", "productName[]": name, "productPrice[]": 1, "productCount[]": 1, "language": "UA",
                 "merchantSignature": wfp.sign(wfp.ACCOUNT, wfp.DOMAIN, ref, odate, 1, "UAH", name, 1, 1),
                 "regularOn": 1, "regularMode": "monthly", "regularAmount": 1, "regularCount": 2,
                 "dateNext": _d(now + timedelta(days=30)), "dateEnd": _d(now + timedelta(days=65))}
        url, err = None, ""
        try:
            async with httpx.AsyncClient(timeout=30) as cl:
                r = await cl.post(PAY_URL, data=data_)
            url = r.json().get("url") if r.status_code == 200 else None
            err = "" if url else r.text[:300]
        except Exception as e:
            err = f"{type(e).__name__}: {str(e)[:200]}"
        if not url:
            await ctx.bot.send_message(chat, f"❌ WayForPay не дав посилання на оплату з автосписанням.\nВідповідь: {err}"); return
        db.flag_set("regtest_ref", ref)
        await ctx.bot.send_message(chat, "🧪 Пробна оплата <b>1 грн</b> з автосписанням (наступне 1 грн через 30 днів).\n"
                                         f"Оплатіть тут: {url}\n\nПісля оплати натисніть «Перевірити статус».",
                                   parse_mode="HTML", reply_markup=_kb(), disable_web_page_preview=True)
    elif data in ("rg:st", "rg:off"):
        ref = db.flag_get("regtest_ref")
        if not ref:
            await ctx.bot.send_message(chat, "Спершу натисніть «Пробна оплата 1 грн».", reply_markup=_kb()); return
        if not PASSWORD:
            await ctx.bot.send_message(chat, "❗ Немає WFP_PASSWORD у Railway, без нього статус автосписання не перевірити."); return
        if data == "rg:st":
            res = await _api("STATUS", ref)
            st = res.get("status") or "—"
            ok = "✅ <b>Автосписання створено і активне.</b> У магазині Валентини щомісячні списання працюють." if str(st).lower() == "active" \
                else f"⏳ Статус: <b>{st}</b> ({res.get('reason', '')}, код {res.get('reasonCode')}). Якщо ще не оплатили, оплатіть і перевірте знову."
            extra = f"\nНаступне списання: {res.get('dateNext', '—')}, сума {res.get('amount', '—')} {res.get('currency', '')}" if str(st).lower() == "active" else ""
            await ctx.bot.send_message(chat, ok + extra, parse_mode="HTML", reply_markup=_kb())
        else:
            res = await _api("REMOVE", ref)
            ok = str(res.get("reasonCode")) == "4100"
            await ctx.bot.send_message(chat, "✅ Пробне автосписання вимкнено, більше нічого не спишеться." if ok
                                       else f"⚠️ Не вдалось вимкнути: {res.get('reason', res)}. Можна вимкнути в кабінеті WayForPay.")


async def report_job(ctx):
    """30.11 (Тетяна): один раз після перезапуску адмінам звіт, чи готове автосписання частин. flag regtest_rep3011."""
    if db.flag_get("regtest_rep3011") == "1":
        return
    db.flag_set("regtest_rep3011", "1")
    import config as C
    text = await report()
    for a in C.ADMIN_IDS:
        try:
            await ctx.bot.send_message(a, text, parse_mode="HTML", reply_markup=_kb())
        except Exception as e:
            log.warning("regtest rep %s: %s", a, e)

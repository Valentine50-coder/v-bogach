"""30.11.2026 (Тетяна): курс Валентини «Ввімкни свою щитовидку» (платформа «Здорове тіло») в агенті.
Тексти з її повідомлень (скріни 30.11), обкладинка images/shchyt/cover.jpg, програма PDF на Google Drive (PDF_URL).
3 пакети зі спецціною, оплата на готових сторінках WayForPay Валентини (PAY), «Хочу оплату частинами» → заявка адмінам
(flag shc_parts:<uid>:<pkg>) і людині «Валентина напише вам». «Придбати окремі матеріали» → пост каналу (MAT_URL).
Входи: ?start=shchytovydka / metelyk / thyroid (кодові слова ЩИТОВИДКА і МЕТЕЛИК), кнопка старту soon:shchyt.
"""
import html
import logging
import os

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

import time

from telegram import KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import ApplicationHandlerStop

import config as C
import crm
import db
import promo
import wfp

log = logging.getLogger("shchyt")
NAME = "Курс «Ввімкни свою щитовидку»"
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "shchyt", "cover.jpg")
PDF_URL = "https://drive.google.com/file/d/17501Vz0jEd8WlkgbF_oz_jeHaEH3mMEa/view?usp=drivesdk"
MAT_URL = "https://t.me/health_vshvets/611"
PAY = {
    "self": "https://secure.wayforpay.com/page?vkh=6b0d611f-efb4-4360-ab2b-266c22d1dba8",
    "std": "https://secure.wayforpay.com/page?vkh=6b0d614c-f6ac-497e-98cb-256b22d1dba8",
    "ind": "https://secure.wayforpay.com/page?vkh=6b0d616d-a2d4-463f-a59b-24bd22d1dba8",
}
PKG_NAME = {"self": "Самостійний", "std": "Стандарт", "ind": "Індивідуальний"}
FULL = {"self": 4480, "std": 6130, "ind": 9775.2}      # повна (закреслена) ціна
STD = {"self": 3136, "std": 4291, "ind": 6842.5}       # стандартна ціна (сторінки WayForPay у PAY)
PARTS = 3
DAYS = 30

CAP = ("🦋 <b>«ВВІМКНИ СВОЮ ЩИТОВИДКУ»</b>\n\n"
       "<b>Освітньо-оздоровчий курс із комплексною програмою відновлення щитоподібної залози</b> "
       "при гіпотиреозі, АІТі, вузлах та кістах у щитовидці")
FOR = ("<b>КУРС «ВВІМКНИ СВОЮ ЩИТОВИДКУ» ДЛЯ ТИХ, ХТО:</b>\n\n"
       "✅ Має гіпотиреоз, АІТ, вузли та кісти у щитовидній залозі\n"
       "✅ Хоче зрозуміти свої причини збоїв у щитовидці\n"
       "✅ Перебуває на гормональній терапії, хоче оцінити її ефективність та можливість скасувати прийом гормонів\n"
       "✅ Не довіряє або розчарувався у підходах та лікуванні класичної медицини\n"
       "✅ Хоче дізнатись про ефективні натуральні засоби для підтримки та відновлення щитоподібної залози, без гормонів\n"
       "✅ Хоче сформувати раціон, який не посилюватиме запальні процеси в щитовидці, а припинить їх\n"
       "✅ Хоче позбутись інфекцій, що її руйнують, та дефіцитів, через які вона «голодує»\n"
       "✅ Хоче зменшити дози гормонів або взагалі скасувати їх вживання\n"
       "✅ Хоче ввести в ремісію аутоімунні захворювання, зокрема АІТ\n"
       "✅ <b>Хоче навчитись комплексно підтримувати свою щитоподібну залозу та відновити її, без гормональних препаратів!</b>")
PROG = ("<b>ЩО ВХОДИТЬ ДО 2-ТИЖНЕВОЇ ПРОГРАМИ КУРСУ:</b>\n\n"
        "🦋 детальні розбори та правильне тлумачення аналізів та досліджень\n"
        "🦋 лікувальні протоколи харчування, продуктові кошики, готові раціони та рецепти при АІТ, вузловому зобі та гіпотиреозі\n"
        "🦋 нутрицевтичні схеми (добавки, натуральні засоби) для підтримки щитоподібної залози\n"
        "🦋 рекомендації з фізнавантажень та антистрес-методики\n"
        "🦋 легка та проста подача складних тем, записи уроків з усіма роз'ясненнями та чек-листи, гайди з <b>доступом НАЗАВЖДИ</b>❗\n\n"
        "<b>А ТАКОЖ:</b>\n"
        "▪️ зворотний зв'язок та можливість поставити свої запитання в чаті учасників зі щоденною підтримкою\n"
        "▪️ 1 живий ефір із запитаннями та відповідями від мене\n"
        "▪️ спеціальні знижки у магазинах вітамінів та добавок та аналізів у лабораторіях 🧪")
RES = ("<b>ЩО ВИ ОТРИМАЄТЕ В РЕЗУЛЬТАТІ ЗАСТОСУВАННЯ ОТРИМАНИХ ЗНАНЬ НА КУРСІ</b> 💚:\n\n"
       "✅ Усунете запалення в організмі, знизите антитіла до щитоподібної залози\n"
       "✅ Покращите роботу своєї щитовидки та всі аналізи щитовидного профілю\n"
       "✅ Звільните раціон від прозапальних продуктів, навчитеся смачно й корисно харчуватися, зникне тяга до солодкого, випічки\n"
       "✅ Якісно усунете дефіцити важливих мікро- та макроелементів\n"
       "✅ Загоїте «дірявий кишківник» та позбудетесь здуття й закрепів\n"
       "✅ Позбавитесь зайвої ваги\n\n"
       "<b>А ТАКОЖ:</b>\n"
       "💙 Відрегулюєте рівень холестерину та цукру в крові\n"
       "💙 Покращите роботу мозку, пам'ять, рівень енергії та працездатності\n"
       "💙 Підтримаєте статеві гормони, нормалізуєте цикл, лібідо, покращите фертильність\n"
       "💙 Поліпшите стан шкіри та суглобів, усунувши дефіцити та запальні процеси\n"
       "💙 <b>ЗДИВУЄТЕ ОТРИМАНИМИ РЕЗУЛЬТАТАМИ СВОГО ЛІКАРЯ-ЕНДОКРИНОЛОГА ТА ІНШИХ СВОЇХ ЛІКАРІВ!</b>\n\n"
       "<b>ОБИРАЙТЕ ПАКЕТ УЧАСТІ</b> та приєднуйтесь до курсу, аби отримати знання, що можуть змінити якість вашого життя! 👇")
PKG = {
    "self": ("<b>САМОСТІЙНИЙ</b>\n\n2 тижні навчальної програми курсу з відео, гайдами, тестами\n"
             "Промокоди для знижок у лабораторіях та сайтах з добавками\n"
             "Доступ до каналу з усіма матеріалами <b>НАЗАВЖДИ</b>❗\n<i>Без підтримки</i>\n\n"
             "<b>3136 грн</b> (<s>4480 грн</s>)"),
    "std": ("<b>СТАНДАРТ</b>\n\n2 тижні навчальної програми курсу з відео, гайдами, тестами\n"
            "Промокоди для знижок у лабораторіях та сайтах з добавками\n"
            "Доступ до каналу з усіма матеріалами <b>НАЗАВЖДИ</b>❗\n"
            "Доступ до 1 «живого» ефіру «питання-відповідь»\n"
            "Доступ до чату щоденної підтримки\n\n"
            "<b>4291 грн</b> (<s>6130 грн</s>)"),
    "ind": ("<b>ІНДИВІДУАЛЬНИЙ</b>\n\nВсе, що є в тарифі «Стандарт» +\n"
            "Індивідуальна консультація (з детальним розбором анкети, всіх обстежень)\n"
            "Індивідуальні комплексні рекомендації (з харчування, прийому добавок, детоксикації, усунення дефіцитів)\n"
            "Персональний супровід протягом місяця!\n"
            "Прямий зв'язок з фахівцем\n\n"
            "<b>6842,5 грн</b> (<s>9775,2 грн</s>)\n\n"
            "<i>Є можливість розтермінування на всіх пакетах</i>❗"),
}


def kb_main():
    return M([[B("ПОДРОБИЦІ КУРСУ", url=PDF_URL), B("Пакет «Самостійний»", callback_data="shc:p:self")],
              [B("Пакет «Стандарт»", callback_data="shc:p:std"), B("Пакет «Індивідуальний»", callback_data="shc:p:ind")],
              [B("Придбати окремі матеріали", url=MAT_URL)]])


def half(p):
    return round(FULL[p] / 2, 2)


def kb_pkg(p):
    rows = [[B("Приєднатися", url=PAY[p])], [B("Хочу оплату частинами", callback_data=f"shc:parts:{p}")]]
    if promo.on():  # 30.11: до 31.12 знижка 50% від повної ціни
        rows.append([B(f"🔥 Скористатися знижкою 50% · {promo.fmt(half(p))} грн", callback_data=f"shc:half:{p}")])
    return M(rows)


def split(total):
    a = int(total // PARTS)
    return [round(total - a * (PARTS - 1), 2)] + [a] * (PARTS - 1)


def _who(u):
    return (f"{u.full_name or ''} " + (f"@{u.username}" if u.username else "")).strip() + f" (ID {u.id})"


async def _admins(bot, text):
    for a in C.ADMIN_IDS:
        try:
            await bot.send_message(a, text, parse_mode="HTML")
        except Exception as e:
            log.warning("admins %s: %s", a, e)


async def _invoice(ctx, chat, u, kind, amount, name, text):
    url = await wfp.create_invoice(u.id, kind, amount, "UAH", name)
    if url:
        crm.log_ev(u.id, "invoice", f"{kind}|{amount}")
        await ctx.bot.send_message(chat, text, parse_mode="HTML", reply_markup=M([[B(f"💳 Оплатити {promo.fmt(amount)} грн", url=url)]]))
        await _admins(ctx.bot, f"💳 {html.escape(_who(u))} взяв(ла) посилання: {html.escape(name)}, {promo.fmt(amount)} грн.")
    else:
        await ctx.bot.send_message(chat, "Щось пішло не так з оплатою 🙈 Я вже передала Валентині, вона напише вам особисто ❤")
        await _admins(ctx.bot, f"⚠️ Не створився рахунок ({html.escape(wfp.LAST_ERROR or '?')}): {html.escape(name)}, {html.escape(_who(u))}")


def _plan(uid):
    v = db.flag_get(f"shc_pi:{uid}")
    if not v:
        return None
    p, name, phone, total = v.split("|")
    return p, name, phone, float(total)


async def pay_part(ctx, chat, u, n):
    pl = _plan(u.id)
    if not pl or not 1 <= n <= PARTS:
        return
    p, _, _, total = pl
    amount = split(total)[n - 1]
    await _invoice(ctx, chat, u, f"shp{n}{p}", amount, f"{NAME}, пакет «{PKG_NAME[p]}», платіж {n}/{PARTS}",
                   f"<b>Платіж {n} з {PARTS}</b> · пакет «{PKG_NAME[p]}»: <b>{promo.fmt(amount)} грн</b> 👇")


async def show(ctx, chat, uid):
    crm.log_ev(uid, "shchyt")
    if os.path.exists(IMG):
        with open(IMG, "rb") as f:
            await ctx.bot.send_photo(chat, f)
    else:
        await ctx.bot.send_message(chat, CAP, parse_mode="HTML")
    await ctx.bot.send_message(chat, FOR, parse_mode="HTML")
    await ctx.bot.send_message(chat, PROG, parse_mode="HTML")
    await ctx.bot.send_message(chat, RES, parse_mode="HTML", reply_markup=kb_main())


async def on_cb(ctx, u, chat, data, notify_admins):
    parts = data.split(":")
    if parts[1] == "all":
        await ctx.bot.send_message(chat, "<b>ОБИРАЙТЕ ПАКЕТ УЧАСТІ</b> 👇", parse_mode="HTML", reply_markup=kb_main())
    elif parts[1] == "p" and len(parts) > 2 and parts[2] in PKG:
        crm.log_ev(u.id, "shchyt_pkg", parts[2])
        await ctx.bot.send_message(chat, PKG[parts[2]], parse_mode="HTML", reply_markup=kb_pkg(parts[2]))
    elif parts[1] == "half" and len(parts) > 2 and parts[2] in PKG:
        p = parts[2]
        if not promo.on():
            await ctx.bot.send_message(chat, PKG[p], parse_mode="HTML", reply_markup=kb_pkg(p))
            return
        await _invoice(ctx, chat, u, f"shh{p}", half(p), f"{NAME}, пакет «{PKG_NAME[p]}», знижка 50%",
                       f"🔥 <b>Пакет «{PKG_NAME[p]}» зі знижкою 50%</b>\n\n<s>{promo.fmt(FULL[p])} грн</s> "
                       f"<b>{promo.fmt(half(p))} грн</b> <i>(до 31 грудня)</i> 👇")
    elif parts[1] == "parts" and len(parts) > 2 and parts[2] in PKG:
        p = parts[2]
        ctx.user_data["shc"] = {"p": p, "step": "name"}
        await ctx.bot.send_message(chat, f"<b>Оплата частинами, пакет «{PKG_NAME[p]}»</b> ❤\n\n"
                                         f"Розділимо суму на <b>{PARTS} платежі</b>, кожен наступний через {DAYS} днів.\n\n"
                                         "Напишіть, будь ласка, ваше <b>прізвище та ім'я</b> 👇", parse_mode="HTML")
    elif parts[1] == "pp" and len(parts) > 2 and parts[2].isdigit():
        await pay_part(ctx, chat, u, int(parts[2]))


def _is_menu(txt):
    try:
        import texts as T
        flat = [x for row in T.BTN_BOTTOM for x in (row if isinstance(row, (list, tuple)) else [row])]
        return any(txt == (x[0] if isinstance(x, (list, tuple)) else x) for x in flat)
    except Exception:
        return False


async def on_msg(update, ctx, bottom_fn):
    """Крок анкети розтермінування: ПІБ, потім телефон (кнопка «Надіслати номер» або текстом)."""
    st = ctx.user_data.get("shc")
    m = update.effective_message
    if not st or not m:
        return
    u = update.effective_user
    txt = (m.text or "").strip()
    if txt.startswith("/") or _is_menu(txt):  # людина вийшла кнопкою меню: анкету скасовуємо
        ctx.user_data.pop("shc", None)
        return
    if st["step"] == "name":
        if len(txt) < 3:
            await m.reply_text("Напишіть, будь ласка, прізвище та ім'я 🙏")
            raise ApplicationHandlerStop
        st["name"] = txt.replace("|", " ")[:80]
        st["step"] = "phone"
        await m.reply_text("Дякую! Тепер ваш <b>номер телефону</b>: натисніть кнопку нижче або напишіть його 👇", parse_mode="HTML",
                           reply_markup=ReplyKeyboardMarkup([[KeyboardButton("📱 Надіслати мій номер", request_contact=True)]],
                                                            resize_keyboard=True, one_time_keyboard=True))
        raise ApplicationHandlerStop
    phone = m.contact.phone_number if m.contact else txt
    if sum(ch.isdigit() for ch in phone) < 9:
        await m.reply_text("Схоже, це не номер телефону 🙈 Натисніть кнопку «📱 Надіслати мій номер» або напишіть його цифрами.")
        raise ApplicationHandlerStop
    p = st["p"]
    ctx.user_data.pop("shc", None)
    total = half(p) if promo.on() else STD[p]
    db.flag_set(f"shc_pi:{u.id}", f"{p}|{st['name']}|{phone.replace('|', ' ')}|{total}")
    am = split(total)
    lines = "\n".join(f"{i}. <b>{promo.fmt(a)} грн</b>" + (" зараз" if i == 1 else f" через {DAYS * (i - 1)} днів")
                       for i, a in enumerate(am, 1))
    await m.reply_text("Записала ❤", reply_markup=bottom_fn(ctx, u.id))
    await m.reply_text(f"<b>Пакет «{PKG_NAME[p]}» частинами</b>\n\nЗагалом <b>{promo.fmt(total)} грн</b>"
                       + (" <i>(зі знижкою 50% до 31 грудня)</i>" if promo.on() else "") + f":\n{lines}\n\n"
                       "Про кожен наступний платіж я нагадаю вам сама 😉", parse_mode="HTML",
                       reply_markup=M([[B(f"💳 Оплатити 1-й платіж · {promo.fmt(am[0])} грн", callback_data="shc:pp:1")]]))
    await _admins(ctx.bot, f"🦋 <b>Щитовидка, оплата частинами</b>, пакет «{PKG_NAME[p]}», {promo.fmt(total)} грн\n"
                           f"{html.escape(st['name'])}, {html.escape(phone)}\n{html.escape(_who(u))}")
    raise ApplicationHandlerStop


async def on_paid(ctx, uid, kind, amount, cur):
    """kind shh<p> (знижка 50%) або shp<n><p> (частини). True, якщо це оплата курсу."""
    if not kind.startswith(("shh", "shp")):
        return False
    u = db.get_user(uid)
    who = ((u["name"] if u else "") + (f" @{u['username']}" if u and u["username"] else "")).strip() + f" (ID {uid})"
    if kind.startswith("shh"):
        p, n = kind[3:], 0
    else:
        n, p = int(kind[3]), kind[4:]
    pl = _plan(uid)
    extra = f"\n{html.escape(pl[1])}, {html.escape(pl[2])}" if pl and n else ""
    crm.log_ev(uid, "paid", f"{amount}|щитовидка {p}" + (f" {n}/{PARTS}" if n else ""))
    if n and n < PARTS:
        db.flag_set(f"shc_inst:{uid}", f"{n + 1}|{int(time.time()) + DAYS * 86400}|0")
    elif n:
        db.flag_set(f"shc_inst:{uid}", "done")
    if n in (0, 1):
        msg = (f"<b>Дякую, оплату {promo.fmt(amount)} грн отримала!</b> ❤\n\n"
               "Ви з нами на курсі <b>«Ввімкни свою щитовидку»</b> 🦋 <i>Валентина надішле вам доступ найближчим часом.</i>")
    else:
        msg = f"<b>Платіж {n} з {PARTS} отримала, дякую!</b> ❤" + (" Курс повністю оплачено 😉" if n == PARTS else "")
    try:
        await ctx.bot.send_message(uid, msg, parse_mode="HTML")
    except Exception as e:
        log.warning("paid msg %s: %s", uid, e)
    what = "знижка 50%" if not n else f"платіж {n}/{PARTS}"
    await _admins(ctx.bot, f"✅ <b>Щитовидка, пакет «{PKG_NAME.get(p, p)}»</b>: {what}, {promo.fmt(amount)} {cur}\n"
                           f"{html.escape(who)}{extra}" + ("\n👉 <b>Надішліть людині доступ до курсу.</b>" if n in (0, 1) else ""))
    return True


async def remind_job(ctx):
    now = int(time.time())
    for k, v in db.kv_prefix("shc_inst:"):
        if not v or v == "done":
            continue
        n, due, sent = (v.split("|") + ["0"])[:3]
        if int(due) > now or sent == "1":
            continue
        uid = int(k.split(":")[1])
        pl = _plan(uid)
        if not pl:
            continue
        amount = split(pl[3])[int(n) - 1]
        try:
            await ctx.bot.send_message(uid, f"🦋 Нагадую про <b>{n}-й платіж</b> за курс «Ввімкни свою щитовидку»: "
                                            f"<b>{promo.fmt(amount)} грн</b> ❤", parse_mode="HTML",
                                       reply_markup=M([[B(f"💳 Оплатити {promo.fmt(amount)} грн", callback_data=f"shc:pp:{n}")]]))
            db.flag_set(k, f"{n}|{due}|1")
            await _admins(ctx.bot, f"⏰ Щитовидка: нагадала про {n}-й платіж, {html.escape(pl[1])}, {html.escape(pl[2])} (ID {uid})")
        except Exception as e:
            log.warning("remind %s: %s", uid, e)

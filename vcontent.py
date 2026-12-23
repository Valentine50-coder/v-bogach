"""12.12.2026 (Тетяна): для Валентини (адмінів) «Мій контент»:
- закріплене повідомлення + рядок нижнього меню адмінів: 📅 МІЙ КОНТЕНТ / 🎓 УРОКИ ТЕТЯНИ / 📋 МІЙ ПЛАН;
- сторінка всіх каруселей (agents/kyshkivnyk/posts, збирач tools/gallery.py) з кнопками ?start=sl_<key> (слайди в чат)
  і ?start=zm_<key> (хочу змінити: агент збирає текст/фото/голосове і пересилає іншим адмінам, таблиця vc_changes, /zminy);
- уроки «25 ідей для контенту» в агенті Тетяни (?start=q25 у content_tatiana_bot);
- план роботи на грудень-січень (PLAN).
Разово pin_job (flag vc_pin1212)."""
import base64
import datetime as dt
import html
import logging
import os

import httpx

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M, KeyboardButton
from telegram.constants import ParseMode
from telegram.ext import ApplicationHandlerStop

import config as C
import db

log = logging.getLogger("vcontent")
PAGE = "https://tafijcuktetana12-coder.github.io/agents/kyshkivnyk/posts/?v=2312"
LESSONS = "https://t.me/content_tatiana_bot?start=q25"
BTN_CONTENT, BTN_LESSONS, BTN_PLAN = "📅 МІЙ КОНТЕНТ", "🎓 УРОКИ ТЕТЯНИ", "📋 МІЙ ПЛАН"
BTN_MONT = "🎬 МОНТАЖ ВІДЕО"
MONT = "https://t.me/content_tatiana_bot?start=vmont"
ROW = [BTN_CONTENT, BTN_MONT]
ROW2 = [BTN_LESSONS, BTN_PLAN]
MONT_TEXT = ("🎬 <b>Монтаж відео</b>\n\n"
             "Натисніть кнопку, відкриється агент Тетяни. Надішліть туди відео, і він зробить монтаж у вашому шаблоні: "
             "без пауз, субтитри у ваших кольорах, ключові слова вгорі, фото і кусочки відео за змістом. "
             "Свої фото чи відео теж можна додати.\n\n<b>5 відео безкоштовно</b> ❤")

CONTENT = ("📅 <b>Мій контент</b>\n\n"
           "Усі ваші каруселі на грудень і січень, <b>і ті, що вже вийшли, і заплановані</b>, на одній сторінці. "
           "У кожній каруселі слайди, опис з кнопкою «Скопіювати» і дві кнопки:\n"
           "• <b>«📲 Надіслати слайди в чат»</b>: агент пришле слайди сюди, звідси легко зберегти в галерею;\n"
           "• <b>«✏️ Хочу змінити»</b>: напишіть, що змінити (текст, фото на першому слайді, будь-що), і я передам Тетяні.\n\n"
           "Карусель дня, як і раніше, приходить сюди щодня сама ❤")
LESSONS_TEXT = ("🎓 <b>Уроки Тетяни: «25 ідей для контенту»</b>\n\n"
                "Усі 25 уроків відкриті для вас одразу, списком. Натисніть кнопку, відкриється агент Тетяни, "
                "і там оберіть будь-який урок. <i>Раджу проходити по одному на день і одразу пробувати на своїй ніші.</i>")
ASK = ("✏️ <b>Що змінити в каруселі «{t}»?</b>\n\n"
       "Напишіть текстом або надиктуйте голосовим. Якщо хочете <b>інше фото на першому слайді</b>, надішліть його сюди. "
       "Можна кількома повідомленнями, я все зберу і передам Тетяні. Коли закінчите, натисніть «✅ Готово».")
GOT = "Записала ✅ Ще щось? Пишіть або натисніть «✅ Готово»."
DONE = "Дякую! Усі зміни передала Тетяні, вона виправить карусель ❤"

PLAN = [
    "📋 <b>План на грудень і січень</b>\n\n"
    "Валентино, ось як вести блог, щоб <b>приходили нові люди</b>, а не тільки ті, хто вже вас знає. "
    "Це система Тетяни, за якою вона піднімала свій блог і блоги учениць.\n\n"
    "<b>Головна думка</b>\n"
    "Instagram спершу показує ваш пост підписникам. Якщо їм цікаво, якщо вони дивляться, лайкають і пересилають, "
    "наступного дня він веде пост на нових людей. Тому в блозі мають працювати дві речі одночасно: контент, який "
    "<b>догріває своїх</b>, і контент, який <b>приводить нових</b>. Орієнтир приблизно 50 на 50.",

    "🆓 <b>Безкоштовне просування: 10 хвилин на день</b>\n\n"
    "<b>1. Раз на місяць чистіть «Читачів».</b> Зайдіть у розділ «Читачі» і видаліть деактивовані акаунти: "
    "видалені, заблоковані, покинуті сторінки. Вони ніколи не побачать пост і не поставлять лайк, а Instagram "
    "перевіряє пост саме на підписниках. Чим більше «мертвих», тим гірше хороший пост проходить цю перевірку.\n\n"
    "<b>2. Тричі на день заходьте в гості до своїх.</b> Відкривайте сторіс своїх підписників і реагуйте: сердечко, лайк, "
    "коротка відповідь. Не до всіх одразу, а до тих, кого бачите першими. Без програм і накруток, руками. "
    "Люди згадують про вас, заходять, лайкають, пишуть, а це ті самі живі реакції, з якими пост іде на нових людей.\n\n"
    "<b>3. Підписуйтесь на тих, хто може стати вашою клієнткою.</b> Наприклад, на підписниць ваших конкуренток "
    "і акаунтів на теми здоров'я, харчування, мам і дітей. Підписуйтесь, ставте лайки на їхні пости і сторіс, "
    "коментуйте пости живими словами, не «супер» чи смайликом. Людина бачить вас, заходить у ваш профіль, "
    "і якщо там корисні каруселі, лишається з вами.\n\n"
    "<b>4. Не видаляйте ефіри й продаючі пости через малі перегляди.</b> Їх дивляться найтепліші: ваші клієнтки "
    "й ті, хто давно за вами спостерігає. Саме вони купують.\n\n"
    "<b>5. Мікс контенту:</b> особистий, розважальний, експертний і продаючий. Продаючого приблизно 10%, "
    "а самі продажі ведемо тут, в агенті, де люди вже теплі.\n\n"
    "<i>Це досвід Тетяни, а не офіційні правила Instagram. Спробуйте місяць і подивіться на статистику.</i>",

    "🗓 <b>Що публікувати щодня</b>\n\n"
    "<b>1. Карусель з агента.</b> Вона вже готова і приходить сюди щодня. Збережіть слайди, скопіюйте опис і "
    "викладіть. Усі каруселі наперед: кнопка «📅 МІЙ КОНТЕНТ».\n\n"
    "<b>2. Особисте: у сторіс і на сторінці.</b> Ваша історія, ваші фото, щось із життя: сніданок, прогулянка, "
    "робочий день, що ви зараз читаєте чи готуєте. А на сторінку, не тільки в сторіс, викладайте особисті фото, "
    "свої інсайти, підсумки року, подорожі. Людям важливо бачити живу Валентину, а не тільки поради.\n\n"
    "<b>3. Коротке відео голосом з субтитрами.</b> 30-60 секунд на одну тему: одна думка, одна порада. "
    "Субтитри і обробку робить агент Тетяни @content_tatiana_bot, кнопка «🎬 Субтитри + обробка відео».",

    "🔁 <b>Що публікувати через день</b>\n\n"
    "<b>Відео-пояснення до 3 хвилин</b> (наприклад, понеділок, середа, п'ятниця). Формат короткого ефіру: ви "
    "сідаєте і спокійно пояснюєте одну тему, наприклад <i>«чому здуття ввечері»</i> чи <i>«які аналізи здати після свят»</i>. "
    "Субтитри не обов'язкові. На початок відео накладаємо тільки <b>назву теми</b> великим текстом, щоб людина "
    "одразу розуміла, про що мова.\n\n"
    "<b>Вірусний наглядний пост через ChatGPT</b> (вівторок, четвер, субота). Загальна тригерна тема з місточком "
    "до здоров'я. Наприклад: <i>«Що буде з вашим тілом, якщо місяць не їсти цукор»</i>, <i>«Тарілка нутриціолога "
    "і тарілка після свят»</i>, <i>«Що насправді в склянці фрешу»</i>. Картинку робите в ChatGPT, текст короткий і чіпкий.\n\n"
    "<b>Мультфільм про здоров'я</b> (понеділок, середа, п'ятниця). Короткий анімований ролик, де кишківник, "
    "щитовидка чи цукор стають героями: <i>«Кишківник після олів'є»</i>, <i>«Щитовидка просить відпочинку»</i>.",

    "✅ <b>Ваш день коротко</b>\n\n"
    "• щодня: карусель з агента, особисте в сторіс, коротке відео з субтитрами, 10 хвилин у гості до підписниць "
    "і до тих, хто може стати клієнткою;\n"
    "• кілька разів на тиждень: особисте на сторінці (фото, інсайти, подорожі, підсумки року);\n"
    "• пн, ср, пт: відео-пояснення до 3 хвилин + мультфільм;\n"
    "• вт, чт, сб: вірусний наглядний пост через ChatGPT;\n"
    "• раз на місяць: чистка «Читачів».\n\n"
    "Вчитися можна в уроках Тетяни «25 ідей для контенту»: кнопка «🎓 УРОКИ ТЕТЯНИ». "
    "А якщо щось у каруселі хочете змінити, відкрийте «📅 МІЙ КОНТЕНТ» і натисніть «✏️ Хочу змінити» ❤",
]


GH_REPO = os.environ.get("GITHUB_REPO", "Valentine50-coder/v-bogach")
GH_BRANCH = "zminy"


async def gh_save(path, data: bytes, message):
    """12.12: копія змін у GitHub (гілка zminy), щоб Claude щодня о 20:00 їх розбирав. Без GITHUB_TOKEN мовчки пропускає."""
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if not tok:
        return False
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    api = "https://api.github.com/repos/" + GH_REPO
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get(f"{api}/git/ref/heads/{GH_BRANCH}", headers=h)
        if r.status_code != 200:
            m = await c.get(f"{api}/git/ref/heads/main", headers=h)
            m.raise_for_status()
            await c.post(f"{api}/git/refs", headers=h, json={"ref": f"refs/heads/{GH_BRANCH}", "sha": m.json()["object"]["sha"]})
        r = await c.put(f"{api}/contents/{path}", headers=h, json={"message": message, "branch": GH_BRANCH,
                                                                    "content": base64.b64encode(data).decode()})
        return r.status_code < 300


def is_admin(uid):
    return uid in C.ADMIN_IDS


def kb_row():
    return [KeyboardButton(t) for t in ROW]


def kb_rows():
    return [kb_row(), [KeyboardButton(t) for t in ROW2], __import__("vkar").kb_row()]  # 22.12: каруселі з її тексту


def kb_content():
    return M([[B("📖 Мій контент: пости, рілс, сторіс", web_app=__import__("telegram").WebAppInfo(PAGE))], [B("📌 Карусель на сьогодні", callback_data="vc:today")],
              [B("🎬 Монтаж відео", url=MONT)],
              [B("🎓 Уроки Тетяни", url=LESSONS)], [B("📋 Мій план на грудень-січень", callback_data="vc:plan")]])


def _post(key):
    import instaposts as I
    return next((p for p in I.POSTS if p[0] == key), None)


def _ensure():
    with db.conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS vc_changes (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT, uid INTEGER, "
                  "kind TEXT, text TEXT, at TEXT)")


async def send_plan(bot, chat):
    for part in PLAN:
        await bot.send_message(chat, part, parse_mode=ParseMode.HTML)


async def send_today(bot, chat):
    import instaposts as I
    today = dt.datetime.now(I.TZ).strftime("%Y-%m-%d")
    ps = [p for p in I.POSTS if p[1] and p[1].startswith(today)]
    if not ps:
        await bot.send_message(chat, "На сьогодні каруселі в розкладі немає. Усі каруселі: «📅 МІЙ КОНТЕНТ» ❤")
        return
    for p in ps:
        await I.send_post(bot, chat, p[0], p[2], p[3])


async def start_arg(update, ctx, arg):
    """З start(): sl_<key> / zm_<key>. True, якщо оброблено."""
    u = update.effective_user
    if not (arg.startswith("sl_") or arg.startswith("zm_")) or not is_admin(u.id):
        return False
    key = arg[3:]
    p = _post(key)
    chat = update.effective_chat.id
    if not p:
        await ctx.bot.send_message(chat, "Не знайшла цю карусель 🙈 Відкрийте «📅 МІЙ КОНТЕНТ» ще раз.")
        return True
    if arg.startswith("sl_"):
        import instaposts as I
        await I.send_post(ctx.bot, chat, key, p[2], p[3])
        return True
    ctx.user_data["vc_zm"] = key
    await ctx.bot.send_message(chat, ASK.format(t=html.escape(p[2])), parse_mode=ParseMode.HTML,
                               reply_markup=M([[B("✅ Готово", callback_data="vc:done")], [B("Скасувати", callback_data="vc:cancel")]]))
    return True


async def on_msg(update, ctx):
    """group -6: кнопки адмінського рядка меню і збір змін (поки vc_zm)."""
    u, m = update.effective_user, update.effective_message
    if not u or not m or not is_admin(u.id):
        return
    t = (m.text or "").strip()
    if t == BTN_CONTENT:
        await m.reply_text(CONTENT, parse_mode=ParseMode.HTML, reply_markup=kb_content(), disable_web_page_preview=True)
        raise ApplicationHandlerStop
    if t == BTN_LESSONS:
        await m.reply_text(LESSONS_TEXT, parse_mode=ParseMode.HTML, reply_markup=M([[B("🎓 Відкрити уроки", url=LESSONS)]]))
        raise ApplicationHandlerStop
    if t == BTN_MONT:
        await m.reply_text(MONT_TEXT, parse_mode=ParseMode.HTML, reply_markup=M([[B("🎬 Змонтувати відео", url=MONT)]]))
        raise ApplicationHandlerStop
    if t == BTN_PLAN:
        await send_plan(ctx.bot, m.chat_id)
        raise ApplicationHandlerStop
    key = ctx.user_data.get("vc_zm")
    if not key or (t.startswith("/")):
        return
    p = _post(key)
    kind = "photo" if m.photo else "voice" if (m.voice or m.audio) else "video" if (m.video or m.video_note) else "doc" if m.document else "text"
    _ensure()
    with db.conn() as c:
        c.execute("INSERT INTO vc_changes (key, uid, kind, text, at) VALUES (?, ?, ?, ?, ?)",
                  (key, u.id, kind, m.text or m.caption or "", dt.datetime.now().strftime("%Y-%m-%d %H:%M")))
    try:  # 12.12: копія в GitHub для щоденного розбору Claude о 20:00
        now = dt.datetime.now()
        base = f"zminy/{now:%Y-%m-%d}/{now:%H%M%S}_{key}"
        note = f"# {key} · {p[1] if p else ''} · {p[2] if p else ''}\n\nвід {u.full_name} ({u.id}), {now:%d.%m %H:%M}\n\n{m.text or m.caption or '[' + kind + ']'}\n"
        await gh_save(base + ".md", note.encode(), f"zminy {key}")
        if m.photo or m.voice or m.document:
            f = await ctx.bot.get_file((m.photo[-1] if m.photo else m.voice or m.document).file_id)
            ext = ".jpg" if m.photo else ".ogg" if m.voice else os.path.splitext(getattr(m.document, "file_name", "") or ".bin")[1]
            await gh_save(base + ext, bytes(await f.download_as_bytearray()), f"zminy {key} file")
    except Exception as e:
        log.warning("vc gh %s: %s", key, e)
    head = (f"✏️ <b>Зміни до каруселі</b> «{html.escape(p[2] if p else key)}» (<code>{key}</code>, {p[1] if p else ''})\n"
            f"від {html.escape(u.full_name or str(u.id))}:")
    for a in C.ADMIN_IDS:
        if a == u.id:
            continue
        try:
            await ctx.bot.send_message(a, head, parse_mode=ParseMode.HTML)
            await ctx.bot.copy_message(a, m.chat_id, m.message_id)
        except Exception as e:
            log.warning("vc fwd %s: %s", a, e)
    await m.reply_text(GOT, reply_markup=M([[B("✅ Готово", callback_data="vc:done")]]))
    raise ApplicationHandlerStop


async def on_cb(update, ctx):
    q = update.callback_query
    if not q or not is_admin(q.from_user.id):
        return
    await q.answer()
    d = q.data
    if d == "vc:today":
        await send_today(ctx.bot, q.message.chat_id)
    elif d == "vc:plan":
        await send_plan(ctx.bot, q.message.chat_id)
    elif d in ("vc:done", "vc:cancel"):
        had = ctx.user_data.pop("vc_zm", None)
        await ctx.bot.send_message(q.message.chat_id, DONE if (d == "vc:done" and had) else "Добре, скасувала ❤")
    raise ApplicationHandlerStop


async def zminy_cmd(update, ctx):
    """/zminy: останні 30 побажань змін до каруселей."""
    if not is_admin(update.effective_user.id):
        return
    _ensure()
    with db.conn() as c:
        rows = c.execute("SELECT key, kind, text, at FROM vc_changes ORDER BY id DESC LIMIT 30").fetchall()
    if not rows:
        await update.effective_message.reply_text("Змін до каруселей поки немає.")
        return
    lines = [f"• <code>{k}</code> {at}: {html.escape((tx or '')[:150]) or '[' + kind + ']'}" for k, kind, tx, at in rows]
    await update.effective_message.reply_text("✏️ <b>Побажання змін до каруселей</b>\n\n" + "\n".join(lines), parse_mode=ParseMode.HTML)


async def pin_job(ctx):
    """Разово (flag vc_pin1212): адмінам закріплене «Мій контент» + новий рядок меню."""
    if db.flag_get("vc_pin1212b") == "1":
        return
    db.flag_set("vc_pin1212b", "1")
    import crm
    import texts as T
    from telegram import ReplyKeyboardMarkup
    rows = [[KeyboardButton(t) for t, _ in row] for row in T.BTN_BOTTOM] + [[KeyboardButton(crm.BTN)]] + kb_rows()
    kb = ReplyKeyboardMarkup(rows, resize_keyboard=True, is_persistent=False)
    for a in C.ADMIN_IDS:
        try:
            await ctx.bot.send_message(a, "Унизу в меню нові кнопки: <b>📅 МІЙ КОНТЕНТ</b>, <b>🎬 МОНТАЖ ВІДЕО</b>, <b>🎓 УРОКИ ТЕТЯНИ</b> і <b>📋 МІЙ ПЛАН</b> 👇",
                                       parse_mode=ParseMode.HTML, reply_markup=kb)
            m = await ctx.bot.send_message(a, CONTENT, parse_mode=ParseMode.HTML, reply_markup=kb_content(), disable_web_page_preview=True)
            try:
                await ctx.bot.pin_chat_message(a, m.message_id, disable_notification=True)
            except Exception as e:
                log.warning("vc pin %s: %s", a, e)
        except Exception as e:
            log.warning("vc pin_job %s: %s", a, e)

"""22.12.2026 (Тетяна «+»): «📝 Зробити карусель» для Валентини (адміни). Вона надсилає СВІЙ текст, агент розкладає його
по слайдах (кожен слайд з нового абзацу через порожній рядок, перший рядок = заголовок) і малює слайди в дизайні Тетяни
в кольорах Валентини (Pillow, без AI і без ключів). Фото через один: її фото / естетика (images/kar/me, images/kar/aes,
її завантажені /data/vkar/me). Під кожним слайдом «🔄 Інше фото» і «📷 Своє фото», у кінці альбомом / файлами.
Стан у kv vk:<sid> (json), картинки в <DATA>/vkar/<sid>/<n>.jpg."""
import glob
import html
import io
import json
import logging
import os
import re
import secrets

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M, InputMediaPhoto, KeyboardButton
from telegram.constants import ParseMode
from telegram.ext import ApplicationHandlerStop

import config as C
import db

log = logging.getLogger("vkar")
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(os.path.abspath(os.environ.get("DB_PATH", "bot.db"))), "vkar")
BTN = "📝 ЗРОБИТИ КАРУСЕЛЬ"
W, H = 1080, 1350
G, G2, MINT, P, WH = (15, 61, 46), (29, 107, 71), (227, 243, 232), (232, 69, 127), (255, 255, 255)
NAME = "Валентина Швець · health-коуч"
MAXS = 10

ASK = ("📝 <b>Зробити карусель з вашого тексту</b>\n\n"
       "Надішліть сюди текст каруселі одним повідомленням.\n\n"
       "<b>Як розділити на слайди:</b> кожен слайд з нового абзацу, між слайдами <b>порожній рядок</b>. "
       "Перший рядок кожного слайда стане <b>заголовком</b>, решта текстом.\n\n"
       "<i>Перший слайд обкладинка, останній заклик. Слайдів до 10.</i>\n\n"
       "Фото агент поставить сам, через один: ваше фото, естетика, знову ваше. Під кожним слайдом можна змінити фото, "
       "виправити чи дописати текст, додати новий слайд або прибрати зайвий ❤")
WORK = "🎨 Малюю слайди, хвилинку…"
OWN = "📷 Надішліть фото для слайда {n} (як фото, не файлом)."


def is_admin(uid):
    return uid in C.ADMIN_IDS


def font(path, size, wght=None):
    f = ImageFont.truetype(os.path.join(HERE, "fonts", path), int(size))
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def pool(kind):
    files = sorted(glob.glob(os.path.join(HERE, "images", "kar", kind, "*.jpg")))
    if kind == "me":
        files += sorted(glob.glob(os.path.join(DATA, "me", "*.jpg")))
    return files


def cover_crop(im, w, h, fy=0.25):
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * s + .5)), max(h, int(im.height * s + .5))), Image.LANCZOS)
    x = (im.width - w) // 2
    y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def wrap(d, text, f, width):
    out = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        for w in words:
            t = (line + " " + w).strip()
            if d.textlength(t, font=f) <= width or not line:
                line = t
            else:
                out.append(line)
                line = w
        out.append(line)
    return out


def fit_block(d, head, body, width, height, hmax=66, bmax=44, color=WH, accent=P, x=0, y=0, draw=True):
    """Заголовок + текст у коробку width×height: шрифт зменшується, поки не влізе. Повертає висоту."""
    hs, bs = hmax, bmax
    while True:
        fh, fb = font("montserrat.ttf", hs, 800), font("montserrat.ttf", bs, 500)
        hl = wrap(d, head, fh, width) if head else []
        paras = [p for p in body.split("\n") if p.strip()]
        bl = [wrap(d, p, fb, width) for p in paras]
        tot = len(hl) * hs * 1.12 + (30 if hl and bl else 0) + sum(len(b) * bs * 1.42 + bs * .55 for b in bl)
        if tot <= height or bs <= 26:
            break
        hs, bs = hs * .94, bs * .94
    if draw:
        yy = y
        for ln in hl:
            d.text((x, yy), ln, font=fh, fill=color)
            yy += hs * 1.12
        if hl and bl:
            d.rectangle([x, yy + 8, x + 90, yy + 14], fill=accent)
            yy += 30
        for b in bl:
            for ln in b:
                d.text((x, yy), ln, font=fb, fill=color)
                yy += bs * 1.42
            yy += bs * .55
    return tot


def grad(im, top, bottom, color=G, a0=0, a1=235):
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for yy in range(top, bottom):
        a = int(a0 + (a1 - a0) * (yy - top) / max(1, bottom - top))
        d.line([(0, yy), (W, yy)], fill=color + (a,))
    im.alpha_composite(ov)


def page(d, n, total, color=WH):
    d.text((W - 60, 56), f"{n}/{total}", font=font("montserrat.ttf", 26, 700), fill=color, anchor="ra")


def pill(d, x, y, text, bg=P, fg=WH, size=26):
    f = font("montserrat.ttf", size, 800)
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([x, y, x + tw + 52, y + size + 30], (size + 30) // 2, fill=bg)
    d.text((x + 26, y + 14), text, font=f, fill=fg)


def s_cover(sl, ph, n, total):
    im = cover_crop(Image.open(ph), W, H, .15).convert("RGBA")
    grad(im, 560, H, a1=245)
    d = ImageDraw.Draw(im)
    pill(d, 60, 60, "Валентина Швець", bg=WH, fg=G2)
    fi = font("lora_i.ttf", 44)
    sub = wrap(d, sl["body"], fi, W - 120)[:4] if sl["body"] else []
    hgt = fit_block(d, sl["head"], "", W - 120, 420, hmax=78, draw=False)
    y = H - 110 - len(sub) * 58 - hgt
    fit_block(d, sl["head"], "", W - 120, 420, hmax=78, x=60, y=y)
    yy = y + hgt + 20
    for ln in sub:
        d.text((60, yy), ln, font=fi, fill=(255, 214, 228))
        yy += 58
    d.text((60, H - 70), "гортайте →", font=font("montserrat.ttf", 26, 700), fill=WH)
    return im


def s_aes(sl, ph, n, total):  # естетика: фон = те саме фото з блюром і затемненням, фото рівним прямокутником зверху
    src = Image.open(ph)
    im = cover_crop(src, W, H).filter(ImageFilter.GaussianBlur(28)).convert("RGBA")
    im.alpha_composite(Image.new("RGBA", (W, H), G + (175,)))
    d = ImageDraw.Draw(im)
    th = fit_block(d, sl["head"], sl["body"], W - 120, 640, hmax=64, bmax=52, draw=False)
    bh = int(max(470, min(820, H - 120 - 130 - th - 40)))  # 22.12: короткий текст = більше фото, без порожнечі
    box = cover_crop(src, W - 120, bh, .45)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([60, 130, W - 60, 130 + bh], 30, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
    mask = Image.new("L", box.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, box.width, box.height], 28, fill=255)
    im.paste(box, (60, 120), mask)
    d = ImageDraw.Draw(im)
    page(d, n, total)
    y = 120 + bh + 40
    fit_block(d, sl["head"], sl["body"], W - 120, H - y - 70, hmax=64, bmax=52, x=60, y=y)
    return im


def s_me(sl, ph, n, total, left=True):  # світлий слайд: її фото рівною рамкою збоку, текст з іншого боку
    im = Image.new("RGBA", (W, H), MINT + (255,))
    d = ImageDraw.Draw(im)
    for r, c in ((520, (253, 238, 243)), (300, WH)):
        d.ellipse([W - r - 40, H - r - 60, W + r - 40, H + r - 60], fill=c)
    pw, phh = 410, 780
    box = cover_crop(Image.open(ph), pw, phh, .12)
    px = 60 if not left else W - 60 - pw
    mask = Image.new("L", box.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw, phh], 30, fill=255)
    im.paste(box, (px, 300), mask)
    page(d, n, total, G2)
    tx = 60 if left else 60 + pw + 50
    tw = W - 120 - pw - 50
    hs = fit_block(d, sl["head"], "", W - 120, 230, hmax=62, color=G, draw=False)
    fit_block(d, sl["head"], "", W - 120, 230, hmax=62, color=G, x=60, y=max(110, 270 - hs))
    fit_block(d, "", sl["body"], tw, H - 300 - 110, bmax=60, color=(40, 74, 60), x=tx, y=300)
    d.text((60, H - 64), NAME, font=font("montserrat.ttf", 24, 600), fill=(90, 120, 108))
    return im


def s_last(sl, ph, n, total):  # останній: її фото на весь слайд з блюром і затемненням, текст поверх, біла плашка
    src = Image.open(ph)
    im = cover_crop(src, W, H, .15).filter(ImageFilter.GaussianBlur(14)).convert("RGBA")
    im.alpha_composite(Image.new("RGBA", (W, H), G + (170,)))
    d = ImageDraw.Draw(im)
    page(d, n, total)
    lines = [x for x in sl["body"].split("\n") if x.strip()]
    main = lines[-1] if len(lines) > 1 else ""
    rest = "\n".join(lines[:-1] if main else lines)
    f = font("montserrat.ttf", 50, 800)
    ml = wrap(d, main, f, W - 220)[:4] if main else []
    hh = len(ml) * 66 + 84 if ml else 0
    avail = H - 120 - 150 - hh - (50 if ml else 0)
    th = fit_block(d, sl["head"], rest, W - 120, avail, hmax=74, bmax=56, draw=False)
    y = 120 + max(0, (avail - th) // 2)
    fit_block(d, sl["head"], rest, W - 120, avail, hmax=74, bmax=56, x=60, y=y)
    if ml:
        y0 = int(y + th + 50)
        d.rounded_rectangle([60, y0, W - 60, y0 + hh], 30, fill=WH)
        d.rectangle([60, y0 + 30, 72, y0 + hh - 30], fill=P)
        yy = y0 + 42
        for ln in ml:
            d.text((110, yy), ln, font=f, fill=G)
            yy += 66
    d.text((60, H - 80), NAME, font=font("montserrat.ttf", 26, 700), fill=WH)
    return im


def kind_of(i, total):
    if i == 0:
        return "cover"
    if i == total - 1 and total > 2:
        return "last"
    return "aes" if i % 2 == 1 else "me"


def render(st, i):
    sl = st["slides"][i]
    total = len(st["slides"])
    k = kind_of(i, total)
    own = st.get("own", {}).get(str(i))
    if own and os.path.exists(own):
        ph = own
    else:
        pl = pool("aes" if k == "aes" else "me")
        ph = pl[(st["ph"][i]) % len(pl)]
    if k == "cover":
        im = s_cover(sl, ph, i + 1, total)
    elif k == "aes":
        im = s_aes(sl, ph, i + 1, total)
    elif k == "last":
        im = s_last(sl, ph, i + 1, total)
    else:
        im = s_me(sl, ph, i + 1, total, left=(i // 2) % 2 == 0)
    out = os.path.join(DATA, st["sid"], f"{i + 1}.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.convert("RGB").save(out, quality=92)
    return out


EMO = re.compile("[\u2600-\u27BF\uFE0F\U0001F000-\U0001FAFF]")


def split(text):
    text = EMO.sub("", text.replace("\r", "")).strip()
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
    if len(blocks) == 1:
        lines = [x.strip() for x in text.split("\n") if x.strip()]
        if len(lines) >= 3:
            blocks = lines
    while len(blocks) > MAXS:  # забагато: зливаємо найкоротші сусідні
        j = min(range(len(blocks) - 1), key=lambda k: len(blocks[k]) + len(blocks[k + 1]))
        blocks[j:j + 2] = [blocks[j] + "\n" + blocks[j + 1]]
    out = []
    for b in blocks:
        ls = [x.strip() for x in b.split("\n") if x.strip()]
        head, body = ls[0], "\n".join(ls[1:])
        if not body and len(head) > 90:  # один довгий абзац: без заголовка
            head, body = "", head
        out.append({"head": head, "body": body})
    return out


def st_get(sid):
    v = db.flag_get(f"vk:{sid}")
    return json.loads(v) if v else None


def st_put(st):
    db.flag_set(f"vk:{st['sid']}", json.dumps(st, ensure_ascii=False))


def kb_slide(sid, i):
    """22.12 (Тетяна «мусить бути редактор»): під кожним слайдом фото, текст, новий слайд, прибрати."""
    return M([[B("🔄 Інше фото", callback_data=f"vk:ph:{sid}:{i}"), B("📷 Своє фото", callback_data=f"vk:own:{sid}:{i}")],
              [B("✏️ Змінити текст", callback_data=f"vk:set:{sid}:{i}"), B("➕ Дописати текст", callback_data=f"vk:add:{sid}:{i}")],
              [B("➕ Новий слайд після", callback_data=f"vk:new1:{sid}:{i}"), B("🗑 Прибрати слайд", callback_data=f"vk:del:{sid}:{i}")]])


def slide_text(sl):
    return (sl["head"] + ("\n" + sl["body"] if sl["body"] else "")).strip()


def parse_slide(text):
    ls = [x.strip() for x in EMO.sub("", text.replace("\r", "")).split("\n") if x.strip()]
    if not ls:
        return None
    head, body = ls[0], "\n".join(ls[1:])
    if not body and len(head) > 90:
        head, body = "", head
    return {"head": head, "body": body}


def _shift(st, i, delta):
    """Після вставки (delta=1, після i) чи видалення (delta=-1, слайд i) зсуваємо свої фото."""
    own = {}
    for k, v in st.get("own", {}).items():
        k = int(k)
        if delta < 0 and k == i:
            continue
        if delta > 0 and k > i:
            k += 1
        if delta < 0 and k > i:
            k -= 1
        own[str(k)] = v
    st["own"] = own


async def resend(bot, chat, st, note):
    """Після нового чи прибраного слайда нумерація змінюється: надсилаємо всю карусель заново."""
    st["msg"] = {}
    for i in range(len(st["slides"])):
        p = render(st, i)
        with open(p, "rb") as fh:
            m = await bot.send_photo(chat, fh, caption=f"Слайд {i + 1} з {len(st['slides'])}", reply_markup=kb_slide(st["sid"], i),
                                     read_timeout=120, write_timeout=120)
        st["msg"][str(i)] = m.message_id
    st_put(st)
    await bot.send_message(chat, note, parse_mode=ParseMode.HTML, reply_markup=kb_end(st["sid"]))


def kb_end(sid):
    return M([[B("✅ Усі слайди альбомом", callback_data=f"vk:all:{sid}")],
              [B("📦 Файлами, без стиснення", callback_data=f"vk:files:{sid}")],
              [B("📝 Нова карусель", callback_data="vk:new")]])


async def make(bot, chat, text):
    slides = split(text)
    if not slides:
        await bot.send_message(chat, "Текст порожній. Надішліть текст каруселі одним повідомленням ❤")
        return
    sid = secrets.token_hex(4)
    me_n, aes_n = len(pool("me")), len(pool("aes"))
    s0 = int(db.flag_get("vk_seq") or 0)
    db.flag_set("vk_seq", str(s0 + 1))
    ph = [(s0 * 3 + i) % max(1, me_n) if kind_of(i, len(slides)) != "aes" else (s0 * 5 + i) % max(1, aes_n)
          for i in range(len(slides))]
    st = {"sid": sid, "slides": slides, "ph": ph, "own": {}, "msg": {}}
    wm = await bot.send_message(chat, WORK)
    for i in range(len(slides)):
        p = render(st, i)
        with open(p, "rb") as fh:
            m = await bot.send_photo(chat, fh, caption=f"Слайд {i + 1} з {len(slides)}", reply_markup=kb_slide(sid, i),
                                     read_timeout=120, write_timeout=120)
        st["msg"][str(i)] = m.message_id
    st_put(st)
    try:
        await wm.delete()
    except Exception:
        pass
    await bot.send_message(chat, "✨ <b>Карусель готова!</b>\n\nПід кожним слайдом можна змінити фото, виправити чи дописати текст, додати слайд або прибрати. "
                           "Коли все подобається, заберіть слайди альбомом або файлами ❤", parse_mode=ParseMode.HTML,
                           reply_markup=kb_end(sid))


async def redraw(bot, chat, st, i):
    p = render(st, i)
    mid = st["msg"].get(str(i))
    with open(p, "rb") as fh:
        try:
            await bot.edit_message_media(chat_id=chat, message_id=mid,
                                         media=InputMediaPhoto(fh, caption=f"Слайд {i + 1} з {len(st['slides'])}"),
                                         reply_markup=kb_slide(st["sid"], i))
            return
        except Exception as e:
            log.warning("vkar edit: %s", e)
    with open(p, "rb") as fh:
        m = await bot.send_photo(chat, fh, caption=f"Слайд {i + 1} з {len(st['slides'])}", reply_markup=kb_slide(st["sid"], i))
    st["msg"][str(i)] = m.message_id
    st_put(st)


def kb_row():
    return [KeyboardButton(BTN)]


async def on_msg(update, ctx):
    """group -7 (раніше за vcontent): кнопка меню, текст каруселі, своє фото для слайда."""
    u, m = update.effective_user, update.effective_message
    if not u or not m or not is_admin(u.id):
        return
    t = (m.text or "").strip()
    if t == BTN:
        ctx.user_data["vk_wait"] = True
        ctx.user_data.pop("vk_own", None)
        ctx.user_data.pop("vk_edit", None)
        await m.reply_text(ASK, parse_mode=ParseMode.HTML)
        raise ApplicationHandlerStop
    own = ctx.user_data.get("vk_own")
    if own and m.photo:
        sid, i = own
        st = st_get(sid)
        if st:
            f = await ctx.bot.get_file(m.photo[-1].file_id)
            os.makedirs(os.path.join(DATA, "me"), exist_ok=True)
            p = os.path.join(DATA, "me", f"{sid}_{i}_{secrets.token_hex(2)}.jpg")
            Image.open(io.BytesIO(bytes(await f.download_as_bytearray()))).convert("RGB").save(p, quality=92)
            st["own"][str(i)] = p
            st_put(st)
            ctx.user_data.pop("vk_own", None)
            await redraw(ctx.bot, m.chat_id, st, i)
            await m.reply_text(f"Готово, слайд {i + 1} з вашим фото ✅ Фото збережено, агент ставитиме його і в наступні каруселі ❤")
        raise ApplicationHandlerStop
    ed = ctx.user_data.get("vk_edit")
    if ed and t and not t.startswith("/"):
        sid, i, mode = ed
        st = st_get(sid)
        ctx.user_data.pop("vk_edit", None)
        if st:
            new = parse_slide(m.text)
            if not new:
                await m.reply_text("Текст порожній, нічого не змінила ❤")
                raise ApplicationHandlerStop
            if mode == "set":
                st["slides"][i] = new
                st_put(st)
                await redraw(ctx.bot, m.chat_id, st, i)
                await m.reply_text(f"✅ Текст слайда {i + 1} змінено, слайд вище оновлено")
            elif mode == "add":
                sl = st["slides"][i]
                sl["body"] = (sl["body"] + "\n" + EMO.sub("", m.text).strip()).strip()
                st_put(st)
                await redraw(ctx.bot, m.chat_id, st, i)
                await m.reply_text(f"✅ Дописала текст на слайд {i + 1}, слайд вище оновлено")
            elif mode == "new":
                if len(st["slides"]) >= MAXS:
                    await m.reply_text("У каруселі вже 10 слайдів, більше Instagram не дає ❤")
                    raise ApplicationHandlerStop
                st["slides"].insert(i + 1, new)
                st["ph"].insert(i + 1, st["ph"][i] + 2)
                _shift(st, i, 1)
                await resend(ctx.bot, m.chat_id, st, f"✅ Додала новий слайд {i + 2}. Ось уся карусель заново 👆")
        raise ApplicationHandlerStop
    if ctx.user_data.get("vk_wait") and t and not t.startswith("/"):
        ctx.user_data.pop("vk_wait", None)
        try:
            await make(ctx.bot, m.chat_id, m.text)
        except Exception as e:
            log.exception("vkar make")
            await m.reply_text(f"Не вдалось намалювати: {html.escape(str(e)[:200])}")
        raise ApplicationHandlerStop


async def on_cb(update, ctx):
    q = update.callback_query
    if not q or not is_admin(q.from_user.id):
        return
    d = q.data.split(":")
    chat = q.message.chat_id
    if d[1] == "new":
        await q.answer()
        ctx.user_data["vk_wait"] = True
        await ctx.bot.send_message(chat, ASK, parse_mode=ParseMode.HTML)
        raise ApplicationHandlerStop
    st = st_get(d[2])
    if not st:
        await q.answer("Ця карусель уже недоступна, зробіть нову ❤", show_alert=True)
        raise ApplicationHandlerStop
    if d[1] == "ph":
        await q.answer("Ставлю інше фото…")
        i = int(d[3])
        st["own"].pop(str(i), None)
        st["ph"][i] += 1
        st_put(st)
        await redraw(ctx.bot, chat, st, i)
    elif d[1] in ("set", "add", "new1"):
        await q.answer()
        i = int(d[3])
        mode = {"set": "set", "add": "add", "new1": "new"}[d[1]]
        ctx.user_data["vk_edit"] = (st["sid"], i, mode)
        ctx.user_data.pop("vk_own", None)
        if mode == "set":
            await ctx.bot.send_message(chat, f"✏️ <b>Текст слайда {i + 1}</b>\n\nНатисніть на текст нижче, він скопіюється. "
                                       "Виправте, як хочете, і надішліть мені. <i>Перший рядок буде заголовком.</i>\n\n"
                                       f"<code>{html.escape(slide_text(st['slides'][i]))}</code>", parse_mode=ParseMode.HTML)
        elif mode == "add":
            await ctx.bot.send_message(chat, f"➕ Напишіть, що дописати на слайд {i + 1}. Текст стане внизу, після того, що вже є.")
        else:
            await ctx.bot.send_message(chat, f"➕ Напишіть текст нового слайда, він стане після слайда {i + 1}. "
                                       "Перший рядок буде заголовком.")
    elif d[1] == "del":
        i = int(d[3])
        if len(st["slides"]) <= 2:
            await q.answer("Менше двох слайдів не можна ❤", show_alert=True)
            raise ApplicationHandlerStop
        await q.answer("Прибираю…")
        st["slides"].pop(i)
        st["ph"].pop(i)
        _shift(st, i, -1)
        await resend(ctx.bot, chat, st, f"🗑 Слайд {i + 1} прибрала. Ось уся карусель заново 👆")
    elif d[1] == "own":
        await q.answer()
        ctx.user_data["vk_own"] = (st["sid"], int(d[3]))
        ctx.user_data.pop("vk_edit", None)
        await ctx.bot.send_message(chat, OWN.format(n=int(d[3]) + 1))
    elif d[1] in ("all", "files"):
        await q.answer()
        files = [os.path.join(DATA, st["sid"], f"{i + 1}.jpg") for i in range(len(st["slides"]))]
        files = [render(st, i) if not os.path.exists(f) else f for i, f in enumerate(files)]
        if d[1] == "all":
            hs = [open(f, "rb") for f in files]
            try:
                await ctx.bot.send_media_group(chat, [InputMediaPhoto(h) for h in hs], read_timeout=180, write_timeout=180)
            finally:
                for h in hs:
                    h.close()
        else:
            for i, f in enumerate(files, 1):
                with open(f, "rb") as fh:
                    await ctx.bot.send_document(chat, fh, filename=f"slide_{i}.jpg", read_timeout=120, write_timeout=120)
    raise ApplicationHandlerStop


async def ann_job(ctx):
    """Разово адмінам: що з'явилось + нове меню з кнопкою."""
    if db.flag_get("vkar_ann") == "1":
        return
    db.flag_set("vkar_ann", "1")
    import crm
    import texts as T
    import vcontent
    from telegram import ReplyKeyboardMarkup
    rows = [[KeyboardButton(t) for t, _ in row] for row in T.BTN_BOTTOM] + [[KeyboardButton(crm.BTN)]] + vcontent.kb_rows()
    kb = ReplyKeyboardMarkup(rows, resize_keyboard=True, is_persistent=False)
    for a in C.ADMIN_IDS:
        try:
            await ctx.bot.send_message(a, "📝 <b>Нове в агенті: каруселі з вашого тексту</b>\n\n"
                                       "Натисніть унизу <b>«📝 ЗРОБИТИ КАРУСЕЛЬ»</b> і надішліть свій текст. Кожен слайд з нового абзацу, "
                                       "між слайдами порожній рядок, перший рядок слайда = заголовок.\n\n"
                                       "Агент намалює слайди в дизайні Тетяни у ваших кольорах, фото через один: <i>ваше, естетика, знову ваше</i>. "
                                       "Під кожним слайдом можна <b>змінити фото</b> (інше або своє), <b>виправити чи дописати текст</b>, <b>додати новий слайд</b> або <b>прибрати</b> зайвий ❤",
                                       parse_mode=ParseMode.HTML, reply_markup=kb)
        except Exception as e:
            log.warning("vkar ann %s: %s", a, e)

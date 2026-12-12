"""12.12.2026 (Тетяна): сторінка «Мої каруселі» Валентини: усі каруселі з instaposts.POSTS (і заплановані), слайди, опис,
кнопки «Надіслати слайди в чат» (?start=sl_<key>) і «Хочу змінити» (?start=zm_<key>), обробляє vcontent.py.
python3 tools/gallery.py <agents_repo> → <agents_repo>/kyshkivnyk/posts/index.html + img/<key>_<i>.jpg.
Після зміни каруселей перезібрати і запушити agents."""
import json
import os
import re
import sys
import types

from PIL import Image

R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, R)
for m in ("telegram", "telegram.constants"):
    sys.modules.setdefault(m, types.ModuleType(m))
sys.modules["telegram"].InputMediaPhoto = object
import instaposts as I  # noqa: E402

BOT = "https://t.me/valentina_shvets_bot"


def main(agents):
    out = os.path.join(agents, "kyshkivnyk", "posts")
    os.makedirs(os.path.join(out, "img"), exist_ok=True)
    days = []
    for p in sorted((p for p in I.POSTS if p[1] and p[1] < "2099"), key=lambda p: p[1]):
        key, at, title, cap = p[0], p[1], p[2], p[3]
        sl = []
        for i in range(1, 11):
            src = os.path.join(R, "images", "posts", f"{key}_{i}.jpg")
            if not os.path.exists(src):
                continue
            name = f"img/{key}_{i}.jpg"
            dst = os.path.join(out, name)
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
                im = Image.open(src).convert("RGB")
                w = 520 if i == 1 else 460
                im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
                im.save(dst, quality=68)
            sl.append(name)
        if not sl:
            continue
        t = re.sub(r"\s*\((?:слово|без)[^)]*\)\s*$", "", title).strip(" «»")
        t = re.sub(r"^[^\wА-Яа-яІіЇїЄєҐґ«]+", "", t).strip(" «»")
        days.append({"n": len(days) + 1, "k": key, "at": at.replace(" ", "T"), "t": t, "sl": sl, "cap": cap})
    ban = []
    for i, f in enumerate(["cons_valentyna.jpg", "start.jpg", "advent/xmas_cons.jpg", "suprovid.jpg"]):
        src = os.path.join(R, "images", f)
        if os.path.exists(src):
            im = Image.open(src).convert("RGB")
            im.thumbnail((560, 560))
            im.save(os.path.join(out, "img", f"b{i}.jpg"), quality=72)
            ban.append(f"img/b{i}.jpg")
    data = {"label": "Валентина Швець · нутриціолог", "acc": "#1F8A5B", "ban": ban, "days": days, "bot": BOT}
    tpl = open(os.path.join(os.path.dirname(__file__), "gallery.html"), encoding="utf-8").read()
    page = (tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__ACC__", data["acc"]).replace("__TITLE__", "Мої каруселі · Валентина"))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)
    keep = {s for d in days for s in d["sl"]} | set(ban)
    for f in os.listdir(os.path.join(out, "img")):
        if f"img/{f}" not in keep:
            os.remove(os.path.join(out, "img", f))
    print(len(days), "каруселей")


if __name__ == "__main__":
    main(sys.argv[1])

"""Каруселі Валентини 7-16.01.2027 (Тетяна 1.01 «Збирати»): python3 tools/posts2/sich_build.py [m1 ...] → images/posts/m<N>_<i>.jpg
Тексти sich_texts.py, фото: kar/me, vstock (S1 = тека з гілки kadvent vstock/s1). Дизайн 23.12: м'ятне тло, зелений, Lora курсив."""
import html
import os
import re
import sys
import tempfile

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(HERE, "../.."))
sys.path.insert(0, HERE)
from sich_texts import P  # noqa: E402

S1 = os.environ.get("S1", HERE + "/stock/s1")
F = R + "/fonts"
G, GD, M, INK, PK = "#1F8A5B", "#0F4A30", "#E8F4EE", "#15211B", "#D6338A"
NICK = "@health_shvets"


def pic(n):
    for d in (S1, HERE + "/stock", R + "/images/kar/me", R + "/images"):
        for x in (n, n + ".jpg"):
            if os.path.exists(f"{d}/{x}"):
                return f"file://{d}/{x}"
    raise SystemExit("немає фото " + n)


CSS = f"""@font-face{{font-family:MS;src:url(file://{F}/montserrat.ttf);font-weight:100 900}}@font-face{{font-family:LI;src:url(file://{F}/lora_i.ttf);font-weight:400 700}}
*{{margin:0;padding:0;box-sizing:border-box}}body{{width:1080px;height:1350px;overflow:hidden;position:relative;background:{M};font-family:MS;color:{INK}}}
.im{{position:absolute;background-size:cover;background-position:center}}
h1{{font:800 86px/1.12 MS;letter-spacing:-1px}}h2{{font:800 62px/1.14 MS;letter-spacing:-.5px}}h1 i,h2 i{{font-family:LI;font-weight:600;color:{G};letter-spacing:0}}
.p{{font:500 42px/1.46 MS;color:#2b3a33}}.p b{{font-weight:700;color:{INK}}}.tag{{display:inline-block;background:{G};color:#fff;font:700 28px MS;padding:12px 26px;border-radius:40px}}
.ft{{position:absolute;left:64px;right:64px;bottom:34px;display:flex;justify-content:space-between;font:500 24px MS;color:#5d6d65}}
.card{{background:#fff;border-radius:30px;padding:26px 34px;display:flex;align-items:center;gap:28px;font:500 39px/1.34 MS}}
.n{{flex:none;width:76px;height:76px;border-radius:50%;background:{G};color:#fff;font:700 36px/76px MS;text-align:center}}
.w{{display:inline-block;background:#fff;color:{PK};font:900 64px MS;padding:12px 38px;border-radius:22px;margin:18px 0}}"""


def acc(h, k=2):
    """Останні слова курсивом Lora."""
    w = h.split(" ")
    k = min(k, max(1, len(w) - 1))
    return " ".join(w[:-k]) + " <i>" + " ".join(w[-k:]) + "</i>" if len(w) > 1 else h


def ft(i, n, c=""):
    return f'<div class=ft style="{c}"><span>{NICK}</span><span>{i}/{n}</span></div>'


def paras(t):
    return "<br>".join(html.escape(x, False) for x in t.split("\n"))


def bold(t):
    """Перше речення жирним, далі звичайний текст."""
    m = re.match(r"(.+?[.!?])\s+(.*)", t, re.S)
    return f"<b>{html.escape(m[1], False)}</b> {paras(m[2])}" if m and len(m[1]) < 95 else paras(t)


# ---------- обкладинки ----------
def cov_bottom(tag, a, b, ph, pos="center", size=86, c=""):
    """Фото на весь слайд, затемнення знизу."""
    return f"""<div class=im style="inset:0;background-image:url({pic(ph)});background-position:{pos}"></div>
{"<div style='position:absolute;inset:0;background:rgba(8,22,48,.62)'></div>" if c == "night" else ""}<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,40,26,0) 38%,rgba(8,40,26,.72) 62%,rgba(6,34,22,.96))"></div>
<div style="position:absolute;left:64px;right:64px;bottom:110px;color:#fff"><span class=tag style="background:#fff;color:{G}">{tag}</span>
<h1 style="margin-top:28px;font-size:{size}px">{a} <i style="color:#A8EBC8">{b}</i></h1></div>{f'<div class=ft style="color:#fff;justify-content:flex-end"><span>{NICK}</span></div>'}"""


def cov_top(tag, a, b, ph, pos="center", size=92, h=800):
    """Текст зверху на білому, фото знизу."""
    return f"""<div style="position:absolute;inset:0;background:#fff"></div><div class=im style="left:0;right:0;bottom:0;height:{h}px;background-image:url({pic(ph)});background-position:{pos};border-radius:60px 60px 0 0"></div>
<div style="position:absolute;left:64px;right:64px;top:64px"><span class=tag>{tag}</span><h1 style="margin-top:28px;font-size:{size}px">{a} <i>{b}</i></h1></div>
<div class=ft style="color:#fff;justify-content:flex-end;text-shadow:0 1px 8px #000"><span>{NICK}</span></div>"""


def cov_side(tag, a, b, ph, pos="center", size=74):
    return f"""<div style="position:absolute;inset:0;background:{GD}"></div><div class=im style="right:0;top:0;bottom:0;width:470px;background-image:url({pic(ph)});background-position:{pos}"></div>
<div style="position:absolute;left:64px;width:520px;top:50%;transform:translateY(-50%);color:#fff"><span class=tag>{tag}</span><h1 style="margin-top:30px;font-size:{size}px">{a} <i style="color:#A8EBC8">{b}</i></h1></div>
<div class=ft style="color:#cfe6da"><span>{NICK}</span></div>"""


# ---------- внутрішні слайди ----------
def txt(i, n, h, t, ph=None, pos="center", dark=False, side=False, k=2, hh=590):
    if "\n" in t:
        return lst(i, n, h, t, k=k)
    sz = 46 if len(t) < 190 else 42
    if side:
        return f"""<div class=im style="right:0;top:0;bottom:0;width:400px;background-image:url({pic(ph)});background-position:{pos}"></div>
<div style="position:absolute;left:64px;width:570px;top:50%;transform:translateY(-52%)"><h2 style="font-size:56px">{acc(h, k)}</h2><div class=p style="margin-top:30px;font-size:39px">{bold(t)}</div></div><div class=ft><span>{NICK}</span></div>"""
    if ph:
        return f"""<div class=im style="left:0;right:0;top:0;height:{hh}px;background-image:url({pic(ph)});background-position:{pos}"></div>
<div style="position:absolute;left:0;right:0;top:{hh}px;bottom:90px;padding:0 64px;display:flex;flex-direction:column;justify-content:center"><h2>{acc(h, k)}</h2><div class=p style="margin-top:26px">{bold(t)}</div></div>{ft(i, n)}"""
    bg, c, hc = (GD, "#e9f6ef", "#fff") if dark else (M, "#2b3a33", INK)
    return f"""<div style="position:absolute;inset:0;background:{bg}"></div><div style="position:absolute;left:64px;right:64px;top:0;bottom:90px;display:flex;flex-direction:column;justify-content:center">
<h2 style="font-size:72px;color:{hc}">{acc(h, k).replace('<i>', f'<i style="color:{"#A8EBC8" if dark else G}">')}</h2><div class=p style="margin-top:40px;font-size:{sz + 4}px;color:{c}">{bold(t).replace('<b>', f'<b style="color:{hc}">')}</div></div>{ft(i, n, "color:#cfe6da" if dark else "")}"""


def lst(i, n, h, t, head="", mark=None, k=2):
    it, _, tail = t.partition("\n\n")
    rows = [x for x in it.split("\n") if x]
    fs = 41 if len(rows) < 5 else 37
    li = "".join(f'<div class=card style="flex:1;font-size:{fs}px"><div class=n>{mark or j}</div><div>{html.escape(x, False)}</div></div>' for j, x in enumerate(rows, 1))
    tl = f'<div class=p style="font-size:36px;padding:6px 8px 0">{html.escape(tail, False)}</div>' if tail else ""
    return f"""<div style="position:absolute;left:64px;right:64px;top:64px;bottom:96px;display:flex;flex-direction:column;gap:18px"><h2 style="margin-bottom:14px">{acc(h, k)}</h2>{li}{tl}</div>{ft(i, n)}"""


def cta(i, n, h, t, word, ph, pos="center 12%"):
    """Темно-зелений фінал: фото зверху, слово рожевим."""
    hh, fs = (520, 36) if len(t) > 210 else (600, 39)
    if word:
        a, _, b = t.partition("Напишіть у коментарях")
        rest = re.sub(rf"^\s*{word}[,.]?\s*", "", b).strip()
        body = f"""{html.escape(a.strip(), False)}</div><div style="font:700 36px MS;color:#fff;margin-top:22px">Напишіть у коментарях слово</div>
<div class=w>{word}</div><div style="font:700 36px MS;color:#fff">{html.escape(rest, False).replace('❤', f'<span style="color:#FF7DBB">❤</span>')}"""
    else:
        body = html.escape(t, False)
    return f"""<div style="position:absolute;inset:0;background:{GD}"></div><div class=im style="left:0;right:0;top:0;height:{hh}px;background-image:url({pic(ph)});background-position:{pos}"></div>
<div style="position:absolute;left:64px;right:64px;top:{hh}px;bottom:80px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start"><h2 style="color:#fff">{acc(h).replace('<i>', '<i style="color:#A8EBC8">')}</h2>
<div class=p style="color:#e3f2ea;margin-top:22px;font-size:{fs}px">{body}</div></div>{ft(i, n, "color:#bcd8ca")}"""


# ---------- формати ----------
def chat(i, n, h, t):
    """Переписка: ліворуч Шлунок, праворуч Ви."""
    b = ""
    for ln in t.split("\n"):
        who, _, m = ln.partition(": ")
        me = who == "Ви"
        st = f"background:{G};color:#fff;margin-left:auto;border-radius:34px 34px 8px 34px" if me else "background:#fff;border-radius:34px 34px 34px 8px"
        b += f'<div style="max-width:800px;width:fit-content;padding:24px 34px;font:500 41px/1.32 MS;{st}">{html.escape(m, False)}</div>'
    return f"""<div style="position:absolute;left:0;right:0;top:0;height:170px;background:#fff;display:flex;align-items:center;gap:26px;padding:0 50px;border-bottom:2px solid #d5e6dd">
<div style="font:600 54px MS;color:{G}">‹</div><div style="width:100px;height:100px;border-radius:50%;background:#FBD3E4;display:flex;align-items:center;justify-content:center">{STOM}</div>
<div><div style="font:800 42px MS">Шлунок</div><div style="font:500 28px MS;color:{G}">у мережі, на жаль</div></div></div>
<div style="position:absolute;left:0;right:0;top:200px;text-align:center;font:600 30px MS;color:#5d6d65">{h}</div>
<div style="position:absolute;left:50px;right:50px;top:262px;bottom:110px;display:flex;flex-direction:column;justify-content:space-evenly">{b}</div>{ft(i, n)}"""


STOM = """<svg width="74" height="74" viewBox="0 0 100 100"><path d="M38 8v20c0 10-16 14-20 32-4 20 14 34 36 30 24-4 34-24 30-42-3-15-16-20-26-14-5 3-8 0-8-6V8z" fill="#E4608F" stroke="#B93A6B" stroke-width="3"/>
<circle cx="46" cy="56" r="5" fill="#fff"/><circle cx="64" cy="54" r="5" fill="#fff"/><circle cx="47" cy="57" r="2.4"/><circle cx="65" cy="55" r="2.4"/><path d="M47 71q9-8 18-1" fill="none" stroke="#7a1f42" stroke-width="3.4" stroke-linecap="round"/></svg>"""


def hour(i, n, h, t, ph, pos="center"):
    """Хроніка: великий час."""
    tm, _, rest = h.partition(". ")
    return f"""<div class=im style="left:0;right:0;top:0;height:520px;background-image:url({pic(ph)});background-position:{pos}"></div>
<div style="position:absolute;left:64px;top:425px;background:{G};color:#fff;font:900 108px/1 MS;padding:30px 44px;border-radius:34px">{tm}</div>
<div style="position:absolute;left:64px;right:64px;top:630px;bottom:90px;display:flex;flex-direction:column;justify-content:center"><h2>{acc(rest)}</h2><div class=p style="margin-top:24px">{bold(t)}</div></div>{ft(i, n)}"""


def case(i, n, h, t, ph, pos="center", stamp="СПРАВА №1"):
    """Детектив: темна тека, фото-доказ, штамп."""
    a, d, b = h.partition(". ")
    return f"""<div style="position:absolute;inset:0;background:{GD}"></div>
<div class=im style="left:64px;right:64px;top:64px;height:470px;background-image:url({pic(ph)});background-position:{pos};border:16px solid #fff"></div>
<div style="position:absolute;right:90px;top:490px;background:{PK};color:#fff;font:800 32px MS;letter-spacing:3px;padding:16px 28px">{stamp}</div>
<div style="position:absolute;left:64px;right:64px;top:570px;bottom:90px;display:flex;flex-direction:column;justify-content:center">
<div style="font:600 46px LI;color:#A8EBC8">{a if d else ''}</div><h2 style="color:#fff;margin-top:6px">{b if d else a}</h2><div class=p style="color:#e3f2ea;margin-top:24px;font-size:41px">{bold(t).replace('<b>', '<b style="color:#fff">')}</div></div>{ft(i, n, "color:#bcd8ca")}"""


def plates(i, n, h, t, phs):
    rows = [x for x in t.partition("\n\n")[0].split("\n")]
    b = ""
    for j, (x, ph) in enumerate(zip(rows, phs), 1):
        b += f"""<div style="flex:1;background:#fff;border-radius:34px;display:flex;overflow:hidden;align-items:center"><div style="width:300px;height:100%;background:#CFEADC;display:flex;align-items:center;justify-content:center;font:150px NotoColorEmoji,Noto Color Emoji">{ph}</div>
<div style="flex:1;padding:0 34px"><div style="font:900 64px MS;color:{G}">{j}</div><div style="font:600 38px/1.3 MS;margin-top:6px">{html.escape(x.partition('. ')[2], False)}</div></div></div>"""
    return f"""<div style="position:absolute;left:64px;right:64px;top:64px;bottom:96px;display:flex;flex-direction:column;gap:20px"><h2>Яка з них <i>роздує живіт?</i></h2>{b}
<div class=p style="font-size:38px">{t.partition(chr(10) * 2)[2]}</div></div>{ft(i, n)}"""


def score(i, n, h, t, a, b):
    """Рахунок Бабуся : ми."""
    rest = h.partition(". ")[2]
    head = f"""<div style="display:flex;justify-content:center;align-items:center;gap:36px"><div style="text-align:center"><div style="font:600 42px LI;color:{G}">бабуся</div><div style="font:900 190px/1 MS;color:{PK if a >= b else INK}">{a}</div></div>
<div style="font:900 120px MS;color:#9db5a9;padding-top:40px">:</div><div style="text-align:center"><div style="font:600 42px LI;color:{G}">ми</div><div style="font:900 190px/1 MS;color:{PK if b >= a else INK}">{b}</div></div></div>"""
    if "\n" in t:
        li = "".join(f'<div class=card style="padding:20px 30px;font-size:36px;flex:1"><div class=n style="width:62px;height:62px;line-height:62px;font-size:30px">{j}</div><div>{x}</div></div>' for j, x in enumerate(t.split("\n"), 1))
        return f"""<div style="position:absolute;left:64px;right:64px;top:50px;bottom:96px;display:flex;flex-direction:column;gap:14px">{head}<h2 style="text-align:center;font-size:54px;margin-bottom:8px">{acc(rest)}</h2>{li}</div>{ft(i, n)}"""
    return f"""<div style="position:absolute;left:64px;right:64px;top:70px;bottom:96px;display:flex;flex-direction:column;justify-content:space-evenly">{head}
<div style="background:#fff;border-radius:40px;padding:50px 48px"><div class=p style="font-size:45px">{bold(t)}</div></div></div>{ft(i, n)}"""


def note(i, n, h, t, tm="3:14"):
    """Екран «Нотатки» (ніколи не перший слайд)."""
    if "\n" in t:
        b = "".join(f'<div style="display:flex;gap:22px;margin-top:28px;align-items:flex-start"><span style="flex:none;width:44px;height:44px;border:4px solid {G};border-radius:50%;margin-top:4px"></span><span>{html.escape(x, False)}</span></div>' for x in t.split("\n"))
    else:
        b = f'<div style="margin-top:34px">{html.escape(t, False)}</div>'
    return f"""<div style="position:absolute;inset:0;background:#fff"></div><div style="position:absolute;left:70px;right:70px;top:44px;display:flex;justify-content:space-between;font:700 34px MS">{tm}<span>🔋 9%</span></div>
<div style="position:absolute;left:60px;right:70px;top:140px;display:flex;justify-content:space-between;font:600 40px MS;color:{G}"><span>‹ Нотатки</span><span>•••</span></div>
<div style="position:absolute;left:70px;right:70px;top:230px;bottom:100px;display:flex;flex-direction:column;justify-content:center"><div style="font:800 64px/1.15 MS">{h}</div><div style="font:500 47px/1.48 MS;color:#26332d">{b}</div></div>{ft(i, n)}"""


def deck(k, n, s, x):
    """Слайди каруселі k. s = [(заголовок, текст)]."""
    A = lambda j: (j + 1, n, s[j][0], s[j][1])  # noqa: E731
    w = x["word"]
    if k == "m1":
        return [cov_top("ТЕСТ ЗА 10 СЕКУНД", "Джинси після свят не сходяться.", "Це жир чи вода?", "p01_1", "center 92%"), txt(*A(1), ph="p02_2", pos="center 90%"), txt(*A(2), ph="px-30057240"),
                txt(*A(3), dark=True), lst(*A(4)), txt(*A(5), side=True, ph="p28_1"), cta(*A(6), w, "start")]
    if k == "m2":
        return [cov_bottom("ПЕРЕПИСКА О 7:12", "«Ти знову мене кавою", "розбудила?»", "p05_3", size=92), chat(*A(1)), chat(*A(2)), txt(*A(3), ph="p05_2"), lst(*A(4)),
                chat(*A(5)), cta(*A(6), w, "suprovid", "center 8%")]
    if k == "m3":
        return [cov_side("16:07", "Рука вже в шухляді з цукерками.", "Хто її туди поклав?", "g-088", "60% center"), hour(*A(1), "p06_3"), hour(*A(2), "h_p10_2"), hour(*A(3), "p08_3"), hour(*A(4), "p03_1"),
                lst(*A(5), k=3), cta(*A(6), w, "guide_solodke", "center 22%")]
    if k == "m4":
        return [cov_bottom("РОЗСЛІДУВАННЯ", "Вітаміни п'єте місяцями, а сил немає.", "Хто їх краде?", "p12_1", "center 100%", size=80), case(*A(1), "p10_1"), case(*A(2), "h_p02_1", stamp="ДОКАЗ 1"),
                case(*A(3), "px-12311256", stamp="ДОКАЗ 2"), case(*A(4), "g-029", stamp="ДОКАЗ 3"), txt(*A(5), dark=True), cta(*A(6), w, "vitaminy", "center 14%")]
    if k == "m5":
        return [cov_top("ГРА", "Після якої з цих трьох вечер", "здує найбільше?", "p14_1"), plates(*A(1), "🥟🥗🍗"), txt(*A(2), ph="p14_3"), txt(*A(3), dark=True, k=3),
                lst(*A(4)), txt(*A(5), side=True, ph="h_p03_3"), cta(*A(6), w, "intensive", "center 10%")]
    if k == "m6":
        return [cov_bottom("ІСТОРІЯ ОДНІЄЇ ДІЄТИ", "Бейонсе схудла на 9 кг за два тижні.", "А потім приїхав тортик", "p17_3", size=80), txt(*A(1), ph="h_p06_2", k=3), txt(*A(2), dark=True), txt(*A(3), ph="p13_2", k=2),
                txt(*A(4), side=True, ph="p16_1"), lst(*A(5), k=3), cta(*A(6), "", "xmas", "center 10%")]
    if k == "m7":
        return [cov_bottom("МАМАМ", "Ваша дитина теж дивиться один мультик", "сорок разів?", "p18_1", size=82),
                lst4(*A(1)), txt(*A(2), ph="p19_2", hh=440), cta(*A(3), w, "g-035", "center 12%")]
    if k == "m8":
        return [cov_bottom("3:14", "Я знову", "не сплю", "p21_1", "center 20%", size=130, c="night"), note(*A(1)), note(*A(2), tm="3:31"), txt(*A(3), ph="p22_2"), note(*A(4), tm="18:20"), note(*A(5), tm="18:40"), cta(*A(6), w, "cons_valentyna", "center 20%")]
    if k == "m9":
        return [cov_top("СУПЕРЕЧКА", "«Без супу шлунок зіпсуєш».", "Бабуся мала рацію?", "p25_3"), score(*A(1), 1, 0), score(*A(2), 1, 1), score(*A(3), 1, 2), score(*A(4), 2, 2), txt(*A(5), ph="p25_1", k=2), cta(*A(6), "", "g-049", "center 15%")]
    if k == "m10":
        return [cov_side("ЗБЕРЕЖІТЬ", "Не здавайте «все на світі».", "Що болить і що перевірити", "p26_1", size=66), txt(*A(1), ph="px-6285380"), lst(*A(2)), lst(*A(3), k=3), lst(*A(4)), lst(*A(5)), cta(*A(6), w, "start")]


def lst4(i, n, h, t):
    a, _, b = t.partition("\n\n")
    rows = b.split("\n")
    li = "".join(f'<div class=card style="flex:1;font-size:37px"><div class=n>{j}</div><div>{html.escape(x, False)}</div></div>' for j, x in enumerate(rows, 1))
    return f"""<div style="position:absolute;left:64px;right:64px;top:60px;bottom:96px;display:flex;flex-direction:column;gap:18px"><h2 style="font-size:58px">{acc(h)}</h2><div class=p style="font-size:38px">{html.escape(a, False)}</div>{li}</div>{ft(i, n)}"""


def main(keys):
    out = R + "/images/posts"
    with sync_playwright() as p:
        b = p.chromium.launch()
        g = b.new_page(viewport={"width": 1080, "height": 1350})
        for x in P:
            if keys and x["key"] not in keys:
                continue
            k, s = x["key"], x["s"]
            for i, body in enumerate(deck(k, len(s), s, x), 1):
                with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, dir="/tmp") as f:
                    f.write(f"<meta charset=utf-8><style>{CSS}</style>{body}")
                g.goto("file://" + f.name)
                g.wait_for_timeout(200)
                o = g.evaluate("""()=>{let r=[];document.querySelectorAll('h1,h2,.p,.card,.w').forEach(e=>{const b=e.getBoundingClientRect();
                    if(b.bottom>1290||b.top<20||b.right>1075||e.scrollWidth>e.clientWidth+4)r.push(e.className+':'+Math.round(b.top)+'-'+Math.round(b.bottom))});return r}""")
                if o:
                    print("!", k, i, o[:3])
                g.screenshot(path=f"{out}/{k}_{i}.jpg", type="jpeg", quality=90)
                os.unlink(f.name)
            print("ok", k, len(s))
        b.close()


if __name__ == "__main__":
    main(sys.argv[1:])

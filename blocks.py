"""Bouwblokken voor het beheerscherm.

- Bestaande secties (uit het ontwerp) kunnen per pagina worden verplaatst en verborgen.
- Nieuwe secties kunnen worden toegevoegd uit een vaste set bloktypes in de huisstijl.
- Extra pagina's kunnen worden aangemaakt, in menu/footer gezet en gearchiveerd.

Alles staat in content/:
  content/secties/<pagina>.yml        volgorde + nieuwe blokken per bestaande pagina
  content/extra-paginas/<slug>.yml    extra pagina's (een lijst blokken per pagina)
  content/.secties.json               welke vaste secties er per pagina zijn (door build.py bijgehouden)

Zonder wijzigingen is de gebouwde site byte voor byte gelijk aan het ontwerp.
"""
import html as _html
import json
import os
import re

import yaml
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
SEC_DIR = os.path.join(CONTENT, "secties")
PAGE_DIR = os.path.join(CONTENT, "extra-paginas")
SEC_INDEX = os.path.join(CONTENT, ".secties.json")

# bestaande pagina's waarvan de secties te verplaatsen zijn (kennismaking = formulier, blijft vast)
SECTION_PAGES = {"index.html": "home", "diensten.html": "diensten", "werkwijze.html": "werkwijze",
                 "over-ons.html": "over-ons", "privacy.html": "privacy"}
PAGE_LABEL = {"index.html": "Home", "diensten.html": "Diensten", "werkwijze.html": "Werkwijze",
              "over-ons.html": "Over ons", "privacy.html": "Privacy"}
RESERVED = {"index", "diensten", "werkwijze", "over-ons", "over-mij", "kennismaking", "privacy", "404", "admin", "assets"}

# ---------------------------------------------------------------- tekstopmaak
def fmt_inline(t):
    """*woord* = cursief slotwoord, **woord** = vet, [tekst](link) = link. Rest wordt veilig ge-escaped."""
    t = _html.escape(str(t or ""), quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a class="ulink" href="{_html.escape(m.group(2))}">{m.group(1)}</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r'<em class="serif-i">\1</em>', t)
    return t


def fmt_title(t):
    return fmt_inline(t).replace("\n", "<br>")


def fmt_text(t, cls="body muted", style=""):
    """Alinea's (lege regel), opsommingen (regels met '- ') en regelafbrekingen."""
    out = []
    for blk in re.split(r"\n\s*\n", str(t or "").strip()):
        lines = [l for l in blk.split("\n") if l.strip()]
        if not lines:
            continue
        # regels groeperen: opsomming ('- ') en gewone tekst mogen in één blok staan
        groups = []
        for l in lines:
            is_li = l.lstrip().startswith("- ")
            if groups and groups[-1][0] == is_li:
                groups[-1][1].append(l)
            else:
                groups.append((is_li, [l]))
        for is_li, ls in groups:
            if is_li:
                out.append('<ul class="blk-list">' + "".join(f"<li>{fmt_inline(l.lstrip()[2:])}</li>" for l in ls) + "</ul>")
            else:
                out.append(f'<p class="{cls}" style="{style}">' + "<br>".join(fmt_inline(l) for l in ls) + "</p>")
    return "".join(out)


def img_src(v, default):
    v = (v or "").strip()
    if not v:
        return f"assets/{default}"
    return v.lstrip("/")


def slugify(t):
    t = re.sub(r"<[^>]+>", "", t or "").lower()
    t = (t.replace("é", "e").replace("ë", "e").replace("è", "e").replace("ï", "i").replace("ó", "o").replace("ö", "o")
         .replace("ü", "u").replace("á", "a").replace("à", "a").replace("’", "").replace("'", ""))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40] or "sectie"


# ---------------------------------------------------------------- bloktypes
def _wrap(b, inner, pad="120px", light_ok=True):
    sid = f' id="{slugify(b["anker"])}"' if b.get("anker") else ""
    if light_ok and b.get("achtergrond") == "licht":
        return f'<section class="light blk"{sid}><div class="wrap" style="padding-block: {pad}">{inner}</div></section>'
    return f'<section class="wrap blk"{sid} style="padding-block: {pad}">{inner}</section>'


def _button(b):
    if not (b.get("knop_tekst") and b.get("knop_link")):
        return ""
    return (f'<div><a class="btn btn-{"dark" if b.get("achtergrond") == "licht" else "light"}" href="{_html.escape(b["knop_link"])}">'
            f'{_html.escape(b["knop_tekst"])}<span class="arr">{ARR}</span></a></div>')


def b_titel_tekst(b):
    return _wrap(b, f'''<div class="reveal" style="display: flex; flex-direction: column; gap: 28px; max-width: 46rem">
<h2 class="h2">{fmt_title(b.get("titel"))}</h2>
{fmt_text(b.get("tekst"), "lead muted")}
{_button(b)}
</div>''')


def b_tekst(b):
    return _wrap(b, f'''<div class="reveal blk-text" style="display: flex; flex-direction: column; gap: 18px; max-width: 44rem">
{f'<h3 class="h3">{fmt_title(b["titel"])}</h3>' if b.get("titel") else ""}
{fmt_text(b.get("tekst"), "body")}
</div>''', pad="72px")


def b_tekst_foto(b):
    rev = "row-reverse" if b.get("foto_links") else "row"
    return _wrap(b, f'''<div class="blk-split" style="display: flex; flex-wrap: wrap; flex-direction: {rev}; align-items: center; gap: 48px 80px">
<div class="reveal" style="flex: 1 1 340px; min-width: 0; display: flex; flex-direction: column; gap: 24px">
<h2 class="h2">{fmt_title(b.get("titel"))}</h2>
{fmt_text(b.get("tekst"), "body muted")}
{_button(b)}
</div>
<div class="media reveal" style="flex: 1 1 360px; min-width: 0; border-radius: 28px; aspect-ratio: 4 / 3">
<img src="{img_src(b.get("foto"), "d2.webp")}" alt="{_html.escape(b.get("alt") or "")}" style="width: 100%; height: 100%; object-fit: cover; object-position: {_html.escape(b.get("focus") or "50% 50%")}">
</div>
</div>''')


def b_kaarten(b):
    items = (b.get("kaarten") or [])[:8]
    cards = []
    for i, k in enumerate(items):
        tag, href = ("a", f' href="{_html.escape(k["link"])}"') if k.get("link") else ("div", "")
        arrow = f'<span class="tile-arrow" style="width: 34px; height: 34px; border-radius: 50%; border: 1px solid rgba(238,234,227,.2); display: inline-flex; align-items: center; justify-content: center">{ARR14}</span>' if k.get("link") else ""
        cards.append(f'''<{tag}{href} class="card zoom" style="flex: none; width: clamp(270px, 24vw, 340px); display: flex; flex-direction: column">
<div class="media" style="height: 220px"><img src="{img_src(k.get("foto"), ["d1.webp", "d2.webp", "d3.webp", "d4.webp", "d5.webp", "d6.webp"][i % 6])}" alt="{_html.escape(k.get("alt") or "")}" style="position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover"></div>
<div style="padding: 22px 24px 24px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; justify-content: space-between; align-items: center"><span class="label">{i + 1:02d}</span>{arrow}</div>
<span class="h3" style="font-size: 26px">{fmt_title(k.get("titel"))}</span>
<span class="body muted" style="font-size: 14.5px; line-height: 1.5">{fmt_inline(k.get("tekst"))}</span>
</div>
</{tag}>''')
    link = f'<a class="ulink" href="{_html.escape(b["link"])}">{_html.escape(b.get("link_tekst") or "Bekijk meer")} {ARR}</a>' if b.get("link") else ""
    sid = f' id="{slugify(b["anker"])}"' if b.get("anker") else ""
    return f'''<section class="hs-section blk"{sid}>
<div class="hs-sticky">
<div class="wrap" style="width: 100%; padding-block: 40px">
<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 20px; margin-bottom: 36px">
<h2 class="h2" style="font-size: clamp(36px, 4.4vw, 64px)">{fmt_title(b.get("titel"))}</h2>
{link}
</div>
<div class="hs-track">
{"".join(cards)}
</div>
</div>
</div>
</section>'''


def b_stappen(b):
    st = (b.get("stappen") or [])[:6]
    inner = "".join(f'''<div style="display: flex; flex-direction: column; gap: 18px"><div class="rule line-in"></div><span class="count" style="font-size: clamp(64px, 6.4vw, 104px); font-weight: 500; letter-spacing: -.06em; line-height: 1">{i + 1:02d}</span><span style="font-size: 22px; font-weight: 500; letter-spacing: -.02em">{fmt_inline(s.get("titel"))}</span><span class="body muted" style="font-size: 15px">{fmt_inline(s.get("tekst"))}</span></div>''' for i, s in enumerate(st))
    return _wrap(b, f'''<div style="display: flex; flex-direction: column; gap: 56px">
<h2 class="h2 reveal" style="max-width: 18ch">{fmt_title(b.get("titel"))}</h2>
<div class="m-steps" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 40px 32px">{inner}</div>
</div>''')


def b_punten(b):
    ps = (b.get("punten") or [])[:8]
    inner = "".join(f'''<div class="reveal" style="display: flex; flex-direction: column; gap: 14px; padding-block: 28px; border-top: 1px solid {"rgba(12,12,10,.12)" if b.get("achtergrond") == "licht" else "rgba(238,234,227,.14)"}"><span class="label">{i + 1:02d}</span><span style="font-size: 22px; font-weight: 500; letter-spacing: -.02em">{fmt_inline(p.get("titel"))}</span><span class="body muted" style="font-size: 15px">{fmt_inline(p.get("tekst"))}</span></div>''' for i, p in enumerate(ps))
    return _wrap(b, f'''<div style="display: flex; flex-direction: column; gap: 56px">
<h2 class="h2 reveal" style="max-width: 18ch">{fmt_title(b.get("titel"))}</h2>
<div class="m-deals" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0 28px">{inner}</div>
</div>''')


def b_statement(b):
    return f'''<section class="words-scope blk" style="height: 1600px; position: relative">
<div style="position: sticky; top: 0; height: min(100svh, 920px); display: flex; align-items: center">
<div class="wrap" style="width: 100%">
<p style="margin: 0; max-width: 24ch; font-weight: 500; font-size: clamp(34px, 4.8vw, 76px); line-height: 1.03; letter-spacing: -.04em">{WORDS(fmt_title(b.get("tekst")).replace('<em class="serif-i">', "<em class=serif-i>").replace('<a class="ulink" href=', "<a href=").replace("<br>", " <br> "))}</p>
</div>
</div>
</section>'''


def b_vragen(b):
    light = b.get("achtergrond", "licht") == "licht"
    bc = "rgba(12,12,10,.12)" if light else "rgba(238,234,227,.14)"
    qs = "".join(f'<details class="faq" style="border-color: {bc}"><summary>{fmt_inline(q.get("vraag"))}<span class="plus"></span></summary><p>{fmt_inline(q.get("antwoord"))}</p></details>' for q in (b.get("vragen") or []))
    inner = f'''<div style="display: flex; flex-wrap: wrap; gap: 48px 80px">
<div style="flex: 1 1 300px; min-width: 0"><div class="m-unstick" style="position: sticky; top: 120px; display: flex; flex-direction: column; gap: 24px">
<h2 class="h2">{fmt_title(b.get("titel"))}</h2>
{fmt_text(b.get("tekst"), "body muted", "max-width: 24rem")}
</div></div>
<div class="faq-list" style="flex: 2 1 520px; min-width: 0; border-bottom: 1px solid {bc}">{qs}</div>
</div>'''
    b = dict(b, achtergrond="licht" if light else "donker")
    return _wrap(b, inner, pad="140px")


def b_foto(b):
    cap = f'<p class="body muted" style="margin-top: 16px; font-size: 14px">{fmt_inline(b["onderschrift"])}</p>' if b.get("onderschrift") else ""
    return f'''<section class="wrap blk" style="padding-block: 40px">
<div class="media reveal" style="border-radius: 32px; height: clamp(320px, 52vw, 680px)">
<img src="{img_src(b.get("foto"), "d4.webp")}" alt="{_html.escape(b.get("alt") or "")}" style="width: 100%; height: 100%; object-fit: cover; object-position: {_html.escape(b.get("focus") or "50% 50%")}">
</div>{cap}
</section>'''


def b_cta(b):
    return CTA(fmt_title(b.get("titel") or "Begin met *één* gesprek."),
               fmt_inline(b.get("tekst") or "Een korte kennismaking, met de link van de huidige site erbij."))


RENDER = {"titel_tekst": b_titel_tekst, "tekst": b_tekst, "tekst_foto": b_tekst_foto, "kaarten": b_kaarten,
          "stappen": b_stappen, "punten": b_punten, "statement": b_statement, "vragen": b_vragen,
          "foto": b_foto, "cta": b_cta}

# door build.py gezet (huisstijl-helpers)
ARR = ARR14 = ""
WORDS = lambda t: t
CTA = lambda t, l: ""


def setup(arr, arr14, words, cta):
    global ARR, ARR14, WORDS, CTA
    ARR, ARR14, WORDS, CTA = arr, arr14, words, cta


def render(blocks_):
    out = []
    for b in blocks_ or []:
        if not isinstance(b, dict) or b.get("verbergen") or b.get("type") not in RENDER:
            continue
        out.append(RENDER[b["type"]](b))
    return "\n".join(out)


# ---------------------------------------------------------------- vaste secties
def _main(soup):
    root = soup.select_one("#dc-root[data-static]")
    return root.find("main") if root else None


def find_sections(name, html):
    """Vaste id per sectie onder de bovenkant, op volgorde, uit het ontwerp (nog zonder klantteksten). [(id, label)]"""
    if name not in SECTION_PAGES:
        return []
    soup = BeautifulSoup(html, "html.parser")
    main = _main(soup)
    if main is None:
        return []
    found, seen = [], set()
    kids = [c for c in main.find_all(recursive=False) if c.name]
    for i, c in enumerate(kids):
        if i == 0:
            continue  # bovenkant (hero) blijft vast
        hd = c.find(["h1", "h2", "h3"])
        txt = " ".join(hd.get_text(" ", strip=True).split()) if hd else ""
        if not txt:
            cls = " ".join(c.get("class") or [])
            words_ = c.get_text(" ", strip=True).split()
            pp = c.find("p")
            if "band" in cls:
                txt = "Beeld voor en na"
            elif pp and len(pp.get_text(" ", strip=True).split()) > 3:
                txt = " ".join(pp.get_text(" ", strip=True).split())[:48]
            elif words_:
                txt = "Strook: " + ", ".join(words_[:3]) + " …"
            else:
                txt = f"Beeld {i}"
        sid = slugify(txt)
        while sid in seen:
            sid += "-2"
        seen.add(sid)
        found.append((sid, txt[:60]))
    return found


def save_index(index):
    os.makedirs(CONTENT, exist_ok=True)
    with open(SEC_INDEX, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, indent=1)


def load_index():
    try:
        return json.load(open(SEC_INDEX, encoding="utf-8"))
    except Exception:
        return {}


def _load(path):
    try:
        return yaml.safe_load(open(path, encoding="utf-8")) or {}
    except FileNotFoundError:
        return {}


def ensure_section_files(index):
    """Maakt content/secties/<pagina>.yml aan met de volgorde van het ontwerp (nooit overschrijven)."""
    os.makedirs(SEC_DIR, exist_ok=True)
    for name, secs in index.items():
        p = os.path.join(SEC_DIR, SECTION_PAGES[name] + ".yml")
        if os.path.exists(p):
            continue
        data = {"secties": [{"type": "vast", "sectie": sid} for sid, _ in secs]}
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# Volgorde van de secties op deze pagina. Beheer via /admin (Secties per pagina).\n")
            yaml.safe_dump(data, fh, allow_unicode=True, sort_keys=False)


def arrange(name, html, ids):
    """Zet de secties in de volgorde uit content/secties, verbergt weggehaalde secties en voegt nieuwe blokken toe.
    ids = sectie-ids van het ontwerp op volgorde (de koppeling gaat op positie, dus klantteksten veranderen niets)."""
    if name not in SECTION_PAGES or not ids:
        return html
    spec = (_load(os.path.join(SEC_DIR, SECTION_PAGES[name] + ".yml")) or {}).get("secties")
    if not isinstance(spec, list):
        return html
    soup = BeautifulSoup(html, "html.parser")
    main = _main(soup)
    if main is None:
        return html
    kids = [c for c in main.find_all(recursive=False) if c.name]
    if len(kids) - 1 != len(ids):
        return html  # ontwerp veranderd zonder nieuwe index: veilig niets doen
    fixed = dict(zip(ids, kids[1:]))
    default = list(ids)
    plan, used = [], set()
    for item in spec:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "vast":
            sid = item.get("sectie")
            if sid in fixed and sid not in used and not item.get("verbergen"):
                plan.append(("vast", sid)); used.add(sid)
        elif item.get("type") in RENDER and not item.get("verbergen"):
            plan.append(("blok", item))
    if [p[1] for p in plan] == default:
        return html  # niets veranderd: ontwerp exact behouden
    for c in kids[1:]:
        c.extract()
    for kind, v in plan:
        if kind == "vast":
            main.append(fixed[v])
        else:
            frag = BeautifulSoup(RENDER[v["type"]](v), "html.parser")
            for n in [n for n in frag.contents]:
                main.append(n.extract())
    return str(soup)


# ---------------------------------------------------------------- extra pagina's
def load_pages():
    """Alle extra pagina's (ook gearchiveerde), gesorteerd op menupositie."""
    out = []
    if not os.path.isdir(PAGE_DIR):
        return out
    for f in sorted(os.listdir(PAGE_DIR)):
        if not f.endswith((".yml", ".yaml")):
            continue
        d = _load(os.path.join(PAGE_DIR, f))
        slug = slugify(d.get("slug") or f.rsplit(".", 1)[0])
        if not d or slug in RESERVED:
            continue
        d["slug"] = slug
        d["file"] = slug + ".html"
        d["online"] = (d.get("status") or "online") == "online"
        out.append(d)
    out.sort(key=lambda d: (d.get("positie") or 50, d.get("titel") or ""))
    return out


# ---------------------------------------------------------------- beheerscherm (Decap)
TIP = "*woord* = cursief slotwoord · **woord** = vet · [tekst](pagina.html) = link · lege regel = nieuwe alinea · regels met '- ' = opsomming"


def _common(bg=True, anchor=True):
    f = []
    if bg:
        f.append({"label": "Achtergrond", "name": "achtergrond", "widget": "select", "options": [{"label": "Donker", "value": "donker"}, {"label": "Licht", "value": "licht"}], "default": "donker", "required": False})
    if anchor:
        f.append({"label": "Anker (optioneel)", "name": "anker", "widget": "string", "required": False, "hint": "Kort woord zonder spaties, zodat je kunt linken naar pagina.html#anker."})
    f.append({"label": "Tijdelijk verbergen", "name": "verbergen", "widget": "boolean", "default": False, "required": False})
    return f


def _img(name="foto", label="Foto"):
    return [{"label": label, "name": name, "widget": "image", "required": False, "choose_url": False, "hint": "Liggende foto werkt het best. Leeg = standaardfoto in de huisstijl."},
            {"label": "Beschrijving foto (alt-tekst)", "name": "alt", "widget": "string", "required": False, "hint": "Wat staat er op de foto?"}]


def _btn():
    return [{"label": "Knop: tekst", "name": "knop_tekst", "widget": "string", "required": False},
            {"label": "Knop: link", "name": "knop_link", "widget": "string", "required": False, "hint": "Bijv. kennismaking.html of diensten.html#beheer"}]


def block_types():
    T = lambda label: {"label": label, "name": "titel", "widget": "string", "hint": TIP, "pattern": [".{1,90}", "Houd de titel kort (max. 90 tekens)."]}
    X = lambda label="Tekst", req=False: {"label": label, "name": "tekst", "widget": "text", "required": req, "hint": TIP}
    return [
        {"label": "Titel met tekst", "name": "titel_tekst", "widget": "object", "summary": "Titel met tekst · {{fields.titel}}", "fields": [T("Titel"), X()] + _btn() + _common()},
        {"label": "Tekst", "name": "tekst", "widget": "object", "summary": "Tekst · {{fields.titel}}", "fields": [dict(T("Tussenkop (optioneel)"), required=False), X("Tekst", True)] + _common()},
        {"label": "Tekst met foto", "name": "tekst_foto", "widget": "object", "summary": "Tekst met foto · {{fields.titel}}", "fields": [T("Titel"), X()] + _img() + [
            {"label": "Foto links", "name": "foto_links", "widget": "boolean", "default": False, "required": False}] + _btn() + _common()},
        {"label": "Kaarten (schuiven mee / swipen)", "name": "kaarten", "widget": "object", "summary": "Kaarten · {{fields.titel}}", "fields": [T("Titel"),
            {"label": "Link rechtsboven: tekst", "name": "link_tekst", "widget": "string", "required": False},
            {"label": "Link rechtsboven: adres", "name": "link", "widget": "string", "required": False},
            {"label": "Kaarten", "name": "kaarten", "widget": "list", "min": 2, "max": 8, "summary": "{{fields.titel}}", "fields": [
                {"label": "Titel", "name": "titel", "widget": "string", "pattern": [".{1,40}", "Max. 40 tekens"]},
                {"label": "Tekst", "name": "tekst", "widget": "text", "required": False, "pattern": ["^[\\s\\S]{0,140}$", "Max. 140 tekens"]}] + _img() + [
                {"label": "Link (optioneel)", "name": "link", "widget": "string", "required": False}]}] + _common(bg=False)},
        {"label": "Stappen (genummerd)", "name": "stappen", "widget": "object", "summary": "Stappen · {{fields.titel}}", "fields": [T("Titel"),
            {"label": "Stappen", "name": "stappen", "widget": "list", "min": 2, "max": 6, "summary": "{{fields.titel}}", "fields": [
                {"label": "Titel", "name": "titel", "widget": "string"}, {"label": "Tekst", "name": "tekst", "widget": "text", "required": False}]}] + _common()},
        {"label": "Punten (genummerde lijst)", "name": "punten", "widget": "object", "summary": "Punten · {{fields.titel}}", "fields": [T("Titel"),
            {"label": "Punten", "name": "punten", "widget": "list", "min": 2, "max": 8, "summary": "{{fields.titel}}", "fields": [
                {"label": "Titel", "name": "titel", "widget": "string"}, {"label": "Tekst", "name": "tekst", "widget": "text", "required": False}]}] + _common()},
        {"label": "Statement (woorden lichten op)", "name": "statement", "widget": "object", "summary": "Statement · {{fields.tekst}}", "fields": [
            {"label": "Zin", "name": "tekst", "widget": "text", "hint": "Eén of twee korte zinnen. " + TIP, "pattern": ["^[\\s\\S]{1,220}$", "Max. 220 tekens"]}] + _common(bg=False, anchor=False)},
        {"label": "Veelgestelde vragen", "name": "vragen", "widget": "object", "summary": "Vragen · {{fields.titel}}", "fields": [T("Titel"), X("Tekst naast de vragen"),
            {"label": "Vragen", "name": "vragen", "widget": "list", "summary": "{{fields.vraag}}", "fields": [
                {"label": "Vraag", "name": "vraag", "widget": "string"}, {"label": "Antwoord", "name": "antwoord", "widget": "text"}]}] + _common()},
        {"label": "Brede foto", "name": "foto", "widget": "object", "summary": "Foto · {{fields.alt}}", "fields": _img() + [
            {"label": "Focuspunt", "name": "focus", "widget": "string", "required": False, "hint": "Bijv. 50% 30%"},
            {"label": "Onderschrift", "name": "onderschrift", "widget": "string", "required": False}] + _common(bg=False)},
        {"label": "Contactblok (kennismaking)", "name": "cta", "widget": "object", "summary": "Contactblok · {{fields.titel}}", "fields": [
            dict(T("Titel"), required=False, hint="Leeg = 'Begin met één gesprek.' " + TIP), X()] + _common(bg=False, anchor=False)},
    ]


def decap_collections():
    idx = load_index()
    files = []
    for name, secs in idx.items():
        opts = [{"label": lab, "value": sid} for sid, lab in secs]
        vast = {"label": "Bestaande sectie (uit het ontwerp)", "name": "vast", "widget": "object", "summary": "Ontwerp · {{fields.sectie}}", "fields": [
            {"label": "Sectie", "name": "sectie", "widget": "select", "options": opts},
            {"label": "Tijdelijk verbergen", "name": "verbergen", "widget": "boolean", "default": False, "required": False}]}
        files.append({"label": PAGE_LABEL[name], "name": SECTION_PAGES[name], "file": f"content/secties/{SECTION_PAGES[name]}.yml", "fields": [
            {"label": "Secties (onder de bovenkant)", "name": "secties", "widget": "list", "types": [vast] + block_types(),
             "hint": "Een nieuwe sectie komt onderaan de lijst (dus onderaan de pagina, onder het contactblok): versleep hem naar de juiste plek. Na publiceren staat het binnen 1-2 minuten online; zie je het niet, ververs dan met Ctrl+F5 (de browser kan tot 10 minuten de oude versie tonen). Versleep om de volgorde te veranderen. Weghalen of 'Tijdelijk verbergen' = niet tonen. Een weggehaalde ontwerpsectie terugzetten: 'Bestaande sectie' toevoegen en kiezen."}]})
    pages = {"label": "Extra pagina's", "name": "extra_paginas", "label_singular": "Pagina", "folder": "content/extra-paginas",
             "create": True, "delete": True, "extension": "yml", "format": "yml", "slug": "{{slug}}", "identifier_field": "titel",
             "summary": "{{titel}} · {{status}}", "fields": [
                 {"label": "Naam in menu", "name": "titel", "widget": "string", "pattern": [".{1,24}", "Kort houden (max. 24 tekens)"]},
                 {"label": "Webadres", "name": "slug", "widget": "string", "pattern": ["^[a-z0-9-]+$", "Alleen kleine letters, cijfers en streepjes"], "hint": "Wordt tagent.nl/<webadres>.html. Na publicatie niet meer veranderen."},
                 {"label": "Status", "name": "status", "widget": "select", "options": [{"label": "Online", "value": "online"}, {"label": "Gearchiveerd (niet zichtbaar)", "value": "gearchiveerd"}], "default": "online"},
                 {"label": "In het menu", "name": "in_menu", "widget": "boolean", "default": True, "required": False},
                 {"label": "In de footer", "name": "in_footer", "widget": "boolean", "default": True, "required": False},
                 {"label": "Positie in menu", "name": "positie", "widget": "number", "value_type": "int", "default": 50, "required": False, "hint": "Lager = eerder in het menu (na de vaste pagina's)."},
                 {"label": "Bovenkant: titel", "name": "hero_titel", "widget": "text", "hint": "Elke regel wordt een regel in de grote titel. " + TIP},
                 {"label": "Bovenkant: tekst", "name": "hero_tekst", "widget": "text", "required": False},
                 {"label": "Bovenkant: achtergrondfoto", "name": "hero_foto", "widget": "image", "required": False, "choose_url": False, "hint": "Leeg = standaardfoto in de huisstijl."},
                 {"label": "Secties", "name": "blokken", "widget": "list", "types": block_types(), "hint": "Voeg secties toe, versleep ze of haal ze weg. Na publiceren staat de pagina binnen 1-2 minuten online op tagent.nl/<webadres>.html en in het menu; zie je hem niet, ververs dan met Ctrl+F5."},
                 {"label": "Vindbaarheid in Google", "name": "seo", "widget": "object", "collapsed": True, "required": False, "fields": [
                     {"label": "Paginatitel", "name": "titel", "widget": "string", "required": False},
                     {"label": "Omschrijving", "name": "omschrijving", "widget": "text", "required": False}]},
             ]}
    return [{"label": "Secties per pagina", "name": "secties", "files": files}, pages]

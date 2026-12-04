#!/usr/bin/env python3
"""Renderiza um carrossel @memoriasalviverdes a partir de um spec.json.

Uso: python carousel/render.py drafts/<id>/spec.json
Gera drafts/<id>/slide_01.jpg ... (1080x1350) e valida o layout por pixels.
Falha (exit 1) se algum texto invadir a zona da barra de progresso.
"""
import base64, html, json, re, sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
NEON, SUB = "#3DE87A", "#9AA39D"
GRAD = "linear-gradient(158deg,#0D3818 0%,#08240F 55%,#061B0C 100%)"
SAIRA = "font-family:'Saira';font-variation-settings:'wght' 900,'wdth' 72;"


def b64(p):
    return base64.b64encode(Path(p).read_bytes()).decode()


def esc(t):
    """Escapa HTML e converte **negrito** em <b>."""
    t = html.escape(str(t), quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


def title(t, cls="hl"):
    if isinstance(t, (list, tuple)):
        w, g = (list(t) + [""])[:2]
        return f'<h2 class="{cls}"><span class="w">{esc(w)}</span><br><span class="g">{esc(g)}</span></h2>'
    w, _, g = str(t).partition("|")
    return f'<h2 class="{cls}"><span class="w">{esc(w)}</span> <span class="g">{esc(g)}</span></h2>'


def kick(t):
    return f'<span class="kick">{esc(t)}</span>' if t else ""


def sub(t):
    return f'<p class="sub">{esc(t)}</p>' if t else ""


def note(t):
    return f'<p class="note">{esc(t)}</p>' if t else ""


def chips(items):
    return '<div class="chips">' + "".join(f'<span class="chip">{esc(i)}</span>' for i in items) + "</div>"


def build_slide(s, n, total, photo_uri):
    t = s["type"]
    last = n == total
    if t == "cover":
        inner = ""
        if photo_uri:
            inner += '<div class="photocard"></div>'
        inner += kick(s.get("kick"))
        tt = s["title"]
        if isinstance(tt, (list, tuple)):
            w, g = (list(tt) + [""])[:2]
            inner += f'<h1 class="hl cover"><span class="w">{esc(w)}</span><br><span class="g">{esc(g)}</span></h1>'
        else:
            w, _, g = str(tt).partition("|")
            inner += f'<h1 class="hl cover"><span class="w">{esc(w)}</span> <span class="g">{esc(g)}</span></h1>'
        inner += sub(s.get("sub"))
    elif t == "cards":
        inner = kick(s.get("kick")) + title(s["title"]) + '<div class="cards">' + "".join(
            f'<div class="scard">{esc(c)}</div>' for c in s["cards"]) + "</div>" + note(s.get("note"))
    elif t == "bignum":
        wide = " wide" if s.get("wide") else ""
        inner = (kick(s.get("kick")) + f'<div class="bignum{wide}">{esc(s["number"])}</div>'
                 + f'<h2 class="hl statlbl"><span class="w">{esc(s["label"])}</span></h2>' + sub(s.get("sub")))
    elif t == "strip":
        stats = "".join(f'<div class="stat"><span class="sn">{esc(a)}</span><span class="sl">{esc(b)}</span></div>'
                        for a, b in s["stats"])
        inner = kick(s.get("kick")) + title(s["title"]) + f'<div class="strip">{stats}</div>' + sub(s.get("sub"))
    elif t == "kv":
        rows = "".join(f'<div class="kvcard"><span class="kvl">{esc(a)}</span><span class="kvv">{esc(b)}</span></div>'
                       for a, b in s["rows"])
        inner = kick(s.get("kick")) + title(s["title"]) + f'<div class="cards">{rows}</div>' + note(s.get("note"))
    elif t == "chips":
        inner = kick(s.get("kick")) + title(s["title"]) + sub(s.get("sub")) + chips(s["chips"]) + note(s.get("note"))
    elif t == "text":
        inner = kick(s.get("kick")) + title(s["title"]) + "".join(sub(p) for p in s.get("paragraphs", [s.get("sub")]))
    elif t == "cta":
        inner = ('<div class="center-c"><span class="mabig">MA</span>' + title(s["title"], "hl ctr") + sub(s.get("sub"))
                 + '<div class="pill">+ @memoriasalviverdes</div></div>')
    else:
        raise ValueError(f"tipo de slide desconhecido: {t}")
    pct = n / total * 100
    arrow = "" if last else (f'<div class="arrow"><svg width="26" height="26" viewBox="0 0 24 24" fill="none">'
                             f'<path d="M9 6l6 6-6 6" stroke="{NEON}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
    return (f'<div class="slide"><div class="glow"></div>'
            f'<div class="topbar"><span class="mabadge">MA</span><span class="handle">@memoriasalviverdes</span></div>'
            f'<span class="numpill">{n}/{total}</span><div class="content">{inner}</div>'
            f'<div class="pbar"><div class="ptrack"><div class="pfill" style="width:{pct:.2f}%;"></div></div></div>{arrow}</div>')


def css(photo_uri):
    fonts = "".join(
        "@font-face{font-family:'%s';font-weight:100 900;font-display:block;src:url(data:font/ttf;base64,%s) format('truetype');}"
        % (fam, b64(FONTS / fn)) for fam, fn in (("Saira", "Saira.ttf"), ("Inter", "Inter.ttf")))
    photo = f"url('{photo_uri}')" if photo_uri else "none"
    return "*{margin:0;padding:0;box-sizing:border-box;}" + fonts + """
body{background:#05140A;font-family:'Inter',sans-serif;}
.slide{position:relative;width:420px;height:525px;overflow:hidden;background:%GRAD%;}
.glow{position:absolute;inset:0;z-index:1;background:radial-gradient(55% 32% at 50% 40%,rgba(61,232,122,.15),transparent 70%);}
.topbar{position:absolute;top:22px;left:0;right:0;z-index:6;display:flex;align-items:center;justify-content:center;gap:9px;}
.mabadge{width:26px;height:26px;border-radius:50%;background:#0f4a24;border:1.5px solid #3DE87A;display:flex;align-items:center;justify-content:center;font-family:'Saira';font-weight:900;font-size:10px;color:#fff;}
.handle{font-weight:700;font-size:12px;letter-spacing:2.5px;text-transform:uppercase;color:#fff;}
.numpill{position:absolute;top:17px;right:20px;z-index:7;font-weight:700;font-size:12px;color:#fff;background:rgba(0,0,0,.4);border:1px solid rgba(255,255,255,.14);padding:3px 11px;border-radius:14px;}
.content{position:absolute;inset:0;z-index:5;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:86px 32px 72px;}
.kick{display:block;font-weight:700;font-size:12px;letter-spacing:3px;text-transform:uppercase;color:%NEON%;margin-bottom:11px;}
.hl{%SAIRA%text-transform:uppercase;line-height:.96;font-size:37px;}
.hl.ctr{text-align:center;} .hl.cover{font-size:42px;line-height:.95;}
.hl .w{color:#fff;} .hl .g{color:%NEON%;}
.statlbl{font-size:26px;margin-top:4px;line-height:1.0;}
.sub{margin-top:13px;font-size:14px;font-weight:400;line-height:1.45;color:%SUB%;max-width:335px;}
.sub b{color:#fff;font-weight:700;}
.bignum{%SAIRA%font-size:150px;line-height:.84;color:%NEON%;letter-spacing:-1px;text-shadow:0 0 44px rgba(61,232,122,.5);}
.bignum.wide{font-size:112px;letter-spacing:0;}
.cards{margin-top:16px;width:100%;display:flex;flex-direction:column;gap:10px;}
.scard{background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);border-radius:13px;padding:13px 16px;font-weight:500;font-size:13.5px;line-height:1.35;color:#E4EEE7;text-align:left;}
.scard b{color:#fff;font-weight:700;}
.kvcard{display:flex;align-items:center;justify-content:space-between;gap:12px;background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);border-radius:13px;padding:14px 16px;text-align:left;}
.kvl{font-weight:500;font-size:13px;color:#CBD8CE;}
.kvv{%SAIRA%font-size:15px;color:%NEON%;text-align:right;}
.chips{margin-top:20px;display:flex;flex-wrap:wrap;justify-content:center;gap:10px;max-width:340px;}
.chip{font-weight:700;font-size:14px;color:#fff;background:linear-gradient(180deg,rgba(61,232,122,.14),rgba(61,232,122,.05));border:1px solid rgba(61,232,122,.45);border-radius:22px;padding:9px 18px;}
.strip{margin-top:20px;width:100%;display:flex;justify-content:space-between;gap:8px;}
.stat{flex:1;display:flex;flex-direction:column;align-items:center;gap:6px;background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);border-radius:13px;padding:14px 4px;}
.sn{%SAIRA%font-size:46px;line-height:.9;color:%NEON%;text-shadow:0 0 22px rgba(61,232,122,.4);}
.sl{font-weight:600;font-size:10.5px;letter-spacing:.5px;text-transform:uppercase;color:%SUB%;text-align:center;line-height:1.25;padding:0 4px;}
.photocard{width:100%;height:200px;border-radius:16px;border:1px solid rgba(255,255,255,.14);margin-bottom:16px;background:#0b1a10 %PHOTO% center 20%/cover no-repeat;box-shadow:0 10px 26px rgba(0,0,0,.45);}
.note{margin-top:18px;font-style:italic;font-size:12px;color:%SUB%;max-width:344px;}
.center-c{display:flex;flex-direction:column;align-items:center;text-align:center;}
.center-c .hl{font-size:40px;}
.mabig{width:60px;height:60px;border-radius:50%;background:#0f4a24;border:2px solid #3DE87A;display:flex;align-items:center;justify-content:center;font-family:'Saira';font-weight:900;font-size:20px;color:#fff;margin-bottom:20px;box-shadow:0 0 26px rgba(61,232,122,.45);}
.pill{margin-top:20px;font-weight:700;font-size:15px;color:#15913F;background:#fff;padding:12px 26px;border-radius:26px;}
.pbar{position:absolute;bottom:0;left:0;right:0;padding:16px 30px 22px;z-index:10;}
.ptrack{height:3px;background:rgba(255,255,255,.14);border-radius:2px;overflow:hidden;}
.pfill{height:100%;background:%NEON%;border-radius:2px;}
.arrow{position:absolute;right:8px;top:0;bottom:0;width:36px;z-index:9;display:flex;align-items:center;justify-content:center;}
""".replace("%GRAD%", GRAD).replace("%NEON%", NEON).replace("%SUB%", SUB).replace("%SAIRA%", SAIRA).replace("%PHOTO%", photo)


def validate(png, n):
    """Texto nao pode invadir a zona da barra; margens laterais minimas."""
    S = 1080 / 420
    im = np.array(Image.open(png).convert("RGB")).astype(int)
    lum = im.sum(2) / 3
    neon = (abs(im[:, :, 0] - 61) < 40) & (abs(im[:, :, 1] - 232) < 30) & (abs(im[:, :, 2] - 122) < 40)
    txt = (lum > 150) | neon
    barzone = 1350 - int(52 * S)
    reg = txt[int(100 * S):barzone + 60, :1000]
    rows = np.where(reg.sum(1) > 2)[0]
    maxy = rows.max() + int(100 * S) if len(rows) else 0
    cols = np.where(txt[int(100 * S):barzone, :1000].sum(0) > 2)[0]
    problems = []
    if barzone - maxy < 8:
        problems.append(f"slide {n}: conteudo invade a barra (folga {barzone - maxy}px)")
    if len(cols) and (cols.min() < 40 or cols.max() > 1000 - 5):
        problems.append(f"slide {n}: conteudo encosta na margem (x {cols.min()}-{cols.max()})")
    return barzone - maxy, problems


def main(spec_path):
    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out = spec_path.parent
    photo_uri = None
    if spec.get("photo") and (out / spec["photo"]).exists():
        ph = Image.open(out / spec["photo"]).convert("RGB")
        ph.thumbnail((1400, 1400))
        tmp = out / "_photo_web.jpg"
        ph.save(tmp, quality=88)
        photo_uri = "data:image/jpeg;base64," + b64(tmp)
        tmp.unlink()
    slides = spec["slides"]
    total = len(slides)
    if not 2 <= total <= 10:
        sys.exit("carrossel precisa ter de 2 a 10 slides")
    body = "".join(build_slide(s, i + 1, total, photo_uri) for i, s in enumerate(slides))
    doc = f'<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><style>{css(photo_uri)}</style></head><body>{body}</body></html>'
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 420, "height": 525}, device_scale_factor=1080 / 420)
        pg.set_content(doc, wait_until="networkidle")
        pg.wait_for_timeout(2500)
        for i in range(total):
            png = out / f"_slide_{i + 1:02d}.png"
            pg.locator(".slide").nth(i).screenshot(path=str(png))
            gap, pr = validate(png, i + 1)
            problems += pr
            im = Image.open(png).convert("RGB")
            assert im.size == (1080, 1350), im.size
            im.save(out / f"slide_{i + 1:02d}.jpg", quality=92, optimize=True)
            png.unlink()
            print(f"slide {i + 1}/{total} ok (folga da barra: {gap}px)")
        b.close()
    # folha de contato para revisao rapida (nao e postada: publish so usa slide_*.jpg)
    thumbs = [Image.open(out / f"slide_{i + 1:02d}.jpg").resize((360, 450)) for i in range(total)]
    cols = 4 if total > 4 else total
    rows_n = (total + cols - 1) // cols
    sheet = Image.new("RGB", (360 * cols, 450 * rows_n), (5, 20, 10))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % cols) * 360, (i // cols) * 450))
    sheet.save(out / "preview.jpg", quality=85)
    if problems:
        print("\n".join("PROBLEMA: " + x for x in problems))
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1])

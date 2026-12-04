#!/usr/bin/env python3
"""Publica um rascunho aprovado (drafts/<id>/) como carrossel no Instagram.

Roda neste repo PUBLICO: as imagens do rascunho aprovado (ja na main) sao servidas por
raw.githubusercontent.com, que o Instagram consegue baixar. Fluxo: valida -> cria containers
na Graph API -> publica. Segredos por variavel de ambiente:
  IG_USER_ID, IG_ACCESS_TOKEN  (token de Pagina, nao expira)
  GITHUB_REPOSITORY (dono/repo, ja definido pelo Actions)
Uso: publish.py drafts/<id> [--dry-run]
"""
import base64, json, os, re, sys, time
from pathlib import Path

import requests
from PIL import Image

GRAPH = "https://graph.facebook.com" + (("/" + os.environ["GRAPH_VERSION"]) if os.environ.get("GRAPH_VERSION") else "")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿\U0001F000-\U0001F2FF]")


def validate(d):
    post = json.loads((d / "post.json").read_text(encoding="utf-8"))
    caption = post["caption"].strip()
    slides = sorted(d.glob("slide_*.jpg"))
    errs = []
    if not 2 <= len(slides) <= 10:
        errs.append(f"{len(slides)} slides (precisa de 2 a 10)")
    tags = re.findall(r"#\w+", caption)
    if len(tags) != 5:
        errs.append(f"legenda tem {len(tags)} hashtags (regra: exatamente 5)")
    if EMOJI.search(caption):
        errs.append("legenda contem emoji (regra: sem emojis)")
    if len(caption) > 2200:
        errs.append("legenda passa de 2200 caracteres")
    for s in slides:
        if s.stat().st_size > 8 * 1024 * 1024:
            errs.append(f"{s.name} passa de 8 MB")
        with Image.open(s) as im:
            if im.format != "JPEG" or im.size != (1080, 1350):
                errs.append(f"{s.name}: precisa ser JPEG 1080x1350 (veio {im.format} {im.size})")
    if errs:
        sys.exit("VALIDACAO FALHOU:\n- " + "\n- ".join(errs))
    return caption, slides


def wait_public(url):
    for _ in range(12):
        if requests.get(url, timeout=20).status_code == 200:
            return
        time.sleep(5)
    sys.exit(f"URL publica nao ficou disponivel: {url}")


def graph(method, path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    r = requests.request(method, f"{GRAPH}/{path}", params=params if method == "GET" else None,
                         data=params if method != "GET" else None, timeout=60)
    if r.status_code >= 400:
        sys.exit(f"Graph API {path}: {r.status_code} {r.text}")
    return r.json()


def main():
    d = Path(sys.argv[1])
    dry = "--dry-run" in sys.argv
    if (d / "published.json").exists():
        print("ja publicado; nada a fazer")
        return
    caption, slides = validate(d)
    n_tags = len(re.findall(r"#\w+", caption))
    print(f"validado: {len(slides)} slides, {n_tags} hashtags")
    if dry:
        print("dry-run: parando antes de qualquer envio")
        return
    ig, repo = os.environ["IG_USER_ID"], os.environ["GITHUB_REPOSITORY"]
    urls = []
    for s in slides:
        u = f"https://raw.githubusercontent.com/{repo}/main/{d.as_posix()}/{s.name}"
        wait_public(u)
        urls.append(u)
    kids = [graph("POST", f"{ig}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
    car = graph("POST", f"{ig}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    for _ in range(20):
        st = graph("GET", car, fields="status_code").get("status_code")
        print("status do container:", st)
        if st == "FINISHED":
            break
        if st in ("ERROR", "EXPIRED"):
            sys.exit(f"container falhou: {st}")
        time.sleep(15)
    else:
        sys.exit("container nao ficou pronto a tempo")
    media_id = graph("POST", f"{ig}/media_publish", creation_id=car)["id"]
    link = graph("GET", media_id, fields="permalink").get("permalink", "")
    (d / "published.json").write_text(json.dumps({"media_id": media_id, "permalink": link,
                                                  "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, indent=1))
    print("PUBLICADO:", link or media_id)


if __name__ == "__main__":
    main()

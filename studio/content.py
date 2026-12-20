"""Read and write the site JSON, work pages, sitemap, and llms.txt."""

from __future__ import annotations

import json
import re
import secrets
import shutil
import unicodedata
from pathlib import Path

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FALLBACK_PAGE = Path(__file__).resolve().parent / "fallback_work.html"
FALLBACK_PLACE = Path(__file__).resolve().parent / "fallback_place.html"
FALLBACK_COMMISSIONS = Path(__file__).resolve().parent / "fallback_commissions.html"
MAX_IMAGES = 12
RESERVED_CITY_IDS = {"neu", "titel", "reihenfolge", "hinzufuegen"}
COMMISSIONS_URL = "https://wtho.art/images/commissions/"

COPY_GROUPS: list[tuple[str, list[tuple[str, str, bool]]]] = [
    (
        "Navigation",
        [
            ("skip", "Sprunglink", False),
            ("navWorks", "Menü: Werke", False),
            ("navAbout", "Menü: Künstler/Atelier", False),
            ("navExhibitions", "Menü: Ausstellungen", False),
            ("navNewsletter", "Menü: Newsletter", False),
            ("navContact", "Menü: Kontakt", False),
            ("navPrivacy", "Menü: Datenschutz", False),
            ("navImprint", "Menü: Impressum", False),
        ],
    ),
    (
        "Hero",
        [
            ("kicker", "Zeile über dem Namen", False),
            ("heroQuote", "Satz", True),
            ("heroLead", "Einleitung", True),
            ("ctaWorks", "Schaltfläche Werke", False),
            ("ctaContact", "Schaltfläche Anfrage", False),
        ],
    ),
    (
        "Manifest",
        [
            ("manifestoTitle", "Überschrift", False),
            ("manifestoBody", "Text", True),
        ],
    ),
    (
        "Galerie",
        [
            ("worksKicker", "Kleine Überschrift", False),
            ("worksTitle", "Überschrift", False),
            ("worksLead", "Einleitung", True),
            ("inquire", "Schaltfläche auf der Werkseite", False),
            ("inquireVisit", "Schaltfläche auf der Atelierseite", False),
            ("worksBack", "Zurück-Link auf der Werkseite", False),
        ],
    ),
    (
        "Künstler",
        [
            ("aboutKicker", "Kleine Überschrift", False),
            ("aboutTitle", "Überschrift", False),
            ("aboutP1", "Absatz 1", True),
            ("aboutP2", "Absatz 2", True),
            ("aboutP3", "Absatz 3", True),
            ("aboutP4", "Absatz 4", True),
            ("aboutQuote", "Zitat", True),
            ("aboutQuoteLink", "Link unter dem Zitat", False),
            ("aboutAtelierLink", "Link zum Atelier", False),
            ("aboutCommissionsLink", "Link zu Aufträgen und Residenzen", False),
            ("pathTitle", "Überschrift Werdegang", False),
        ],
    ),
    (
        "Ausstellungen",
        [
            ("exhibitionsKicker", "Kleine Überschrift", False),
            ("exhibitionsTitle", "Überschrift", False),
        ],
    ),
    (
        "Newsletter",
        [
            ("newsletterKicker", "Kleine Überschrift", False),
            ("newsletterTitle", "Überschrift", False),
            ("newsletterLead", "Einleitung", True),
            ("newsletterEmail", "Feld E-Mail", False),
            ("newsletterConsent", "Einwilligung", True),
            ("newsletterSubmit", "Schaltfläche", False),
            ("newsletterNote", "Hinweis", True),
            ("newsletterError", "Fehlermeldung", True),
            ("newsletterSuccess", "Erfolgsmeldung", False),
        ],
    ),
    (
        "Kontakt",
        [
            ("contactKicker", "Kleine Überschrift", False),
            ("contactTitle", "Überschrift", False),
            ("contactLead", "Einleitung", True),
            ("contactName", "Feld Name", False),
            ("contactEmail", "Feld E-Mail", False),
            ("contactWork", "Feld Werk", False),
            ("contactWorkPlaceholder", "Platzhalter Werk", False),
            ("contactMessage", "Feld Nachricht", False),
            ("visitPrefill", "Vorbelegung Nachricht Atelierbesuch", True),
            ("contactSend", "Schaltfläche", False),
            ("contactNote", "Hinweis", True),
            ("instagram", "Beschriftung Instagram", False),
            ("formSent", "Meldung gesendet", False),
            ("formFallback", "Meldung E-Mail-Programm", False),
        ],
    ),
    (
        "Fußzeile",
        [
            ("footerStudio", "Atelier", False),
            ("footerRights", "Rechte", False),
            ("footerCredit", "Gestaltung", False),
        ],
    ),
]

PLACE_IDS = ("portrait", "atelier")


class ContentError(Exception):
    pass


def dumps_json(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def load_works(root: Path) -> list:
    return load_json(root / "data" / "works.json")


def save_works(root: Path, works: list) -> None:
    write_text(root / "data" / "works.json", dumps_json(works))


def load_site(root: Path) -> dict:
    return load_json(root / "data" / "site.json")


def save_site(root: Path, site: dict) -> None:
    write_text(root / "data" / "site.json", dumps_json(site))


def slugify(text: str) -> str:
    text = text.replace("ß", "ss").replace("ẞ", "SS")
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    text = text[:60].strip("-")
    return text or "werk"


def unique_id(works: list, slug: str) -> str:
    taken = {work["id"] for work in works}
    if slug not in taken:
        return slug
    number = 2
    while f"{slug}-{number}" in taken:
        number += 1
    return f"{slug}-{number}"


def find_work(works: list, work_id: str) -> dict | None:
    for work in works:
        if work.get("id") == work_id:
            return work
    return None


def work_folder(root: Path, work_id: str) -> Path:
    if not ID_RE.fullmatch(work_id or ""):
        raise ContentError("Die Werk-ID ist ungültig.")
    root = root.resolve()
    folder = (root / "works" / work_id).resolve()
    works_dir = (root / "works").resolve()
    if folder.parent != works_dir:
        raise ContentError("Die Werk-ID ist ungültig.")
    return folder


def apply_work_fields(work: dict, form) -> dict:
    title_de = form.get("title_de", "").strip()
    title_en = form.get("title_en", "").strip()
    medium_de = form.get("medium_de", "").strip()
    medium_en = form.get("medium_en", "").strip()
    year = form.get("year", "").strip()
    if not title_de or not title_en:
        raise ContentError("Titel auf Deutsch und Englisch eintragen.")
    if not year:
        raise ContentError("Jahr eintragen.")
    if not medium_de or not medium_en:
        raise ContentError("Material auf Deutsch und Englisch eintragen.")
    layout = form.get("layout", "portrait")
    if layout not in {"portrait", "landscape"}:
        raise ContentError("Format ist ungültig.")
    work["year"] = year
    work["size"] = form.get("size", "").strip()
    work["layout"] = layout
    work["span"] = form.get("span") == "yes"
    work.setdefault("title", {})
    work.setdefault("medium", {})
    work.setdefault("statement", {})
    work["title"]["de"] = title_de
    work["title"]["en"] = title_en
    work["medium"]["de"] = medium_de
    work["medium"]["en"] = medium_en
    work["statement"]["de"] = form.get("statement_de", "").strip()
    work["statement"]["en"] = form.get("statement_en", "").strip()
    return work


def blank_work() -> dict:
    return {
        "id": "",
        "year": "",
        "size": "",
        "layout": "portrait",
        "span": False,
        "hero": False,
        "images": [],
        "title": {"de": "", "en": ""},
        "medium": {"de": "", "en": ""},
        "statement": {"de": "", "en": ""},
    }


def new_work_from_form(works: list, form) -> dict:
    work = blank_work()
    apply_work_fields(work, form)
    work["id"] = unique_id(works, slugify(work["title"]["en"]))
    work["hero"] = False
    work["images"] = []
    return work


def upsert_work(root: Path, work: dict) -> list:
    works = load_works(root)
    for index, item in enumerate(works):
        if item["id"] == work["id"]:
            works[index] = work
            break
    else:
        works.append(work)
    save_works(root, works)
    write_work_page(root, work)
    rebuild_sitemap(root, works)
    rebuild_llms(root, works, load_site(root))
    return works


def reorder_works(root: Path, ids: list[str]) -> list:
    works = load_works(root)
    current = [work["id"] for work in works]
    if sorted(ids) != sorted(current) or len(ids) != len(current):
        raise ContentError("Die Werkliste ist unvollständig.")
    by_id = {work["id"]: work for work in works}
    ordered = [by_id[work_id] for work_id in ids]
    save_works(root, ordered)
    rebuild_sitemap(root, ordered)
    rebuild_llms(root, ordered, load_site(root))
    return ordered


def set_hero(root: Path, work_id: str) -> None:
    works = load_works(root)
    if find_work(works, work_id) is None:
        raise ContentError("Dieses Werk gibt es nicht.")
    site = load_site(root)
    site["heroWorkId"] = work_id
    for work in works:
        work["hero"] = work["id"] == work_id
    save_site(root, site)
    save_works(root, works)


def delete_work(root: Path, work_id: str) -> None:
    folder = work_folder(root, work_id)
    works = [work for work in load_works(root) if work["id"] != work_id]
    if len(works) == len(load_works(root)):
        raise ContentError("Dieses Werk gibt es nicht.")
    site = load_site(root)
    if site.get("heroWorkId") == work_id:
        site["heroWorkId"] = works[0]["id"] if works else ""
        for work in works:
            work["hero"] = work["id"] == site["heroWorkId"]
    if folder.is_dir():
        shutil.rmtree(folder)
    save_works(root, works)
    save_site(root, site)
    rebuild_sitemap(root, works)
    rebuild_llms(root, works, site)


def safe_image_name(name: str) -> str:
    if not name or name.startswith(".") or Path(name).name != name:
        raise ContentError("Ungültiger Bildname.")
    return name


def normalize_image_names(folder: Path, work_id: str, names: list[str]) -> list[str]:
    present: list[Path] = []
    for name in names:
        safe_image_name(name)
        source = (folder / name).resolve()
        folder_resolved = folder.resolve()
        if source.parent != folder_resolved or not source.is_file():
            continue
        present.append(source)
    desired = [f"{work_id}.jpg" if index == 0 else f"{work_id}-{index + 1}.jpg" for index in range(len(present))]
    if [path.name for path in present] == desired:
        return desired
    temps = []
    for index, source in enumerate(present):
        temporary = folder / f".rename-{index}-{secrets.token_hex(3)}.jpg"
        source.replace(temporary)
        temps.append(temporary)
    final = []
    for temporary, name in zip(temps, desired):
        temporary.replace(folder / name)
        final.append(name)
    return final


def prune_extra_images(folder: Path, names: list[str]) -> None:
    keep = set(names) | {"index.html"}
    image_suffixes = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
    if not folder.is_dir():
        return
    for path in folder.iterdir():
        if path.name.startswith("."):
            if path.is_file():
                path.unlink()
            continue
        if path.is_file() and path.name not in keep and path.suffix.lower() in image_suffixes:
            path.unlink()


def sync_work_images(root: Path, work: dict) -> None:
    folder = work_folder(root, work["id"])
    folder.mkdir(parents=True, exist_ok=True)
    work["images"] = normalize_image_names(folder, work["id"], list(work.get("images") or []))
    prune_extra_images(folder, work["images"])


def add_jpeg(root: Path, work: dict, jpeg: bytes) -> None:
    if len(work.get("images") or []) >= MAX_IMAGES:
        raise ContentError("Höchstens 12 Bilder pro Werk.")
    folder = work_folder(root, work["id"])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"upload-{secrets.token_hex(4)}.jpg"
    write_bytes(folder / name, jpeg)
    work.setdefault("images", []).append(name)
    sync_work_images(root, work)
    upsert_work(root, work)


def remove_image(root: Path, work: dict, name: str) -> None:
    safe_image_name(name)
    images = list(work.get("images") or [])
    if name not in images:
        raise ContentError("Das Bild gehört nicht zu diesem Werk.")
    images.remove(name)
    work["images"] = images
    path = work_folder(root, work["id"]) / name
    if path.is_file():
        path.unlink()
    sync_work_images(root, work)
    upsert_work(root, work)


def reorder_images(root: Path, work: dict, names: list[str]) -> None:
    current = list(work.get("images") or [])
    if names != current and (sorted(names) != sorted(current) or len(names) != len(current)):
        raise ContentError("Die Bilderliste ist unvollständig.")
    if sorted(names) != sorted(current) or len(names) != len(current):
        raise ContentError("Die Bilderliste ist unvollständig.")
    for name in names:
        safe_image_name(name)
    work["images"] = names
    sync_work_images(root, work)
    upsert_work(root, work)


def _sub_once(pattern: str, repl, text: str, slot: str) -> str:
    def call(match):
        return repl(match) if callable(repl) else repl

    updated, count = re.subn(pattern, call, text, count=1, flags=re.S)
    if count != 1:
        raise ContentError(f"Die Werkseite hat kein Feld {slot}.")
    return updated


_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<!\*)\*(?!\*)([^*]+)\*(?!\*)")
_COLOR = re.compile(r"\\color([123])\{([^}]*)\}")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
DEFAULT_COLORS = {"color1": "#b54432", "color2": "#8a5a2b", "color3": "#2c4a3e"}


def _apply_italic(value: str) -> str:
    return _ITALIC.sub(r"<em>\1</em>", value)


def _apply_bold(value: str) -> str:
    return _apply_italic(_BOLD.sub(lambda match: "<strong>" + _apply_italic(match.group(1)) + "</strong>", value))


def _normalize_breaks(value: str) -> str:
    value = (value or "").replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n+", "\n", value)


def _strip_inline(value: str) -> str:
    text = _normalize_breaks(value or "")
    text = _COLOR.sub(r"\2", text)
    text = _BOLD.sub(r"\1", text)
    return _ITALIC.sub(r"\1", text)


def _format_inline(value: str) -> str:
    escaped = _esc(_normalize_breaks(value))

    def color(match):
        return f'<span class="ink{match.group(1)}">{_apply_bold(match.group(2))}</span>'

    escaped = _COLOR.sub(color, escaped)
    escaped = _apply_bold(escaped)
    return escaped.replace("\n", '<span class="para"></span>')


def colors_view(site: dict) -> dict:
    raw = site.get("colors") if isinstance(site.get("colors"), dict) else {}
    view = {}
    for key, default in DEFAULT_COLORS.items():
        value = str(raw.get(key) or "").strip()
        view[key] = value if _HEX.fullmatch(value) else default
    return view


def color_fields(site: dict) -> list[dict]:
    view = colors_view(site)
    return [
        {"key": "color1", "label": "Farbe 1", "value": view["color1"]},
        {"key": "color2", "label": "Farbe 2", "value": view["color2"]},
        {"key": "color3", "label": "Farbe 3", "value": view["color3"]},
    ]


def _replace_id_text(html: str, element_id: str, value: str) -> str:
    pattern = rf'(id="{re.escape(element_id)}"[^>]*>)(.*?)(</)'
    escaped = _esc(value)
    return _sub_once(pattern, lambda match: match.group(1) + escaped + match.group(3), html, element_id)


def _replace_id_html(html: str, element_id: str, value: str) -> str:
    pattern = rf'(id="{re.escape(element_id)}"[^>]*>)(.*?)(</p>)'
    return _sub_once(pattern, lambda match: match.group(1) + _format_inline(value) + match.group(3), html, element_id)


def _ensure_statement_pre_wrap(html: str) -> str:
    pattern = r"\.statement\s*\{([^}]*)\}"

    def repl(match):
        body = match.group(1)
        if re.search(r"white-space\s*:", body):
            return match.group(0)
        body = body.rstrip()
        if body and not body.endswith(";"):
            body += ";"
        return ".statement {" + body + " white-space: pre-wrap; }"

    updated, count = re.subn(pattern, repl, html, count=1)
    if count != 1:
        raise ContentError("Die Werkseite hat keine Statement-Regel.")
    return updated


def _ensure_statement_strong(html: str) -> str:
    if re.search(r"\.statement\s+strong\s*\{", html):
        return html
    pattern = r"(\.statement\s*\{[^}]*\})"
    updated, count = re.subn(
        pattern,
        r"\1\n    .statement strong { font-weight: 600; }",
        html,
        count=1,
    )
    if count != 1:
        raise ContentError("Die Werkseite hat keine Statement-Regel.")
    return updated


_PLACE_BTN_CSS = (
    "    .btn {\n"
    "      display: inline-flex; align-items: center; justify-content: center; height: 3rem; padding: 0 1.75rem;\n"
    "      margin-top: 2.5rem; background: var(--accent); color: var(--accent-fg); border: 1px solid var(--accent);\n"
    "      font-size: .875rem; letter-spacing: .04em; text-decoration: none; cursor: pointer; font-family: var(--sans);\n"
    "    }"
)


def _ensure_place_btn(html: str) -> str:
    if re.search(r"(?m)^\s*\.btn\s*\{", html):
        return html
    pattern = r"(\.statement strong\s*\{[^}]*\}|\.statement\s*\{[^}]*\})"
    updated, count = re.subn(pattern, r"\1\n" + _PLACE_BTN_CSS, html, count=1)
    if count != 1:
        raise ContentError("Die Atelierseite hat keine Statement-Regel.")
    return updated


def _esc(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _set_meta(html: str, attr: str, key: str, value: str) -> str:
    escaped = _esc(value)
    pattern = rf'(<meta\b[^>]*\b{attr}="{re.escape(key)}"[^>]*\bcontent=")([^"]*)(")'
    return _sub_once(pattern, lambda match: match.group(1) + escaped + match.group(3), html, f"{attr}:{key}")


def _set_img(html: str, src: str, alt: str) -> str:
    pattern = r'<img\b[^>]*\bid="mainImg"[^>]*/?>'

    def repl(match):
        tag = match.group(0)
        tag = re.sub(r'\bsrc="[^"]*"', f'src="{_esc(src)}"', tag, count=1)
        tag = re.sub(r'\balt="[^"]*"', f'alt="{_esc(alt)}"', tag, count=1)
        return tag

    return _sub_once(pattern, repl, html, "mainImg")


def _set_href(html: str, element_id: str, href: str) -> str:
    pattern = rf'<a\b[^>]*\bid="{re.escape(element_id)}"[^>]*>'

    def repl(match):
        tag = match.group(0)
        updated, count = re.subn(r'\bhref="[^"]*"', f'href="{_esc(href)}"', tag, count=1)
        if count != 1:
            raise ContentError("Die Werkseite hat keinen Anfrage-Link.")
        return updated

    return _sub_once(pattern, repl, html, element_id)


def _dimensions(size: str) -> tuple[str, str]:
    numbers = re.findall(r"\d+(?:[.,]\d+)?", size or "")
    if len(numbers) >= 2:
        return numbers[0].replace(",", "."), numbers[1].replace(",", ".")
    if len(numbers) == 1:
        return numbers[0].replace(",", "."), ""
    return "", ""


def render_work_html(html: str, work: dict) -> str:
    title_de = work["title"]["de"]
    medium_de = work["medium"]["de"]
    medium_en = work["medium"]["en"]
    year = work.get("year") or ""
    size = work.get("size") or ""
    show_size = bool(size) and size != "—"
    page_title = f"{title_de} — wtho.art"
    if show_size:
        description = f"{title_de} — {medium_de}, {size}. Thorsten Weitz, wtho.art."
        og_description = f"{medium_de}, {size}"
        medium_line = f"{medium_de} · {size}"
    else:
        description = f"{title_de} — {medium_de}. Thorsten Weitz, wtho.art."
        og_description = medium_de
        medium_line = medium_de
    image = (work.get("images") or [f"{work['id']}.jpg"])[0]
    canonical = f"https://wtho.art/works/{work['id']}/"
    image_url = f"https://wtho.art/works/{work['id']}/{image}"
    width, height = _dimensions(size if show_size else "")
    payload = {
        "@context": "https://schema.org",
        "@type": "VisualArtwork",
        "name": title_de,
        "creator": {"@type": "Person", "name": "Thorsten Weitz", "url": "https://wtho.art/"},
        "artMedium": medium_en,
        "artform": "Painting",
        "dateCreated": year,
        "image": image_url,
        "url": canonical,
    }
    if width:
        payload["width"] = {"@type": "Distance", "name": f"{width} cm"}
    if height:
        payload["height"] = {"@type": "Distance", "name": f"{height} cm"}
    raw = json.dumps(payload, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    block = '<script type="application/ld+json">\n' + raw + "\n  </script>"

    html = _sub_once(r"<title>.*?</title>", lambda _m: f"<title>{_esc(page_title)}</title>", html, "title")
    html = _set_meta(html, "name", "description", description)
    html = _sub_once(
        r'(<link rel="canonical" href=")([^"]*)(")',
        lambda match: match.group(1) + canonical + match.group(3),
        html,
        "canonical",
    )
    html = _set_meta(html, "property", "og:title", page_title)
    html = _set_meta(html, "property", "og:description", og_description)
    html = _set_meta(html, "property", "og:image", image_url)
    html = _set_meta(html, "property", "og:url", canonical)
    html = _set_meta(html, "name", "twitter:title", page_title)
    html = _set_meta(html, "name", "twitter:image", image_url)
    html = _sub_once(
        r'<script type="application/ld\+json">.*?</script>',
        lambda _m: block,
        html,
        "json-ld",
    )
    html = _set_img(html, image, title_de)
    html = _replace_id_text(html, "metaYear", year)
    html = _replace_id_text(html, "title", title_de)
    html = _replace_id_text(html, "metaMedium", medium_line)
    html = _replace_id_html(html, "statement", work["statement"]["de"])
    html = _set_href(html, "inquire", f"/?work={work['id']}#kontakt")
    html = _ensure_statement_pre_wrap(html)
    html = _ensure_statement_strong(html)
    return html


def _donor_html(root: Path, work_id: str) -> str:
    own = root / "works" / work_id / "index.html"
    if own.is_file():
        return own.read_text(encoding="utf-8")
    preferred = root / "works" / "touched" / "index.html"
    if preferred.is_file():
        return preferred.read_text(encoding="utf-8")
    found = sorted((root / "works").glob("*/index.html"))
    if found:
        return found[0].read_text(encoding="utf-8")
    if FALLBACK_PAGE.is_file():
        return FALLBACK_PAGE.read_text(encoding="utf-8")
    raise ContentError("Es gibt keine Werkseite als Vorlage.")


def write_work_page(root: Path, work: dict) -> None:
    folder = work_folder(root, work["id"])
    folder.mkdir(parents=True, exist_ok=True)
    html = render_work_html(_donor_html(root, work["id"]), work)
    write_text(folder / "index.html", html)


def find_place(site: dict, place_id: str) -> dict | None:
    if place_id not in PLACE_IDS:
        return None
    for place in site.get("places") or []:
        if place.get("id") == place_id:
            return place
    return None


def place_folder(root: Path, place_id: str) -> Path:
    if place_id not in PLACE_IDS:
        raise ContentError("Diese Seite gibt es nicht.")
    root = root.resolve()
    folder = (root / "images" / place_id).resolve()
    images_dir = (root / "images").resolve()
    if folder.parent != images_dir:
        raise ContentError("Diese Seite gibt es nicht.")
    return folder


def apply_place_fields(place: dict, form) -> dict:
    title_de = form.get("title_de", "").strip()
    title_en = form.get("title_en", "").strip()
    if not title_de or not title_en:
        raise ContentError("Titel auf Deutsch und Englisch eintragen.")
    place.setdefault("title", {})
    place.setdefault("text", {})
    place["title"]["de"] = title_de
    place["title"]["en"] = title_en
    place["text"]["de"] = form.get("text_de", "").strip()
    place["text"]["en"] = form.get("text_en", "").strip()
    return place


def render_place_html(html: str, place: dict) -> str:
    title_de = place["title"]["de"]
    text_de = (place.get("text") or {}).get("de") or ""
    page_title = f"{title_de} — wtho.art"
    description = " ".join((_strip_inline(text_de) or title_de).split())
    image = (place.get("images") or [f"{place['id']}.jpg"])[0]
    canonical = f"https://wtho.art/images/{place['id']}/"
    image_url = f"https://wtho.art/images/{place['id']}/{image}"
    payload = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title_de,
        "description": description,
        "url": canonical,
        "image": image_url,
        "isPartOf": {"@type": "WebSite", "name": "wtho.art", "url": "https://wtho.art/"},
    }
    raw = json.dumps(payload, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    block = '<script type="application/ld+json">\n' + raw + "\n  </script>"
    html = _sub_once(r"<title>.*?</title>", lambda _m: f"<title>{_esc(page_title)}</title>", html, "title")
    html = _set_meta(html, "name", "description", description)
    html = _sub_once(
        r'(<link rel="canonical" href=")([^"]*)(")',
        lambda match: match.group(1) + canonical + match.group(3),
        html,
        "canonical",
    )
    html = _set_meta(html, "property", "og:title", page_title)
    html = _set_meta(html, "property", "og:description", description)
    html = _set_meta(html, "property", "og:image", image_url)
    html = _set_meta(html, "property", "og:url", canonical)
    html = _set_meta(html, "name", "twitter:title", page_title)
    html = _set_meta(html, "name", "twitter:image", image_url)
    html = _sub_once(
        r'<script type="application/ld\+json">.*?</script>',
        lambda _m: block,
        html,
        "json-ld",
    )
    html = _set_img(html, image, title_de)
    html = _replace_id_text(html, "title", title_de)
    html = _replace_id_html(html, "statement", text_de)
    if re.search(r'\bid="inquireVisit"', html):
        html = _set_href(html, "inquireVisit", "/?visit=atelier#kontakt")
        html = _replace_id_text(html, "inquireVisit", "Termin anfragen")
        html = _ensure_place_btn(html)
    html = _ensure_statement_strong(html)
    return html


def _place_donor(root: Path, place_id: str) -> str:
    own = root / "images" / place_id / "index.html"
    if own.is_file():
        return own.read_text(encoding="utf-8")
    if FALLBACK_PLACE.is_file():
        return FALLBACK_PLACE.read_text(encoding="utf-8")
    raise ContentError("Es gibt keine Vorlage für die Bildseite.")


def write_place_page(root: Path, place: dict) -> None:
    folder = place_folder(root, place["id"])
    folder.mkdir(parents=True, exist_ok=True)
    html = render_place_html(_place_donor(root, place["id"]), place)
    write_text(folder / "index.html", html)


def upsert_place(root: Path, place: dict) -> None:
    if place.get("id") not in PLACE_IDS:
        raise ContentError("Diese Seite gibt es nicht.")
    site = load_site(root)
    places = list(site.get("places") or [])
    for index, item in enumerate(places):
        if item.get("id") == place["id"]:
            places[index] = place
            break
    else:
        raise ContentError("Diese Seite gibt es nicht.")
    site["places"] = places
    save_site(root, site)
    write_place_page(root, place)
    works_path = root / "data" / "works.json"
    works = load_json(works_path) if works_path.is_file() else []
    rebuild_sitemap(root, works)
    rebuild_llms(root, works, site)


def sync_place_images(root: Path, place: dict) -> None:
    folder = place_folder(root, place["id"])
    folder.mkdir(parents=True, exist_ok=True)
    place["images"] = normalize_image_names(folder, place["id"], list(place.get("images") or []))
    prune_extra_images(folder, place["images"])


def add_place_jpeg(root: Path, place: dict, jpeg: bytes) -> None:
    if len(place.get("images") or []) >= MAX_IMAGES:
        raise ContentError("Höchstens 12 Bilder pro Seite.")
    folder = place_folder(root, place["id"])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"upload-{secrets.token_hex(4)}.jpg"
    write_bytes(folder / name, jpeg)
    place.setdefault("images", []).append(name)
    sync_place_images(root, place)
    upsert_place(root, place)


def remove_place_image(root: Path, place: dict, name: str) -> None:
    safe_image_name(name)
    images = list(place.get("images") or [])
    if name not in images:
        raise ContentError("Das Bild gehört nicht zu dieser Seite.")
    if len(images) <= 1:
        raise ContentError("Das letzte Bild bleibt, weil die Startseite es zeigt.")
    images.remove(name)
    place["images"] = images
    path = place_folder(root, place["id"]) / name
    if path.is_file():
        path.unlink()
    sync_place_images(root, place)
    upsert_place(root, place)


def reorder_place_images(root: Path, place: dict, names: list[str]) -> None:
    current = list(place.get("images") or [])
    if sorted(names) != sorted(current) or len(names) != len(current):
        raise ContentError("Die Bilderliste ist unvollständig.")
    for name in names:
        safe_image_name(name)
    place["images"] = names
    sync_place_images(root, place)
    upsert_place(root, place)


def _place_urls(root: Path) -> list[str]:
    path = root / "data" / "site.json"
    if not path.is_file():
        return []
    urls = []
    for place in load_json(path).get("places") or []:
        place_id = place.get("id") or ""
        if place_id in PLACE_IDS:
            urls.append(f"https://wtho.art/images/{place_id}/")
    return urls


def rebuild_sitemap(root: Path, works: list) -> None:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    urls = (
        ["https://wtho.art/"]
        + [f"https://wtho.art/works/{work['id']}/" for work in works]
        + _place_urls(root)
        + _commissions_urls(root)
    )
    for index, loc in enumerate(urls):
        if index == 0:
            freq, priority = "weekly", "1.0"
        elif "/images/" in loc:
            freq, priority = "monthly", "0.6"
        else:
            freq, priority = "monthly", "0.8"
        lines.append("  <url>")
        lines.append(f"    <loc>{loc}</loc>")
        lines.append(f"    <changefreq>{freq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    write_text(root / "sitemap.xml", "\n".join(lines) + "\n")


_PLACE_LINE = re.compile(r"(?m)^- \[.*?\]\(https://wtho\.art/images/[a-z0-9-]+/\):.*\n?")


def _place_llms_lines(site: dict | None) -> str:
    if not site:
        return ""
    lines = []
    for place in site.get("places") or []:
        place_id = place.get("id") or ""
        if place_id not in PLACE_IDS:
            continue
        title = (place.get("title") or {}).get("en") or (place.get("title") or {}).get("de") or place_id
        text = " ".join(_strip_inline((place.get("text") or {}).get("en") or "").split())
        lines.append(f"- [{title}](https://wtho.art/images/{place_id}/): {text}")
    return "\n".join(lines)


def rebuild_llms(root: Path, works: list, site: dict | None = None) -> None:
    path = root / "llms.txt"
    text = path.read_text(encoding="utf-8") if path.is_file() else "# wtho.art — Thorsten Weitz\n"
    if site:
        email = (site.get("contactEmail") or "").strip()
        instagram = (site.get("instagram") or "").strip()
        if email:
            text = re.sub(r"(?m)^Email:.*$", f"Email: {email}", text, count=1)
        if instagram:
            text = re.sub(r"(?m)^Instagram:.*$", f"Instagram: {instagram}", text, count=1)
    text = _PLACE_LINE.sub("", text)
    marker = "\n## Works\n"
    head = text.split(marker, 1)[0].rstrip() if marker in text else text.rstrip()
    extra = "\n".join(line for line in (_place_llms_lines(site), _commissions_llms_line(site)) if line)
    if extra:
        head = head + "\n" + extra
    lines = [head, "", "## Works"]
    for work in works:
        title = work["title"].get("en") or work["title"].get("de") or work["id"]
        medium = (work.get("medium") or {}).get("en") or ""
        size = work.get("size") or ""
        if size == "—":
            size = ""
        year = work.get("year") or ""
        detail = ", ".join(bit for bit in (medium, size, year) if bit)
        lines.append(f"- [{title}](https://wtho.art/works/{work['id']}/): {detail}")
    write_text(path, "\n".join(lines) + "\n")


def commissions_view(site: dict) -> dict:
    block = site.get("commissions") if isinstance(site.get("commissions"), dict) else {}
    title = block.get("title") if isinstance(block.get("title"), dict) else {}
    cities = block.get("cities") if isinstance(block.get("cities"), list) else []
    return {
        "title": {
            "de": (title.get("de") or "Aufträge & Residenzen").strip() or "Aufträge & Residenzen",
            "en": (title.get("en") or "Commissions & Residencies").strip() or "Commissions & Residencies",
        },
        "cities": [city for city in cities if isinstance(city, dict) and city.get("id")],
    }


def _commissions_description(page: dict) -> str:
    parts = []
    for city in page["cities"]:
        text = " ".join(_strip_inline((city.get("text") or {}).get("de") or "").split())
        if text:
            parts.append(text)
    body = " ".join(parts) or page["title"]["de"]
    if len(body) > 300:
        body = body[:299].rstrip() + "…"
    return body


def _commissions_image(page: dict) -> str:
    for city in page["cities"]:
        images = [name for name in (city.get("images") or []) if isinstance(name, str) and name]
        if images:
            return f"https://wtho.art/images/commissions/{city['id']}/{images[0]}"
    return "https://wtho.art/og.jpg"


def _city_markup(city: dict) -> str:
    city_id = str(city["id"])
    title = (city.get("title") or {}).get("de") or city_id
    text = (city.get("text") or {}).get("de") or ""
    images = [name for name in (city.get("images") or []) if isinstance(name, str) and name]
    heading = f"<h2>{_esc(title)}</h2>"
    statement = f'<p class="statement">{_format_inline(text)}</p>'
    if not images:
        return f'<section class="city city-text" id="{_esc(city_id)}">{heading}{statement}</section>'
    buttons = []
    for index, name in enumerate(images):
        src = _esc(f"{city_id}/{name}")
        selected = ' class="on"' if index == 0 else ""
        buttons.append(f'<button type="button"{selected}><img src="{src}" alt="" /></button>')
    thumbs_class = "thumbs show" if len(images) > 1 else "thumbs"
    gallery = (
        "<div>"
        f'<div class="gallery-main" tabindex="0"><img src="{_esc(city_id + "/" + images[0])}" alt="{_esc(title)}" /></div>'
        f'<div class="{thumbs_class}">{"".join(buttons) if len(images) > 1 else ""}</div>'
        "</div>"
    )
    return f'<section class="layout city" id="{_esc(city_id)}">{gallery}<div>{heading}{statement}</div></section>'


def _cities_markup(cities: list) -> str:
    if not cities:
        return '<p class="statement" id="empty">Noch keine Stadt.</p>'
    return "".join(_city_markup(city) for city in cities)


def _replace_cities(html: str, inner: str) -> str:
    pattern = r"<!-- CITIES:START -->.*?<!-- CITIES:END -->"
    block = "<!-- CITIES:START -->" + inner + "<!-- CITIES:END -->"
    return _sub_once(pattern, lambda _match: block, html, "cities")


def render_commissions_html(html: str, page: dict) -> str:
    title_de = page["title"]["de"]
    page_title = f"{title_de} — wtho.art"
    description = _commissions_description(page)
    image_url = _commissions_image(page)
    payload = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title_de,
        "description": description,
        "url": COMMISSIONS_URL,
        "image": image_url,
        "isPartOf": {"@type": "WebSite", "name": "wtho.art", "url": "https://wtho.art/"},
    }
    raw = json.dumps(payload, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    block = '<script type="application/ld+json">\n' + raw + "\n  </script>"
    html = _sub_once(r"<title>.*?</title>", lambda _m: f"<title>{_esc(page_title)}</title>", html, "title")
    html = _set_meta(html, "name", "description", description)
    html = _sub_once(
        r'(<link rel="canonical" href=")([^"]*)(")',
        lambda match: match.group(1) + COMMISSIONS_URL + match.group(3),
        html,
        "canonical",
    )
    html = _set_meta(html, "property", "og:title", page_title)
    html = _set_meta(html, "property", "og:description", description)
    html = _set_meta(html, "property", "og:image", image_url)
    html = _set_meta(html, "property", "og:url", COMMISSIONS_URL)
    html = _set_meta(html, "name", "twitter:title", page_title)
    html = _set_meta(html, "name", "twitter:image", image_url)
    html = _sub_once(
        r'<script type="application/ld\+json">.*?</script>',
        lambda _m: block,
        html,
        "json-ld",
    )
    html = _replace_id_text(html, "title", title_de)
    html = _replace_cities(html, _cities_markup(page["cities"]))
    html = _ensure_statement_strong(html)
    return html


def write_commissions_page(root: Path, site: dict) -> None:
    if not FALLBACK_COMMISSIONS.is_file():
        raise ContentError("Es gibt keine Vorlage für die Auftragsseite.")
    root = root.resolve()
    folder = (root / "images" / "commissions").resolve()
    if folder.parent != (root / "images").resolve():
        raise ContentError("Die Auftragsseite liegt außerhalb der Bilder.")
    folder.mkdir(parents=True, exist_ok=True)
    html = render_commissions_html(
        FALLBACK_COMMISSIONS.read_text(encoding="utf-8"),
        commissions_view(site),
    )
    write_text(folder / "index.html", html)


def save_commissions(root: Path, site: dict) -> None:
    save_site(root, site)
    write_commissions_page(root, site)
    works_path = root / "data" / "works.json"
    works = load_json(works_path) if works_path.is_file() else []
    rebuild_sitemap(root, works)
    rebuild_llms(root, works, site)


def _commissions_urls(root: Path) -> list[str]:
    path = root / "data" / "site.json"
    if not path.is_file():
        return []
    site = load_json(path)
    if isinstance(site.get("commissions"), dict):
        return [COMMISSIONS_URL]
    return []


def _commissions_llms_line(site: dict | None) -> str:
    if not site or not isinstance(site.get("commissions"), dict):
        return ""
    view = commissions_view(site)
    title = view["title"]["en"] or view["title"]["de"]
    bits = []
    for city in view["cities"]:
        name = (city.get("title") or {}).get("en") or (city.get("title") or {}).get("de") or city.get("id") or ""
        text = " ".join(_strip_inline((city.get("text") or {}).get("en") or "").split())
        if name and text:
            bits.append(f"{name}: {text}")
        elif name:
            bits.append(str(name))
    line = f"- [{title}]({COMMISSIONS_URL}):"
    body = " ".join(bits)
    if body:
        line += " " + body
    return line


def find_city(site: dict, city_id: str) -> dict | None:
    if not ID_RE.fullmatch(city_id or ""):
        return None
    for city in commissions_view(site)["cities"]:
        if city.get("id") == city_id:
            return city
    return None


def city_folder(root: Path, city_id: str) -> Path:
    if not ID_RE.fullmatch(city_id or ""):
        raise ContentError("Die Stadt-ID ist ungültig.")
    root = root.resolve()
    folder = (root / "images" / "commissions" / city_id).resolve()
    parent = (root / "images" / "commissions").resolve()
    if folder.parent != parent:
        raise ContentError("Die Stadt-ID ist ungültig.")
    return folder


def unique_city_id(cities: list, slug: str) -> str:
    taken = {city.get("id") for city in cities} | set(RESERVED_CITY_IDS)
    if slug not in taken:
        return slug
    number = 2
    while f"{slug}-{number}" in taken:
        number += 1
    return f"{slug}-{number}"


def apply_commissions_title(site: dict, form) -> None:
    title_de = form.get("title_de", "").strip()
    title_en = form.get("title_en", "").strip()
    if not title_de or not title_en:
        raise ContentError("Titel auf Deutsch und Englisch eintragen.")
    block = site.get("commissions")
    if not isinstance(block, dict):
        block = {"cities": []}
        site["commissions"] = block
    block["title"] = {"de": title_de, "en": title_en}
    block.setdefault("cities", [])


def apply_city_fields(city: dict, form) -> dict:
    title_de = form.get("title_de", "").strip()
    title_en = form.get("title_en", "").strip()
    if not title_de or not title_en:
        raise ContentError("Titel auf Deutsch und Englisch eintragen.")
    city.setdefault("title", {})
    city.setdefault("text", {})
    city["title"]["de"] = title_de
    city["title"]["en"] = title_en
    city["text"]["de"] = form.get("text_de", "").strip()
    city["text"]["en"] = form.get("text_en", "").strip()
    return city


def add_city(root: Path, form) -> dict:
    title_de = form.get("title_de", "").strip()
    title_en = form.get("title_en", "").strip()
    if not title_de or not title_en:
        raise ContentError("Titel auf Deutsch und Englisch eintragen.")
    site = load_site(root)
    block = site.get("commissions")
    if not isinstance(block, dict):
        block = {
            "title": {"de": "Aufträge & Residenzen", "en": "Commissions & Residencies"},
            "cities": [],
        }
        site["commissions"] = block
    block.setdefault("title", {"de": "Aufträge & Residenzen", "en": "Commissions & Residencies"})
    cities = [city for city in (block.get("cities") or []) if isinstance(city, dict)]
    city = {
        "id": unique_city_id(cities, slugify(title_en)),
        "title": {"de": title_de, "en": title_en},
        "text": {
            "de": form.get("text_de", "").strip(),
            "en": form.get("text_en", "").strip(),
        },
        "images": [],
    }
    cities.append(city)
    block["cities"] = cities
    save_commissions(root, site)
    return city


def upsert_city(root: Path, city: dict) -> None:
    city_id = city.get("id") or ""
    if not ID_RE.fullmatch(city_id):
        raise ContentError("Die Stadt-ID ist ungültig.")
    site = load_site(root)
    block = site.get("commissions")
    if not isinstance(block, dict):
        raise ContentError("Diese Stadt gibt es nicht.")
    cities = list(block.get("cities") or [])
    for index, item in enumerate(cities):
        if isinstance(item, dict) and item.get("id") == city_id:
            cities[index] = city
            break
    else:
        raise ContentError("Diese Stadt gibt es nicht.")
    block["cities"] = cities
    save_commissions(root, site)


def reorder_cities(root: Path, ids: list[str]) -> None:
    site = load_site(root)
    block = site.get("commissions")
    if not isinstance(block, dict):
        raise ContentError("Die Städteliste ist unvollständig.")
    cities = [city for city in (block.get("cities") or []) if isinstance(city, dict)]
    current = [city.get("id") for city in cities]
    if sorted(ids) != sorted(current) or len(ids) != len(current):
        raise ContentError("Die Städteliste ist unvollständig.")
    by_id = {city["id"]: city for city in cities}
    block["cities"] = [by_id[city_id] for city_id in ids]
    save_commissions(root, site)


def delete_city(root: Path, city_id: str) -> None:
    site = load_site(root)
    block = site.get("commissions")
    if not isinstance(block, dict):
        raise ContentError("Diese Stadt gibt es nicht.")
    cities = list(block.get("cities") or [])
    kept = [city for city in cities if not (isinstance(city, dict) and city.get("id") == city_id)]
    if len(kept) == len(cities):
        raise ContentError("Diese Stadt gibt es nicht.")
    block["cities"] = kept
    folder = city_folder(root, city_id)
    if folder.is_dir():
        shutil.rmtree(folder)
    save_commissions(root, site)


def sync_city_images(root: Path, city: dict) -> None:
    folder = city_folder(root, city["id"])
    folder.mkdir(parents=True, exist_ok=True)
    city["images"] = normalize_image_names(folder, city["id"], list(city.get("images") or []))
    prune_extra_images(folder, city["images"])


def add_city_jpeg(root: Path, city: dict, jpeg: bytes) -> None:
    if len(city.get("images") or []) >= MAX_IMAGES:
        raise ContentError("Höchstens 12 Bilder pro Stadt.")
    folder = city_folder(root, city["id"])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"upload-{secrets.token_hex(4)}.jpg"
    write_bytes(folder / name, jpeg)
    city.setdefault("images", []).append(name)
    sync_city_images(root, city)
    upsert_city(root, city)


def remove_city_image(root: Path, city: dict, name: str) -> None:
    safe_image_name(name)
    images = list(city.get("images") or [])
    if name not in images:
        raise ContentError("Das Bild gehört nicht zu dieser Stadt.")
    images.remove(name)
    city["images"] = images
    path = city_folder(root, city["id"]) / name
    if path.is_file():
        path.unlink()
    sync_city_images(root, city)
    upsert_city(root, city)


def reorder_city_images(root: Path, city: dict, names: list[str]) -> None:
    current = list(city.get("images") or [])
    if sorted(names) != sorted(current) or len(names) != len(current):
        raise ContentError("Die Bilderliste ist unvollständig.")
    for name in names:
        safe_image_name(name)
    city["images"] = names
    sync_city_images(root, city)
    upsert_city(root, city)


def copy_groups(site: dict) -> list[dict]:
    german = site["copy"]["de"]
    english = site["copy"]["en"]
    used: set[str] = set()
    groups = []
    for title, keys in COPY_GROUPS:
        fields = []
        for key, label, long in keys:
            if key not in german and key not in english:
                continue
            fields.append(
                {
                    "key": key,
                    "label": label,
                    "long": long,
                    "de": german.get(key, ""),
                    "en": english.get(key, ""),
                }
            )
            used.add(key)
        if fields:
            groups.append({"title": title, "fields": fields})
    extra = []
    for key in list(german) + [key for key in english if key not in german]:
        if key in used:
            continue
        used.add(key)
        extra.append(
            {
                "key": key,
                "label": key,
                "long": True,
                "de": german.get(key, ""),
                "en": english.get(key, ""),
            }
        )
    if extra:
        groups.append({"title": "Weitere Texte", "fields": extra})
    return groups


def apply_copy(site: dict, form) -> None:
    german = site["copy"]["de"]
    english = site["copy"]["en"]
    keys = list(dict.fromkeys([*german.keys(), *english.keys()]))
    for key in keys:
        de_name = f"de__{key}"
        en_name = f"en__{key}"
        if de_name in form:
            german[key] = form.get(de_name, "").strip()
        if en_name in form:
            english[key] = form.get(en_name, "").strip()
    email = form.get("contactEmail", "").strip()
    instagram = form.get("instagram", "").strip()
    if "@" not in email or " " in email:
        raise ContentError("Die Kontakt-Adresse braucht ein @.")
    if not instagram.startswith("https://"):
        raise ContentError("Instagram muss mit https:// beginnen.")
    site["contactEmail"] = email
    site["instagram"] = instagram
    if any(key in form for key in DEFAULT_COLORS):
        colors = {}
        for key in DEFAULT_COLORS:
            value = form.get(key, "").strip()
            if not _HEX.fullmatch(value):
                raise ContentError("Jede Farbe braucht sechs Hex-Zeichen, zum Beispiel #b54432.")
            colors[key] = value.lower()
        site["colors"] = colors


def _rows(form, prefix: str) -> list[dict]:
    years = form.getlist(f"{prefix}_year")
    german = form.getlist(f"{prefix}_de")
    english = form.getlist(f"{prefix}_en")
    rows = []
    for index, (year, de_text, en_text) in enumerate(zip(years, german, english)):
        if form.get(f"{prefix}_drop_{index}"):
            continue
        year, de_text, en_text = year.strip(), de_text.strip(), en_text.strip()
        if not year and not de_text and not en_text:
            continue
        if not year:
            label = "Ausstellung" if prefix == "ex" else "Werdegang"
            raise ContentError(f"Jede {label}-Zeile braucht ein Jahr.")
        rows.append({"year": year, "de": de_text, "en": en_text})
    return rows


def apply_lists(site: dict, form) -> None:
    site["exhibits"] = _rows(form, "ex")
    site["path"] = _rows(form, "path")


SEO_FIELDS = (
    "title",
    "description",
    "keywords",
    "author",
    "robots",
    "ogTitle",
    "ogDescription",
    "jobTitle",
    "personDescription",
    "addressLocality",
)
ROBOTS_CHOICES = ("index, follow", "noindex, nofollow")
SEO_LIMITS = {
    "title": 180,
    "description": 400,
    "keywords": 400,
    "author": 80,
    "robots": 40,
    "ogTitle": 180,
    "ogDescription": 400,
    "jobTitle": 80,
    "personDescription": 400,
    "addressLocality": 80,
}
LLMS_FIELDS = ("heading", "summary", "preferredName", "studio", "homepage", "instagramBlurb")
SITEMAP_LINE = "Sitemap: https://wtho.art/sitemap.xml"
OG_IMAGE_URL = "https://wtho.art/og.jpg"
MAX_ROBOTS_CHARS = 4000


def seo_view(site: dict) -> dict:
    raw = site.get("seo") if isinstance(site.get("seo"), dict) else {}
    view = {key: str(raw.get(key) or "").strip() for key in SEO_FIELDS}
    if view["robots"] not in ROBOTS_CHOICES:
        view["robots"] = "index, follow"
    return view


def apply_seo(site: dict, form) -> None:
    seo = {}
    for key in SEO_FIELDS:
        value = form.get(key, "")
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            raise ContentError("Alle SEO-Felder ausfüllen.")
        if "\n" in value or "\r" in value:
            raise ContentError("Die SEO-Felder bleiben einzeilig.")
        if len(value) > SEO_LIMITS[key]:
            raise ContentError("Ein SEO-Feld ist zu lang.")
        seo[key] = value
    if seo["robots"] not in ROBOTS_CHOICES:
        raise ContentError("Robots ist ungültig.")
    site["seo"] = seo


def work_search_blurb(work: dict) -> str:
    title = (work.get("title") or {}).get("de") or work.get("id") or ""
    medium = (work.get("medium") or {}).get("de") or ""
    size = work.get("size") or ""
    if size and size != "—":
        return f"{title} — {medium}, {size}. Thorsten Weitz, wtho.art."
    return f"{title} — {medium}. Thorsten Weitz, wtho.art."


def _brief(text: str, limit: int = 180) -> str:
    flat = " ".join((text or "").split())
    if len(flat) <= limit:
        return flat
    return flat[: limit - 1].rstrip() + "…"


def seo_rows(site: dict, works: list) -> list[dict]:
    seo = seo_view(site) if isinstance(site.get("seo"), dict) else {"title": "", "description": ""}
    rows = [
        {
            "kind": "home",
            "id": "",
            "label": "Startseite",
            "title": seo.get("title", ""),
            "description": _brief(seo.get("description", ""), 240),
        }
    ]
    for work in works:
        title = (work.get("title") or {}).get("de") or work.get("id") or ""
        rows.append(
            {
                "kind": "work",
                "id": work.get("id") or "",
                "label": title,
                "title": f"{title} — wtho.art",
                "description": work_search_blurb(work),
            }
        )
    for place in site.get("places") or []:
        if place.get("id") not in PLACE_IDS:
            continue
        title = (place.get("title") or {}).get("de") or place["id"]
        text = " ".join(_strip_inline((place.get("text") or {}).get("de") or "").split())
        rows.append(
            {
                "kind": "place",
                "id": place["id"],
                "label": title,
                "title": f"{title} — wtho.art",
                "description": _brief(text),
            }
        )
    if isinstance(site.get("commissions"), dict):
        page = commissions_view(site)
        rows.append(
            {
                "kind": "cities",
                "id": "",
                "label": page["title"]["de"],
                "title": page["title"]["de"],
                "description": _brief(_commissions_description(page)),
            }
        )
        for city in page["cities"]:
            title = (city.get("title") or {}).get("de") or city["id"]
            text = " ".join(_strip_inline((city.get("text") or {}).get("de") or "").split())
            rows.append(
                {
                    "kind": "city",
                    "id": city["id"],
                    "label": title,
                    "title": title,
                    "description": _brief(text),
                }
            )
    return rows


def sitemap_locs(root: Path) -> list[str]:
    path = root / "sitemap.xml"
    if not path.is_file():
        return []
    return re.findall(r"<loc>(.*?)</loc>", path.read_text(encoding="utf-8"))


def _homepage_person(html: str) -> tuple[dict, re.Match]:
    match = re.search(r'<script type="application/ld\+json">.*?</script>', html, flags=re.S)
    if not match:
        raise ContentError("Die Startseite hat kein JSON-LD.")
    raw = match.group(0)
    body = raw.split(">", 1)[1].rsplit("</script>", 1)[0]
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ContentError("Das JSON-LD der Startseite ist ungültig.") from exc
    person = next((node for node in data.get("@graph") or [] if node.get("@type") == "Person"), None)
    if person is None:
        raise ContentError("Die Startseite hat keine Person im JSON-LD.")
    return data, match


def _write_jsonld(html: str, match: re.Match, data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    block = '<script type="application/ld+json">\n' + raw + "\n  </script>"
    return html[: match.start()] + block + html[match.end() :]


def _apply_identity(person: dict, site: dict) -> None:
    email = (site.get("contactEmail") or "").strip()
    instagram = (site.get("instagram") or "").strip()
    if email:
        person["email"] = f"mailto:{email}"
    if instagram:
        person["sameAs"] = [instagram]


def patch_homepage_seo(html: str, site: dict) -> str:
    seo = seo_view(site)
    if not seo["title"]:
        raise ContentError("Alle SEO-Felder ausfüllen.")
    html = _sub_once(r"<title>.*?</title>", lambda _m: f"<title>{_esc(seo['title'])}</title>", html, "title")
    html = _set_meta(html, "name", "description", seo["description"])
    html = _set_meta(html, "name", "keywords", seo["keywords"])
    html = _set_meta(html, "name", "author", seo["author"])
    html = _set_meta(html, "name", "robots", seo["robots"])
    html = _set_meta(html, "property", "og:title", seo["ogTitle"])
    html = _set_meta(html, "property", "og:description", seo["ogDescription"])
    html = _set_meta(html, "property", "og:image", OG_IMAGE_URL)
    html = _set_meta(html, "name", "twitter:title", seo["ogTitle"])
    html = _set_meta(html, "name", "twitter:description", seo["ogDescription"])
    html = _set_meta(html, "name", "twitter:image", OG_IMAGE_URL)
    data, match = _homepage_person(html)
    person = next(node for node in data["@graph"] if node.get("@type") == "Person")
    person["jobTitle"] = seo["jobTitle"]
    person["description"] = seo["personDescription"]
    address = person.setdefault("address", {"@type": "PostalAddress", "addressCountry": "DE"})
    address["addressLocality"] = seo["addressLocality"]
    address.setdefault("addressCountry", "DE")
    _apply_identity(person, site)
    return _write_jsonld(html, match, data)


def write_homepage_seo(root: Path, site: dict) -> None:
    path = root / "index.html"
    if not path.is_file():
        raise ContentError("Die Startseite fehlt.")
    write_text(path, patch_homepage_seo(path.read_text(encoding="utf-8"), site))


def sync_homepage_identity(root: Path, site: dict) -> None:
    path = root / "index.html"
    if not path.is_file():
        return
    html = path.read_text(encoding="utf-8")
    if isinstance(site.get("seo"), dict) and str(site["seo"].get("title") or "").strip():
        write_text(path, patch_homepage_seo(html, site))
        return
    data, match = _homepage_person(html)
    person = next(node for node in data["@graph"] if node.get("@type") == "Person")
    _apply_identity(person, site)
    write_text(path, _write_jsonld(html, match, data))


def save_og_jpeg(root: Path, jpeg: bytes) -> None:
    write_bytes(root / "og.jpg", jpeg)


def save_robots(root: Path, text: str) -> str:
    if not isinstance(text, str) or "\x00" in text or "<" in text or ">" in text:
        raise ContentError("robots.txt bleibt reiner Text.")
    lines = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line.strip().lower().startswith("sitemap:"):
            continue
        lines.append(line.rstrip())
    while lines and not lines[-1].strip():
        lines.pop()
    body = "\n".join(lines).strip()
    if len(body) > MAX_ROBOTS_CHARS:
        raise ContentError("robots.txt ist zu lang.")
    result = (body + "\n\n" if body else "") + SITEMAP_LINE + "\n"
    write_text(root / "robots.txt", result)
    return result


def read_llms_fields(text: str) -> dict:
    fields = {key: "" for key in LLMS_FIELDS}
    for line in text.splitlines():
        if not fields["heading"] and line.startswith("# ") and not line.startswith("## "):
            fields["heading"] = line[2:].strip()
        elif not fields["summary"] and line.startswith("> "):
            fields["summary"] = line[2:].strip()
        elif not fields["preferredName"] and line.startswith("Preferred name:"):
            fields["preferredName"] = line.split(":", 1)[1].strip()
        elif not fields["studio"] and line.startswith("Studio:"):
            fields["studio"] = line.split(":", 1)[1].strip()
        elif not fields["homepage"] and line.startswith("- [Homepage]("):
            fields["homepage"] = line.split("):", 1)[1].strip() if "):" in line else ""
        elif not fields["instagramBlurb"] and line.startswith("- [Instagram]("):
            fields["instagramBlurb"] = line.split("):", 1)[1].strip() if "):" in line else ""
    return fields


def llms_locked(text: str) -> str:
    kept = []
    in_works = False
    for line in text.splitlines():
        if line.startswith("## Works"):
            in_works = True
        if in_works or ("/images/" in line and line.startswith("- [")):
            kept.append(line)
    return "\n".join(kept).strip()


def apply_llms_fields(text: str, form, site: dict) -> str:
    fields = {}
    for key in LLMS_FIELDS:
        value = form.get(key, "")
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            raise ContentError("Alle llms.txt-Felder ausfüllen.")
        if "## Works" in value:
            raise ContentError("„## Works“ ist für die Werkliste reserviert.")
        if "\n" in value or "\r" in value:
            raise ContentError("Diese Zeilen bleiben einzeilig.")
        fields[key] = value
    instagram = (site.get("instagram") or "").strip()
    if not instagram.startswith("https://"):
        raise ContentError("Instagram muss mit https:// beginnen.")
    lines = text.splitlines()
    replaced = {key: False for key in LLMS_FIELDS}
    for index, line in enumerate(lines):
        if not replaced["heading"] and line.startswith("# ") and not line.startswith("## "):
            lines[index] = "# " + fields["heading"]
            replaced["heading"] = True
        elif not replaced["summary"] and line.startswith("> "):
            lines[index] = "> " + fields["summary"]
            replaced["summary"] = True
        elif not replaced["preferredName"] and line.startswith("Preferred name:"):
            lines[index] = "Preferred name: " + fields["preferredName"]
            replaced["preferredName"] = True
        elif not replaced["studio"] and line.startswith("Studio:"):
            lines[index] = "Studio: " + fields["studio"]
            replaced["studio"] = True
        elif not replaced["homepage"] and line.startswith("- [Homepage]("):
            lines[index] = "- [Homepage](https://wtho.art/): " + fields["homepage"]
            replaced["homepage"] = True
        elif not replaced["instagramBlurb"] and line.startswith("- [Instagram]("):
            lines[index] = f"- [Instagram]({instagram}): " + fields["instagramBlurb"]
            replaced["instagramBlurb"] = True
    if not all(replaced.values()):
        raise ContentError("llms.txt hat nicht die erwarteten Zeilen.")
    return "\n".join(lines) + "\n"


def save_llms_fields(root: Path, form, site: dict) -> None:
    path = root / "llms.txt"
    current = path.read_text(encoding="utf-8") if path.is_file() else ""
    write_text(path, apply_llms_fields(current, form, site))

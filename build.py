"""Build the LEAP website into _site/.   Usage: python build.py

Needs Python 3.11+ and nothing else. Edit the files in content/, not _site/.
"""
import re
import shutil
import tomllib
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent
CONTENT, STATIC, OUT = ROOT / "content", ROOT / "static", ROOT / "_site"

PAGES = [  # (file name, menu label); the menu follows this order
    ("index", "Home"),
    ("research", "Research"),
    ("people", "People"),
    ("publications", "Publications"),
    ("photos", "Photos"),
    ("opportunities", "Opportunities"),
    ("values", "Values"),
]
AUTHOR_KEY = '<p class="key"><span class="lab">Underlined</span> authors are LEAP members. § marks co-first authors.</p>'
GALLERY = """<p class="gallery-buttons" hidden><button type="button">Previous</button> <button type="button">Next</button></p>
<div class="photos" role="region" aria-label="Photo gallery, scrolls sideways" tabindex="0">
{{photos}}
</div>
<script>
const row = document.querySelector(".photos"), photos = [...row.children];
const bar = document.querySelector(".gallery-buttons"), [previous, next] = bar.children;
let target = null, timer;  // target: the photo a click is still scrolling to
const offset = i => photos[i].offsetLeft - photos[0].offsetLeft;
const current = () => photos.findLastIndex((_, i) => offset(i) <= row.scrollLeft + 5);
const update = () => {
  previous.disabled = row.scrollLeft < 5;
  next.disabled = row.scrollLeft > row.scrollWidth - row.clientWidth - 5;
};
const go = step => {
  target = Math.min(Math.max((target ?? current()) + step, 0), photos.length - 1);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  row.scrollTo({left: offset(target), behavior: calm ? "auto" : "smooth"});
};
previous.onclick = () => go(row.scrollLeft > offset(target ?? current()) + 5 && target === null ? 0 : -1);
next.onclick = () => go(1);
row.onscroll = () => { update(); clearTimeout(timer); timer = setTimeout(() => target = null, 150); };
addEventListener("load", update);
addEventListener("resize", update);
bar.hidden = false;
update();
</script>"""
GROUPS = [("current", "Current members"), ("affiliate", "Affiliates"), ("alumni", "Alumni")]


def load(name):
    with open(CONTENT / f"{name}.toml", "rb") as f:
        return tomllib.load(f)


def check_image(folder, name):
    if not (STATIC / folder / name).exists():
        raise SystemExit(f"Missing image: static/{folder}/{name}")
    return f"{folder}/{escape(name)}"


def link_url(person, value):
    """A web address is used as is; anything else is a file in static/files/."""
    if value.startswith(("https://", "http://", "mailto:")):
        return value
    if not (STATIC / "files" / value).is_file():
        raise SystemExit(f"{person}: no file static/files/{value} (a web address must start with https://)")
    return f"files/{quote(value)}"


def person_html(p):
    photo = '<div class="nophoto"></div>'
    if p.get("photo"):
        photo = f'<img src="{check_image("people", p["photo"])}" alt="" width="120" height="120" loading="lazy">'
    links = {"Email": f"mailto:{p['email']}"} if p.get("email") else {}
    links |= {label: p[key] for label, key in (("CV", "cv"), ("Website", "website")) if p.get(key)}
    links |= p.get("links", {})
    links = "".join(
        f'&ensp; <a href="{escape(link_url(p["name"], v))}">{escape(label)}</a>' for label, v in links.items()
    )
    bio = f'<p>{p["bio"]}</p>' if p.get("bio") else ""
    if bio and p["group"] == "alumni":
        bio = f"<details><summary>Bio</summary>{bio}</details>"
    return f"""<article class="person">
{photo}
<div><h3>{escape(p["name"])}</h3>
<p class="role">{escape(p["role"])}{links}</p>
{bio}</div>
</article>"""


def people_html():
    people = load("people")["person"]
    unknown = {p["group"] for p in people} - {g for g, _ in GROUPS}
    if unknown:
        raise SystemExit(f"Unknown group in people.toml: {unknown}")
    out = []
    for group, heading in GROUPS:
        cards = [person_html(p) for p in people if p["group"] == group]
        if cards:
            out.append(f'<section class="{group}"><h2>{heading}</h2>\n' + "\n".join(cards) + "</section>")
    return "\n".join(out)


def authors_html(text, marks):
    """_Ren, S._ becomes underlined, § stays. marks=False drops both."""
    if not marks:
        return escape(re.sub("[_§]", "", text))
    if text.count("_") % 2:
        raise SystemExit(f"Unpaired _ in publications.toml authors: {text}")
    return re.sub(r"_(.+?)_", r'<span class="lab">\1</span>', escape(text))


def pub_html(p, marks=True):
    title = escape(p["title"])
    url = f"https://doi.org/{p['doi']}" if p.get("doi") else p.get("url")
    if url:
        title = f'<a href="{escape(url)}">{title}</a>'
    extra = "".join(f' <a class="extra" href="{escape(u)}">{escape(k)}</a>' for k, u in p.get("links", {}).items())
    return f'<li><span class="title">{title}</span><br>{authors_html(p["authors"], marks)} ({p["year"]}). <i>{escape(p["venue"])}</i>.{extra}</li>'


def sorted_pubs(data):
    return sorted(data["pub"], key=lambda p: -p["year"])  # stable: keeps file order within a year


def recent_html(n=4):
    pubs = sorted_pubs(load("publications"))[:n]
    return '<ul class="pubs">' + "\n".join(pub_html(p, marks=False) for p in pubs) + "</ul>"


def publications_html():
    data = load("publications")
    themes = data["themes"]
    unknown = {p.get("theme") for p in data["pub"]} - set(themes)
    if unknown:
        raise SystemExit(f"Unknown theme in publications.toml: {unknown}")
    out = ['<ul class="jump">' + "".join(f'<li><a href="#{k}">{escape(t)}</a></li>' for k, t in themes.items()) + "</ul>", AUTHOR_KEY]
    for key, heading in themes.items():
        pubs = [p for p in sorted_pubs(data) if p["theme"] == key]
        out.append(f'<h2 id="{key}">{escape(heading)}</h2>\n<ul class="pubs">' + "\n".join(map(pub_html, pubs)) + "</ul>")
    return "\n".join(out)


def photos_html():
    figs = []
    for p in load("photos")["photo"]:
        src = check_image("photos", p["file"])
        cap = f'<figcaption>{escape(p["caption"])}</figcaption>' if p.get("caption") else ""
        figs.append(f'<figure><a href="{src}"><img src="{src}" alt="{escape(p.get("alt", ""))}" loading="lazy"></a>{cap}</figure>')
    return GALLERY.replace("{{photos}}", "\n".join(figs))


GENERATED = {"people": people_html, "publications": publications_html, "photos": photos_html}


def main():
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(STATIC, OUT)
    for name, label in PAGES:
        if name in GENERATED:
            body = f"<h1>{label}</h1>\n" + GENERATED[name]()
        else:
            body = (CONTENT / f"{name}.html").read_text(encoding="utf-8")
            body = body.replace("{{recent}}", recent_html())
            for key, heading in load("publications")["themes"].items():
                body = body.replace("{{" + key + "}}", escape(heading))
        nav = "\n".join(
            f'<a href="{n}.html"{" aria-current=page" if n == name else ""}>{lab}</a>' for n, lab in PAGES
        )
        title = "LEAP UBC" if name == "index" else f"{label} | LEAP UBC"
        html = template.replace("{{title}}", title).replace("{{nav}}", nav)
        html = html.replace("{{body}}", body)
        (OUT / f"{name}.html").write_text(html, encoding="utf-8")
    print(f"Built {len(PAGES)} pages in {OUT}")


if __name__ == "__main__":
    main()

"""Add a paper from its DOI.   Usage: python add_pub.py 10.1073/pnas.2215688121 justice

The second word is a theme short name from the top of content/publications.toml.
Looks the DOI up on Crossref and adds an entry to the top of the list in
content/publications.toml. Anyone in content/people.toml is marked as a LEAP
member, e.g. _Ren, S._ Check the entry: Crossref titles can have odd capitals, and
someone else with the same surname and initial would be marked too.
"""
import html
import json
import re
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONTENT = Path(__file__).parent / "content"
FILE = CONTENT / "publications.toml"


def clean(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", text)).split())


def is_member(author, people):
    given, family = author.get("given", "").lower(), author.get("family", "").lower()
    return bool(given and family) and any(
        n.startswith(given[0]) and n.endswith(" " + family) for n in (p["name"].lower() for p in people)
    )


def entry_from_crossref(m, doi, theme):
    people = tomllib.loads((CONTENT / "people.toml").read_text(encoding="utf-8"))["person"]
    names = []
    for a in m.get("author", []):
        initials = "".join(w[0] + "." for w in re.split(r"[\s\-.]+", a.get("given", "")) if w)
        name = clean(f"{a['family']}, {initials}") if "family" in a else clean(a.get("name", ""))
        names.append(f"_{name}_" if is_member(a, people) else name)
    venue = (m.get("container-title") or [m.get("publisher", "")])[0]
    venue = clean(venue)
    if m.get("volume"):  # same style as the other entries: Journal, 12(3):45-67
        venue += f", {m['volume']}" + (f"({m['issue']})" if m.get("issue") else "")
        pages = m.get("page") or m.get("article-number")
        venue += f":{pages}" if pages else ""
    return {
        "year": m["issued"]["date-parts"][0][0],
        "title": clean(m["title"][0]),
        "theme": theme,
        "authors": ", ".join(names),
        "venue": venue,
        "doi": doi,
    }


def to_toml(e):
    # JSON strings are valid TOML strings
    return "[[pub]]\n" + "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in e.items()) + "\n"


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", sys.argv[1].strip(), flags=re.I)
    text = FILE.read_text(encoding="utf-8")
    data = tomllib.loads(text)
    theme = sys.argv[2]
    if theme not in data["themes"]:
        raise SystemExit(f"Unknown theme {theme!r}. Use one of: {', '.join(data['themes'])}")
    if doi.lower() in {p.get("doi", "").lower() for p in data["pub"]}:
        raise SystemExit(f"{doi} is already listed.")
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            message = json.load(r)["message"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise SystemExit(f"Crossref has no paper with the DOI {doi}. Check it for typos.")
        raise SystemExit(f"Crossref answered with error {e.code}. Try again in a few minutes.")
    entry = to_toml(entry_from_crossref(message, doi, theme))
    at = text.index("[[pub]]")
    text = text[:at] + entry + text[at:]
    tomllib.loads(text)  # refuse to save a broken file
    FILE.write_text(text, encoding="utf-8")
    print("Added:\n" + entry)


if __name__ == "__main__":
    main()

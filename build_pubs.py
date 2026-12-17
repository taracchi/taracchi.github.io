import re

SRC = "scopus_biblio_marco_full.bib"
DST = "publications.qmd"

# if the "journal" field contains one of these words, the entry is a proceedings paper
CONF_WORDS = ("Proceedings", "Conference", "Symposium", "Congress",
              "Lecture Notes", "Communications in Computer",
              "Smart Innovation", "Advances in Intelligent Systems",
              "Studies in Applied", "AISTech", "IFAC", "ISDA", "CLOSER", "CSEDU")

# manual fixes: entry key -> "journal", "conference", "chapter" or "other"
OVERRIDE = {}

SECTIONS = [("journal", "Journal papers"),
            ("conference", "Conference proceedings"),
            ("chapter", "Book chapters"),
            ("other", "Other")]


def read_entries(path):
    text = open(path, encoding="utf-8").read()
    text = text[text.index("@"):]
    entries = []
    for block in re.split(r"(?<=\})\s*(?=@\w+\{)", text):
        if not block.strip():
            continue
        key = re.match(r"@\w+\{([^,]+),", block).group(1).replace(" ", "")
        fields = dict(re.findall(r"^\s*(\w+)\s*=\s*\{(.*)\},?\s*$", block, re.M))
        fields["key"] = key
        entries.append(fields)
    return entries


def classify(e):
    if e["key"] in OVERRIDE:
        return OVERRIDE[e["key"]]
    if e.get("type") == "Editorial":
        return "other"
    if e.get("type") == "Book chapter":
        return "chapter"
    if any(w in e.get("journal", "") for w in CONF_WORDS):
        return "conference"
    return "journal"


def short_name(name):
    last, _, first = name.partition(",")
    last = last.strip()
    initials = " ".join(c + "." for c in re.findall(r"[A-ZÀ-Ý]", first))
    full = (initials + " " + last).strip()
    if last == "Vannucci" and initials.startswith("M."):
        full = "**" + full + "**"
    return full


def format_authors(raw):
    names = [short_name(n) for n in raw.split(" and ")]
    if len(names) > 8:
        mine = [n for n in names[3:] if n.startswith("**")]
        names = names[:3] + ["…"] + mine
    return ", ".join(names)


def format_entry(e):
    parts = [format_authors(e.get("author", "")) + "."]
    parts.append(e.get("title", "").strip("{}") + ".")
    venue = "*" + e.get("journal", "") + "*"
    if "volume" in e:
        venue += ", " + e["volume"]
        if "number" in e:
            venue += "(" + e["number"] + ")"
    if "pages" in e:
        venue += ", pp. " + e["pages"].replace(" – ", "–")
    parts.append(venue + ".")
    if "doi" in e:
        parts.append(f"[DOI](https://doi.org/{e['doi']})")
    return "- " + " ".join(parts)


entries = read_entries(SRC)
out = []
for kind, title in SECTIONS:
    items = [e for e in entries if classify(e) == kind]
    if not items:
        continue
    items.sort(key=lambda e: (e.get("year", "0"), e.get("title", "")), reverse=True)
    out.append("## " + title + "\n")
    year = None
    for e in items:
        if e.get("year") != year:
            year = e.get("year")
            out.append("\n### " + str(year) + "\n")
        out.append(format_entry(e))
    out.append("")

header = '---\ntitle: "Publications"\ntoc: true\ntoc-depth: 2\n---\n\n'
open(DST, "w", encoding="utf-8", newline="\n").write(header + "\n".join(out))
for kind, title in SECTIONS:
    print(title, sum(1 for e in entries if classify(e) == kind))

#!/usr/bin/env python3
"""Generate the wiki pages in wiki/ from the documents in docs/.

Each wiki page is a copy of a document with its links rewritten: links to other
documents become [[wiki links]] and links into the source tree point at the
repository on GitHub.  Run from the repository root (also done by `make progress`).
"""
import re, pathlib

REPO = "https://github.com/GamingFanboy365/battlefield-disasm/blob/main/"
PAGES = {  # docs file -> wiki page title
    "hardware.md": "Hardware",
    "graphics.md": "Graphics and Extraction",
    "rom_map.md": "ROM Map",
    "program.md": "Program Structure",
    "ram_map.md": "RAM Map",
    "routines.md": "Routine Index",
    "unused.md": "Unused Content",
    "unused_report.md": "Unused Candidates",
    "bugs.md": "Bugs",
    "coverage.md": "Coverage and Tools",
    "contributing.md": "Contributing",
    "../PROGRESS.md": "Progress",
}

def link(m):
    text, target = m.group(1), m.group(2)
    if re.match(r"[a-z]+:", target):
        return m.group(0)
    path, _, anchor = target.partition("#")
    name = pathlib.PurePosixPath(path).name
    for doc, title in PAGES.items():
        if pathlib.PurePosixPath(doc).name == name and name:
            dest = title.replace(" ", "-") + ("#" + anchor if anchor else "")
            return f"[{text}]({dest})"
    if not path:
        return m.group(0)
    path = re.sub(r"^(\.\./)+", "", path)
    return f"[{text}]({REPO}{path}{'#' + anchor if anchor else ''})"

def main():
    out = pathlib.Path("wiki")
    for doc, title in PAGES.items():
        src = pathlib.Path("docs") / doc
        text = src.read_text()
        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
        note = f"_This page is generated from [`{src.as_posix().replace('docs/../', '')}`]({REPO}{src.as_posix().replace('docs/../', '')}); edit that file instead._\n\n"
        (out / (title.replace(" ", "-") + ".md")).write_text(note + text)
    print(f"{len(PAGES)} wiki pages written")

if __name__ == "__main__":
    main()

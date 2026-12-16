#!/usr/bin/env python3
"""Generate the wiki pages in wiki/ from the documents in docs/.

Each wiki page is a copy of a document with its links rewritten so that they work
from wiki/: links to other documents point at their wiki page, links into the
source tree become relative paths (../src/..., ../tools/...).  The pages are
plain Markdown, browsable in the repository.  Run from the repository root (also done by `make progress`).
"""
import re, pathlib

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

def link(m, base="docs"):
    text, target = m.group(1), m.group(2)
    if re.match(r"[a-z]+:", target):
        return m.group(0)
    path, _, anchor = target.partition("#")
    name = pathlib.PurePosixPath(path).name
    for doc, title in PAGES.items():
        if pathlib.PurePosixPath(doc).name == name and name:
            dest = title.replace(" ", "-") + ".md" + ("#" + anchor if anchor else "")
            return f"[{text}]({dest})"
    if not path:
        return m.group(0)
    # other files: make the path relative to the repository root (base is the
    # source document's folder), then to wiki/
    path = pathlib.PurePosixPath(base, path).as_posix()
    while "/../" in "/" + path:
        path = re.sub(r"(^|/)[^/]+/\.\./", r"\1", path, count=1)
    return f"[{text}](../{path}{'#' + anchor if anchor else ''})"

def main():
    out = pathlib.Path("wiki")
    for doc, title in PAGES.items():
        src = pathlib.Path("docs") / doc
        text = src.read_text()
        base = src.parent.as_posix() if not doc.startswith("../") else "."
        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: link(m, base), text)
        rel = src.as_posix().replace('docs/../', '')
        note = f"_This page is generated from [`{rel}`](../{rel}); edit that file instead._\n\n"
        (out / (title.replace(" ", "-") + ".md")).write_text(note + text)
    print(f"{len(PAGES)} wiki pages written")

if __name__ == "__main__":
    main()

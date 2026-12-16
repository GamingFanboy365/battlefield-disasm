# wiki/

`Home.md`, `Building.md` and `_Sidebar.md` are written by hand; the other pages are
generated from `docs/` by `tools/genwiki.py` (run by `make progress`).

These pages are written for the repository's GitHub wiki (`[[Page Name]]` links,
`_Sidebar.md`).  GitHub keeps a wiki in a separate repository,
`battlefield-disasm.wiki.git`, which exists only after the first page has been
created on github.com.  To publish:

```bash
git clone https://github.com/GamingFanboy365/battlefield-disasm.wiki.git
```

```bash
cp wiki/*.md battlefield-disasm.wiki/ && rm battlefield-disasm.wiki/README.md
```

then commit and push in `battlefield-disasm.wiki`.  File names map to page titles
(`ROM-Map.md` is "ROM Map").

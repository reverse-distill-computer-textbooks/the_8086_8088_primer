# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf"]
# ///
"""Regenerate data/textbooks.json from the notes and the local, ignored textbooks/.

Run: uv run scripts/build_textbook_map.py
Stores only page numbers, never book text.

The scan has no bookmarks, so the file page on which each section starts is listed
here, read from the scan's text layer. File page = printed page + 11.
"""
import re
from pathlib import Path

from textbook_map import slug, write

ROOT = Path(__file__).resolve().parents[1]
EDITIONS = [{"label": "2nd edition, 1982 (scan)", "type": "pdf", "file": "8086primer.pdf"}]

# chapter: (first page, {section number: page})
CHAPTERS = {
    1: (12, {1: 12, 2: 14, 3: 18, 4: 19, 5: 19}),
    2: (23, {1: 23, 2: 24, 3: 25, 4: 29, 5: 29, 6: 34}),
    3: (45, {1: 45, 2: 45, 3: 56, 4: 73, 5: 77, 6: 85, 7: 90, 8: 93, 9: 101, 10: 102, 11: 105}),
    4: (110, {1: 110, 2: 113, 3: 113, 4: 115, 5: 116, 6: 123, 7: 127, 8: 130}),
    5: (132, {1: 132, 2: 135, 3: 135, 4: 137, 5: 138, 6: 141, 7: 146, 8: 148, 9: None}),
    6: (150, {1: 150, 2: 152, 3: 153, 4: 154, 5: 156, 6: 159, 7: 162, 8: 163, 9: 175, 10: 179, 11: 181}),
    7: (182, {1: 182, 2: 184, 3: 186, 4: 188, 5: 190, 6: 191, 7: 196, 8: 203, 9: 209, 10: 211,
              11: 212, 12: 214, 13: 216}),
    8: (218, {1: 218, 2: 219, 3: 221, 4: 224, 5: 227, 6: 228, 7: 235, 8: 238, 9: 252, 10: 257,
              11: 260, 12: 262, 13: 262, 14: 266}),
}

sections = {}
for chapter, (first, pages) in CHAPTERS.items():
    doc = f"{chapter:02}"
    notes = (ROOT / "chapters" / f"{doc}.md").read_text(encoding="utf-8")
    entries = {"": [first]}
    for heading in re.findall(r"^## (.+)$", re.sub(r"^```.*?^```", "", notes, flags=re.M | re.S), re.M):
        number = re.match(rf"{chapter}\.(\d+) ", heading)
        if number:
            entries[slug(heading)] = [pages[int(number[1])]]
        elif heading == "Summary":
            entries[slug(heading)] = [268]
        else:
            entries[slug(heading)] = [None]  # practice questions added by the notes
    sections[doc] = entries

write(ROOT, EDITIONS, sections)

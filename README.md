# The 8086/8088 Primer: Study companion

Original study notes for Stephen P. Morse's *The 8086/8088 Primer: An Introduction to Their Architecture, System Design, and Programming* (second edition, Hayden Books, 1982; ISBN 0-8104-6255-9). The book is not included.

## Read

Serve this folder over HTTP and open `index.html`, or read the Markdown in `chapters/`.

1. [Introduction: computers, numbers and the 8086](chapters/01.md)
2. [8086 machine organization](chapters/02.md)
3. [The 8086 instruction set](chapters/03.md)
4. [8086 system design](chapters/04.md)
5. [8088 system design](chapters/05.md)
6. [ASM-86 assembly language](chapters/06.md)
7. [PL/M-86](chapters/07.md)
8. [Pascal](chapters/08.md)

## Read beside your own copy of the book

Put your scan at `textbooks/8086primer.pdf` (the folder is ignored by git), then use **Show original** in the reader. Page targets are for the second-edition scan where file page = printed page + 11. Regenerate them with `uv run scripts/build_textbook_map.py`.

## Status and verification

The notes were written by AI and have been **reviewed by a person**.

- `uv run scripts/check_examples.py` assembles the `asm` examples that state expected results, runs them on an emulated processor (Keystone and Unicorn), and runs the `python` examples.
- The ASM-86, PL/M-86 and Pascal listings (marked `text`) were not assembled or compiled.
- The hardware descriptions in chapters 4 and 5 follow the book and were not checked on hardware or against data sheets.

## License

Original companion material is MIT licensed; the textbook and cited material are not relicensed. The viewer in `assets/vendor/` carries its own licenses (DjVu.js is GPL version 2).

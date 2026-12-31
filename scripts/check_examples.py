# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["keystone-engine==0.9.2", "unicorn>=2.1"]
# ///
"""Assemble and run the 8086 examples in chapters/*.md on an emulated processor.

Run: uv run scripts/check_examples.py [chapter files...]

An ```asm block is run when it has at least one "; expect:" line, for example
    ; expect: ax=12 zf=0 word[ds:0x10]=0x1234
Every block starts with all registers zero except DS=1000h, ES=2000h, SS=3000h,
SP=0100h, and ends at its "hlt". INT n is not serviced unless the block defines it.
```python blocks are executed too.
"""
import re
import sys
from pathlib import Path

from keystone import KS_ARCH_X86, KS_MODE_16, Ks
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_INTR, UC_MODE_16, Uc
from unicorn import x86_const as x86

ROOT = Path(__file__).resolve().parents[1]
CODE = 0x500
START = {"cs": 0, "ds": 0x1000, "es": 0x2000, "ss": 0x3000, "sp": 0x100}
FLAGS = {"cf": 0, "pf": 2, "af": 4, "zf": 6, "sf": 7, "tf": 8, "if": 9, "df": 10, "of": 11}


def reg(u, name):
    return u.reg_read(getattr(x86, "UC_X86_REG_" + name.upper()))


def run(source):
    expects, lines = [], []
    for line in source.splitlines():
        found = re.match(r"\s*;\s*expect:(.*)", line)
        if found:
            expects += found[1].split()
        lines.append(line.split(";")[0])
    code, _ = Ks(KS_ARCH_X86, KS_MODE_16).asm("\n".join(lines), CODE, as_bytes=True)
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(CODE, code)
    for name, value in START.items():
        u.reg_write(getattr(x86, "UC_X86_REG_" + name.upper()), value)
    ports = {}
    u.hook_add(UC_HOOK_INSN, lambda uc, port, size, data: ports.get(port, 0), None, 1, 0, x86.UC_X86_INS_IN)
    u.hook_add(UC_HOOK_INSN, lambda uc, port, size, value, data: ports.__setitem__(port, value),
               None, 1, 0, x86.UC_X86_INS_OUT)

    def interrupt(uc, number, data):
        """Do what the 8086 does: push flags, CS, IP and jump through the vector table."""
        offset, segment = (int.from_bytes(uc.mem_read(number * 4 + i, 2), "little") for i in (0, 2))
        if offset == segment == 0:
            raise RuntimeError(f"interrupt {number} has no handler")
        ss, sp = reg(uc, "ss"), reg(uc, "sp")
        for value in (reg(uc, "eflags") & 0xFFFF, reg(uc, "cs"), reg(uc, "ip")):
            sp = (sp - 2) & 0xFFFF
            uc.mem_write(ss * 16 + sp, value.to_bytes(2, "little"))
        uc.reg_write(x86.UC_X86_REG_SP, sp)
        uc.reg_write(x86.UC_X86_REG_EFLAGS, reg(uc, "eflags") & ~0x300)
        uc.reg_write(x86.UC_X86_REG_CS, segment)
        uc.reg_write(x86.UC_X86_REG_IP, offset)

    u.hook_add(UC_HOOK_INTR, interrupt)

    def near_transfer(uc, address, size, data):
        """Keystone 0.9.2 puts a 32-bit operand prefix (66h) on CALL, RET and RETF.

        The 8086 has no such prefix, so execute these as their 16-bit selves.
        """
        raw = bytes(uc.mem_read(address, size))
        if len(raw) < 2 or raw[0] != 0x66 or raw[1] not in (0xE8, 0xC3, 0xC2, 0xCB):
            return
        ss, sp = reg(uc, "ss"), reg(uc, "sp")
        following = (reg(uc, "ip") + size) & 0xFFFF

        def pop():
            nonlocal sp
            value = int.from_bytes(uc.mem_read(ss * 16 + sp, 2), "little")
            sp = (sp + 2) & 0xFFFF
            return value

        if raw[1] == 0xE8:
            sp = (sp - 2) & 0xFFFF
            uc.mem_write(ss * 16 + sp, following.to_bytes(2, "little"))
            target = following + int.from_bytes(raw[2:], "little", signed=True)
        else:
            target = pop()
            if raw[1] == 0xCB:
                uc.reg_write(x86.UC_X86_REG_CS, pop())
            if raw[1] == 0xC2:
                sp = (sp + int.from_bytes(raw[2:4], "little")) & 0xFFFF
        uc.reg_write(x86.UC_X86_REG_SP, sp)
        uc.reg_write(x86.UC_X86_REG_IP, target & 0xFFFF)

    u.hook_add(UC_HOOK_CODE, near_transfer)
    u.emu_start(CODE, CODE + len(code), count=100_000)
    wrong = []
    for item in expects:
        name, _, want = item.partition("=")
        want = int(want, 0)
        memory = re.match(r"(byte|word)\[(?:(\w\w):)?(\w+)\]", name)
        port = re.match(r"port\[(\w+)\]", name)
        if memory:
            size = 1 if memory[1] == "byte" else 2
            address = reg(u, memory[2] or "ds") * 16 + int(memory[3], 0)
            got = int.from_bytes(u.mem_read(address, size), "little")
        elif port:
            got = ports.get(int(port[1], 0), 0)
        elif name in FLAGS:
            got = reg(u, "eflags") >> FLAGS[name] & 1
        else:
            got = reg(u, name)
        if got != want:
            wrong.append(f"{name}: expected {want:#x}, got {got:#x}")
    return wrong


def main():
    paths = [Path(a) for a in sys.argv[1:]] or sorted((ROOT / "chapters").glob("*.md"))
    ran = failed = 0
    for path in paths:
        text = path.read_text(encoding="utf-8")
        scope = {}
        for i, (lang, code) in enumerate(re.findall(r"^```(asm|python)\n(.*?)^```$", text, re.M | re.S), 1):
            if lang == "asm" and not re.search(r";\s*expect:", code):
                continue
            ran += 1
            try:
                wrong = run(code) if lang == "asm" else exec(code, scope)
            except Exception as error:
                wrong = [f"{type(error).__name__}: {error}"]
            if wrong:
                failed += 1
                print(f"{path.name} block {i}: " + "; ".join(wrong))
    print(f"{ran} examples run, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

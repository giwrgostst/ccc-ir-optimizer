"""Compares two CCC back-end results (the VHDL written by HDL Maker, *_parcs.vhd) of the same program, before and
after optimization: per module, FSM states, 32-bit registers, arithmetic operators, and the FSM transitions, from
which loop iteration lengths are read (one state = one clock cycle).

    python tests/hw_stats.py <original result dir> <optimized result dir>
"""
import re
import sys
from pathlib import Path


def module(path):
    t = path.read_text(encoding="latin-1")
    arch = t[t.index("ARCHITECTURE"):]
    states = re.search(r"TYPE states_type IS \((.*?)\);", arch, re.S)
    n_states = len(re.findall(r"state_\d+", states.group(1))) if states else 0
    regs = len(re.findall(r"SIGNAL\s+\w+\s*:\s*std_logic_vector\(31 DOWNTO 0\)", arch))
    body = re.sub(r"--[^\n]*", "", arch[arch.index("BEGIN"):])
    ops = sum(len(re.findall(p, body)) for p in
              (r"(?<![<>=/])\+(?!=)", r"(?<![-<>=])-(?![->])", r"\*", r"(?<![/=])/(?!=)"))
    blocks = re.split(r"WHEN state_(\d+) =>", t)
    edges = {int(blocks[i]): sorted({int(x) for x in re.findall(r"state <= state_(\d+)", blocks[i + 1])})
             for i in range(1, len(blocks), 2)}
    return n_states, regs, ops, edges


a, b = Path(sys.argv[1]), Path(sys.argv[2])
total = [[0, 0, 0], [0, 0, 0]]
print(f"{'module':14s} {'states':>13s} {'registers':>13s} {'operators':>13s}")
for f in sorted(p.name for p in a.glob("*_parcs.vhd")):
    ra, rb = module(a / f), module(b / f)
    for i, r in enumerate((ra, rb)):
        total[i] = [x + y for x, y in zip(total[i], r[:3])]
    print(f"{f[:-10]:14s} {ra[0]:6d} -> {rb[0]:3d} {ra[1]:6d} -> {rb[1]:3d} {ra[2]:6d} -> {rb[2]:3d}"
          + ("" if ra[3] == rb[3] else "   (FSM changed)"))
    for tag, r in (("before", ra), ("after ", rb)):
        if ra[3] != rb[3]:
            print(f"    {tag}: " + " ".join(f"{s}->{','.join(map(str, d))}" for s, d in sorted(r[3].items())))
print(f"{'total':14s} {total[0][0]:6d} -> {total[1][0]:3d} {total[0][1]:6d} -> {total[1][1]:3d} "
      f"{total[0][2]:6d} -> {total[1][2]:3d}")

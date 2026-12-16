#!/usr/bin/env python3
"""A level plan walked in the game, as a console script.

Writes a config for the game's console that carries the player along a
level's plan, step by step: from each step to the next in short hops
(setviewpos, so the level's triggers on the way are touched), the enemies
near felled at each step (eta_killnear, as a player would beat them),
and at each step the plan's state printed (eta_planinfo: how many steps
are done, the next ones, the fight's enemy, where O's marker is). Run the
game with cheats on (devmap) and eta_debugPlan 1, and the console log
shows, step by step, where the plan goes ahead of the walk or holds
behind it.

  planwalk.py PLAN START END > walk.cfg

  planwalk.py PLAN START END steps DIR

The second form writes the walk a step a file - DIR/walk.cfg brings the
level up, DIR/sN.cfg walks to step N - and no F: a runner outside the
game execs each step's file from the console, then presses F itself for
the levers, so the mode's F runs at once, as the player's does, and not
after the rest of one long file. It prints each step's number and kind.
"""
import os
import math
import sys


def steps(path):
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        parts = line.split(None, 6)
        if len(parts) < 7:
            continue
        kind, x, y, z, r, ref, rest = parts
        out.append((kind, float(x), float(y), float(z), float(r), int(ref), rest))
    return out


def main():
    plan, start, end = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    # "open": the walk stops at its last step and the game stays up, so
    # keys pressed into its window work as the player's do - the mode's F
    # turns by commands of its own, run only once this file's are done.
    stay = len(sys.argv) > 4 and sys.argv[4] in ("open", "steps")
    split = sys.argv[5] if len(sys.argv) > 5 and sys.argv[4] == "steps" else None
    s = steps(plan)
    end = min(end, len(s))
    out = []
    w = out.append
    # The level up, the briefing closed with Enter (the walk's runner presses
    # it), its opening over, the player safe and unseen.
    w("wait 3000")
    w("god")
    w("notarget")
    w("wait 30")
    w('echo "== walk begins"')
    w("eta_planinfo")
    prev = None
    if start > 0:
        k = s[start - 1]
        prev = (k[1], k[2], k[3])
        w(f"setviewpos {k[1]:.0f} {k[2]:.0f} {k[3]:.0f} 0")
        w("wait 30")
    files = []
    for i in range(start, end):
        kind, x, y, z, r, ref, rest = s[i]
        if split:
            files.append((i, kind, out[:]))
            out.clear()
        w(f'echo "== step {i} {kind} {x:.0f} {y:.0f} {z:.0f}"')
        w("eta_planinfo")
        if prev:
            d = math.dist(prev, (x, y, z))
            # Every 16 units: the player's box, 32 wide, then crosses even the
            # thinnest trigger (X-Labs' proto soldier wakes at one 16 thick).
            n = max(1, int(d // 16))
            for k in range(1, n):
                t = k / n
                px, py, pz = (prev[0] + (x - prev[0]) * t, prev[1] + (y - prev[1]) * t, prev[2] + (z - prev[2]) * t)
                w(f"setviewpos {px:.0f} {py:.0f} {pz:.0f} 0")
                w("wait 3")
        w(f"setviewpos {x:.0f} {y:.0f} {z:.0f} 0")
        w("wait 20")
        w("eta_killnear")
        w("wait 40")
        # A lever or a door: F, as the player would.
        # F, the mode's use key, as the player presses it: it turns to the
        # nearest thing to use - a lever low on its wall too - and uses it.
        # Pressed again, for the use once turned to it.
        if kind in ("press", "spot", "wait") and not split:
            for _ in range(3 if kind == "press" else 1):
                w("+accessibilityActivate")
                w("wait 5")
                w("-accessibilityActivate")
                w("wait 40")
        w(f'echo "== at step {i}"')
        w("eta_planinfo")
        prev = (x, y, z)
    if split:
        files.append((end, "", out[:]))
        out.clear()
        os.makedirs(split, exist_ok=True)
        # The first file brings the level up; each next is a step's.
        for n, (i, kind, text) in enumerate(files):
            if n == 0:
                text.append('echo "== walk ready"')
                open(os.path.join(split, "walk.cfg"), "w").write("\n".join(text) + "\n")
            else:
                pi, pkind = files[n - 1][0], files[n - 1][1]
                open(os.path.join(split, f"s{pi}.cfg"), "w").write("\n".join(text) + "\n")
                print(pi, pkind)
        return
    w('echo "== walk ends"')
    if not stay:
        w("wait 30")
        w("quit")
    print("\n".join(out))


if __name__ == "__main__":
    main()

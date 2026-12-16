#!/usr/bin/env python3
"""Every area of a level, from its game data: what can be walked to from
where, and what lies where - and the level plan checked against it.

    areas.py BSP PLAN [START_STEP]

Needs your own RTCW: the level's .bsp from its pk3. PLAN is the level's
plan (release/rtcw/eta_plans/<map>.plan). It prints:

  - the level's things: items (health, ammo, armour, weapons, treasure),
    secret areas, enemies, by the plan step whose place is nearest;
  - from START_STEP's place (default: the level goal's), where a player
    can get to on foot and swimming, without climbing a ladder, every
    door taken as open: the plan steps reached, and those only reached by
    going through a level door (named), the way the plan's far catch-up
    could jump to them;
  - for each plan step, whether the next one can be got to from it.

Walking is worked out on a 16-unit grid with the player's box: steps up
to 18 units, drops of any height, swimming up and down in water. A
ladder is never climbed, so what is above one counts as not reached.
"""
import collections
import re
import struct
import sys

SOLID, WATER, LAVA, SLIME, PLAYERCLIP = 1, 32, 8, 16, 0x10000
BLOCK = SOLID | PLAYERCLIP
HALF, LOW, HIGH = 15.0, -24.0, 40.0    # the player's box: 30 wide, 64 tall
STEP, GRID = 18.0, 16


class Bsp:
    def __init__(s, path):
        d = open(path, 'rb').read()
        L = lambda i: struct.unpack_from('<ii', d, 8 + i * 8)
        o, n = L(1); s.shaders = [struct.unpack_from('<64sii', d, o + k * 72) for k in range(n // 72)]
        o, n = L(2); s.planes = [struct.unpack_from('<4f', d, o + k * 16) for k in range(n // 16)]
        o, n = L(3); s.nodes = [struct.unpack_from('<3i6i', d, o + k * 36) for k in range(n // 36)]
        o, n = L(4); s.leafs = [struct.unpack_from('<2i6i4i', d, o + k * 48) for k in range(n // 48)]
        o, n = L(6); s.leafbrushes = struct.unpack_from('<%di' % (n // 4), d, o)
        o, n = L(7); s.models = [struct.unpack_from('<6f4i', d, o + k * 40) for k in range(n // 40)]
        o, n = L(8); s.brushes = [struct.unpack_from('<3i', d, o + k * 12) for k in range(n // 12)]
        o, n = L(9); s.sides = [struct.unpack_from('<2i', d, o + k * 8) for k in range(n // 8)]
        o, n = L(0); s.entities = d[o:o + n].decode('latin1')
        s.bcache = {}

    def brush(s, bi):
        b = s.bcache.get(bi)
        if b is None:
            fs, ns, sh = s.brushes[bi]
            b = ([s.planes[s.sides[k][0]] for k in range(fs, fs + ns)], s.shaders[sh][2])
            s.bcache[bi] = b
        return b

    def box_brushes(s, lo, hi):
        """World brushes whose leaves the box touches."""
        out, stack = set(), [0]
        while stack:
            n = stack.pop()
            if n < 0:
                lf = s.leafs[-n - 1]
                fb, nb = lf[10], lf[11]
                out.update(s.leafbrushes[fb:fb + nb])
                continue
            pn, c0, c1 = s.nodes[n][:3]
            nx, ny, nz, dd = s.planes[pn]
            # the box's furthest corners along the plane's normal
            front = (hi[0] if nx > 0 else lo[0]) * nx + (hi[1] if ny > 0 else lo[1]) * ny + (hi[2] if nz > 0 else lo[2]) * nz
            back = (lo[0] if nx > 0 else hi[0]) * nx + (lo[1] if ny > 0 else hi[1]) * ny + (lo[2] if nz > 0 else hi[2]) * nz
            if front >= dd:
                stack.append(c0)
            if back < dd:
                stack.append(c1)
        return out


def box_in(planes, lo, hi):
    """The box overlaps the brush: on the inner side of every plane."""
    for nx, ny, nz, dd in planes:
        near = (lo[0] if nx > 0 else hi[0]) * nx + (lo[1] if ny > 0 else hi[1]) * ny + (lo[2] if nz > 0 else hi[2]) * nz
        if near >= dd:
            return False
    return True


class World:
    def __init__(s, b):
        s.b = b
        s.memo = {}

    def contents(s, p, half=HALF, low=LOW, high=HIGH):
        key = (round(p[0]), round(p[1]), round(p[2]), half, low, high)
        c = s.memo.get(key)
        if c is not None:
            return c
        lo = (p[0] - half, p[1] - half, p[2] + low)
        hi = (p[0] + half, p[1] + half, p[2] + high)
        c = 0
        for bi in s.b.box_brushes(lo, hi):
            planes, cont = s.b.brush(bi)
            if cont & (BLOCK | WATER | LAVA | SLIME) and not (c & cont) == cont and box_in(planes, lo, hi):
                c |= cont
        if len(s.memo) < 3000000:
            s.memo[key] = c
        return c

    def free(s, p):
        return not s.contents(p) & BLOCK

    def wet(s, p):
        return bool(s.contents(p, 1, -1, 1) & WATER)

    def ground(s, p, depth=1200):
        """Falling from p: where the box comes to rest (in water, it does not fall)."""
        x, y, z = p
        if s.wet((x, y, z)):
            return (x, y, z)
        for _ in range(int(depth / 4)):
            if not s.free((x, y, z - 4)) or s.wet((x, y, z - 4)):
                return (x, y, z)
            z -= 4
        return None


def snap(p):
    return (round(p[0] / GRID) * GRID, round(p[1] / GRID) * GRID, round(p[2] / 4) * 4)


def model_boxes(b, ents):
    """Every door and moving thing: its box, for naming the doors a way goes through."""
    out = []
    for e in ents:
        m = e.get('model', '')
        if m.startswith('*') and e.get('classname', '').startswith(('func_door', 'func_invisible', 'func_explosive', 'func_static')):
            mm = b.models[int(m[1:])]
            out.append((mm[:3], mm[3:6], e))
    return out


def door_at(doors, p):
    for lo, hi, e in doors:
        if lo[0] - HALF < p[0] < hi[0] + HALF and lo[1] - HALF < p[1] < hi[1] + HALF and lo[2] - HIGH < p[2] < hi[2] - LOW:
            return e
    return None


def flood(w, start, doors, limit=400000, goal=None):
    """Everywhere the player gets to from start: on foot, dropping, swimming
    (or until the goal, (place, radius), is reached)."""
    start = w.ground(start) or start
    s0 = snap(start)
    if not w.free(s0):
        for dz in (4, 8, 12, 16, 24, 32):
            if w.free((s0[0], s0[1], s0[2] + dz)):
                s0 = (s0[0], s0[1], s0[2] + dz)
                break
    seen = {s0: (None, None)}
    q = collections.deque([s0])
    while q and len(seen) < limit:
        p = q.popleft()
        x, y, z = p
        wet = w.wet(p)
        moves = [(x + dx, y + dy, z) for dx, dy in ((GRID, 0), (-GRID, 0), (0, GRID), (0, -GRID))]
        if wet:
            moves += [(x, y, z + 8), (x, y, z - 8)]
        for n in moves:
            t = None
            if w.free(n):
                t = n if wet and (w.wet(n) or n[2] > z) else w.ground(n)
            else:
                up = (n[0], n[1], n[2] + STEP)
                if w.free(up) and w.free((x, y, z + STEP)):
                    t = w.ground(up)
            if not t:
                continue
            t = snap(t)
            if t in seen:
                continue
            d = door_at(doors, t)
            seen[t] = (p, (d.get('targetname') or d.get('model')) if d else None)
            q.append(t)
            if goal and (t[0] - goal[0][0]) ** 2 + (t[1] - goal[0][1]) ** 2 <= goal[1] ** 2 and abs(t[2] - goal[0][2]) < 72:
                return seen
    return seen


def near(seen, at, radius, dz=64):
    best = None
    for p in seen:
        dd = (p[0] - at[0]) ** 2 + (p[1] - at[1]) ** 2
        if dd <= radius * radius and abs(p[2] - at[2]) < dz and (best is None or dd < best[0]):
            best = (dd, p)
    return best[1] if best else None


def doors_on_way(seen, p):
    out = []
    while p is not None:
        prev, door = seen[p]
        if door and door not in out:
            out.append(door)
        p = prev
    return out[::-1]


def read_plan(path):
    steps = []
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line or line.startswith(('#', '//')):
            continue
        m = re.match(r'(\w+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(\d+)\s+(\d+)\s+"(.*)"', line)
        if m:
            k, x, y, z, r, ref, text = m.groups()
            steps.append((k, (float(x), float(y), float(z)), float(r), int(ref), text))
    return steps


def main():
    b = Bsp(sys.argv[1])
    plan = read_plan(sys.argv[2])
    ents = [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', x)) for x in re.findall(r'\{([^{}]*)\}', b.entities)]
    w = World(b)
    doors = model_boxes(b, ents)

    def origin(e):
        m = e.get('model', '')
        if m.startswith('*'):
            mm = b.models[int(m[1:])]
            return tuple((mm[i] + mm[i + 3]) / 2 for i in range(3))
        return tuple(float(v) for v in e.get('origin', '0 0 0').split())

    def nearest_step(p):
        best = None
        for i, (k, at, r, ref, text) in enumerate(plan):
            d = ((at[0] - p[0]) ** 2 + (at[1] - p[1]) ** 2 + (2 * (at[2] - p[2])) ** 2) ** 0.5
            if best is None or d < best[0]:
                best = (d, i)
        return best

    print('== THINGS ON THE LEVEL, by the plan step nearest them')
    kinds = collections.Counter(e.get('classname', '?') for e in ents)
    print('classes:', ', '.join('%s %d' % kv for kv in sorted(kinds.items())))
    for e in ents:
        c = e.get('classname', '')
        if not (c.startswith(('item_', 'ammo_', 'weapon_', 'holdable_', 'ai_')) or 'secret' in c or 'secret' in ' '.join(e.values()).lower()
                or c in ('trigger_once', 'trigger_multiple') and e.get('spawnflags') and 'secret' in str(e)):
            continue
        if c == 'ai_trigger' or c == 'ai_marker' or c == 'ai_effect':
            continue
        p = origin(e)
        d, i = nearest_step(p)
        extra = ' '.join('%s=%s' % (k, v) for k, v in e.items() if k in ('targetname', 'ainame', 'spawnflags', 'target', 'count', 'model'))
        print(' step %3d (%4.0f off) %-28s at %5.0f %5.0f %5.0f %s' % (i, d, c, p[0], p[1], p[2], extra))

    start = int(sys.argv[3]) if len(sys.argv) > 3 else next(i for i, s in enumerate(plan) if s[0] == 'goal')
    at = plan[start][1]
    print('\n== FROM STEP %d (%s), on foot and swimming, no ladder climbed, every door open' % (start, plan[start][4][:60]))
    seen = flood(w, at, doors)
    print('places reached: %d' % len(seen))
    for i, (k, sat, r, ref, text) in enumerate(plan):
        p = near(seen, sat, max(r, 48), 72)
        if p:
            ds = doors_on_way(seen, p)
            print(' step %3d reached%s :: %s' % (i, (' through doors ' + ', '.join(ds)) if ds else '', text[:70]))
        else:
            print(' step %3d -       :: %s' % (i, text[:70]))

    print('\n== EACH STEP TO THE NEXT (no ladder climbed: "-" where the way is a ladder up, or not found)')
    for i in range(len(plan) - 1):
        a, bb = plan[i][1], plan[i + 1][1]
        s = flood(w, a, doors, limit=40000, goal=(bb, max(plan[i + 1][2], 48)))
        p = near(s, bb, max(plan[i + 1][2], 48), 72)
        print(' %3d -> %3d %s :: %s' % (i, i + 1, 'ok' if p else '- ', plan[i + 1][4][:70]))


if __name__ == '__main__':
    main()

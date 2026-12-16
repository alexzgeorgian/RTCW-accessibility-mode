#!/usr/bin/env python3
"""Every door of a level, as the map has it, and what the level's script
does to it: doors.py BSP AI_SCRIPT. Prints each func_door, its key (locked
-1, or a key item), spawnflags, box, what targets it, and the script lines
that lock, unlock, open or alert it; and every target_lock, trigger and
func_invisible_user that names a door."""
import re, sys, struct
d = open(sys.argv[1], 'rb').read()
o, n = struct.unpack_from('<ii', d, 8); ents_txt = d[o:o + n].decode('latin1')
o, n = struct.unpack_from('<ii', d, 8 + 7 * 8)
models = [struct.unpack_from('<6f4i', d, o + k * 40) for k in range(n // 40)]
ai = open(sys.argv[2], errors='replace').read() if len(sys.argv) > 2 else ''
ents = [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', x)) for x in re.findall(r'\{([^{}]*)\}', ents_txt)]
def box(e):
    m = e.get('model', '')
    if m.startswith('*'):
        mm = models[int(m[1:])]; return '%d %d %d .. %d %d %d' % tuple(mm[:6])
    return e.get('origin', '')
tgt = {}
for e in ents:
    for k in ('target', 'target2', 'target3'):
        if e.get(k): tgt.setdefault(e[k], []).append(e)
lines = ai.splitlines()
def script_mentions(name):
    out = []
    owner = None
    for i, l in enumerate(lines):
        m = re.match(r'^(\w+)\s*$', l)
        if m: owner = m.group(1)
        if re.search(r'\b%s\b' % re.escape(name), l) and not l.strip().startswith('//'):
            out.append('%s:%d %s' % (owner, i + 1, l.strip()))
    return out
for e in ents:
    c = e.get('classname', '')
    if not (c.startswith('func_door') or c in ('target_lock', 'func_invisible_user', 'trigger_once', 'target_script_trigger')):
        continue
    keys = ' '.join('%s=%s' % kv for kv in e.items() if kv[0] not in ('classname', 'origin', 'angle', 'speed', 'lip', 'wait', 'model2', '_minlight'))
    print('%s %s @ %s :: %s' % (c, e.get('model', ''), box(e), keys))
    for t in tgt.get(e.get('targetname', '#'), []):
        print('    <- %s %s @ %s %s' % (t.get('classname'), t.get('targetname', ''), box(t), t.get('model', '')))
    for s in script_mentions(e.get('targetname', '#@#'))[:8]:
        print('    script ' + s)

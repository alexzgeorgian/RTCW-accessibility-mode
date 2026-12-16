#!/usr/bin/env python3
"""Every trigger of a level, and what each plan step's ref is in the map:
triggers.py BSP PLAN. For each entity with a brush model whose class is a
trigger (trigger_*, ai_trigger) or a button: its model, box and keys. Then
each plan step with a ref, and the entity whose model that ref is - or
none, when no entity has it (the plan then waits on nothing there)."""
import re, sys, struct
d = open(sys.argv[1], 'rb').read()
o, n = struct.unpack_from('<ii', d, 8); ents_txt = d[o:o + n].decode('latin1')
o, n = struct.unpack_from('<ii', d, 8 + 7 * 8)
models = [struct.unpack_from('<6f4i', d, o + k * 40) for k in range(n // 40)]
ents = [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', x)) for x in re.findall(r'\{([^{}]*)\}', ents_txt)]
by_model = {}
def box(e):
    m = e.get('model', '')
    if m.startswith('*'):
        mm = models[int(m[1:])]; return '%d %d %d .. %d %d %d' % tuple(mm[:6])
    return e.get('origin', '')
def keys(e):
    return ' '.join('%s=%s' % (k, v) for k, v in e.items() if k not in ('classname', 'model'))
for e in ents:
    m = e.get('model', '')
    if m.startswith('*'):
        by_model[int(m[1:])] = e
print('== TRIGGERS')
for e in ents:
    c = e.get('classname', '')
    if c.startswith('trigger_') and c != 'trigger_aidoor' or c in ('ai_trigger', 'func_invisible_user', 'func_button'):
        print('%-20s %-5s @ %s :: %s' % (c, e.get('model', ''), box(e), keys(e)))
print('== PLAN REFS')
i = 0
for line in open(sys.argv[2], errors='replace'):
    t = line.strip()
    if not t or t.startswith('#') or t.startswith('//'):
        continue
    f = t.split()
    try:
        ref = int(f[5])
    except (IndexError, ValueError):
        ref = 0
    if ref > 0:
        e = by_model.get(ref)
        what = '%s @ %s :: %s' % (e.get('classname'), box(e), keys(e)) if e else 'NO ENTITY with this model'
        print('step %3d %-6s %s %s %s ref *%d -> %s' % (i, f[0], f[1], f[2], f[3], ref, what))
    i += 1

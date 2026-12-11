# Level plan from game data (needs your own RTCW: the .bsp and .ai from its pk3s): the trail (player actionN triggers, in order), the objectives
# they meet, the doors on the level and what opens each one. Usage: analyze.py SHAPE_DIR BSP AI_SCRIPT
import sys, re
sys.path.insert(0, sys.argv[1]); from bsp import Bsp
b = Bsp(sys.argv[2]); ai = open(sys.argv[3], errors='replace').read()
ents = [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', x)) for x in re.findall(r'\{([^{}]*)\}', b.entities)]
def box(e):
    m = e.get('model', '')
    if m.startswith('*'):
        mm = b.models[int(m[1:])]; return [round(v) for v in mm[:6]]
    o = [float(v) for v in e.get('origin', '0 0 0').split()]; return [round(v) for v in o + o]
def mid(bx): return [round((bx[i] + bx[i + 3]) / 2) for i in range(3)]
# AI script blocks: name { ... trigger X { body } }
blocks = {}
for m in re.finditer(r'^(\w+)\s*\n\{(.*?)^\}', ai, re.S | re.M):
    owner, body = m.group(1), m.group(2)
    for t in re.finditer(r'(?:trigger\s+(\w+)|^\s*(\w+)\s*$)\s*\{(.*?)\}', body, re.S | re.M):
        blocks[(owner, t.group(1) or t.group(2))] = t.group(3)
by_tn = {}
for e in ents:
    if e.get('targetname'): by_tn.setdefault(e['targetname'], []).append(e)
    if e.get('ainame'): by_tn.setdefault(e['ainame'], []).append(e)
# Trail
trail = []
for e in ents:
    m = re.match(r'action(\d+)([a-z]?)$', e.get('target', ''))
    if e.get('classname') == 'ai_trigger' and e.get('ainame', 'player') in ('player', '') and m:
        trail.append(((int(m.group(1)), m.group(2)), e['target'], box(e)))
trail.sort()
print('TRAIL')
for n, t, bx in trail:
    body = blocks.get(('player', t), '')
    print(' %-9s at %s box %s :: %s' % (t, mid(bx), bx, ' ; '.join(l.strip() for l in body.strip().splitlines() if l.strip() and not l.strip().startswith('//'))))
# Doors
print('DOORS (shut ones that need something)')
targeters = {}
for e in ents:
    for k in ('target',):
        if e.get(k): targeters.setdefault(e[k], []).append(e)
alerted = {}
for (owner, ev), body in blocks.items():
    for a in re.findall(r'alertentity\s+(\w+)', body): alerted.setdefault(a, []).append('%s/%s' % (owner, ev))
for e in ents:
    c = e.get('classname', '')
    if not c.startswith('func_door') and c != 'func_invisible_user': continue
    tn = e.get('targetname')
    if not tn: continue
    bx = box(e)
    why = []
    for t in targeters.get(tn, []):
        why.append('%s%s at %s' % (t.get('classname'), (' ' + t.get('targetname')) if t.get('targetname') else '', mid(box(t))))
        for u in targeters.get(t.get('targetname', '#'), []):
            why.append('  <- %s at %s' % (u.get('classname'), mid(box(u))))
    for s in alerted.get(tn, []): why.append('script ' + s)
    print(' %s %s %s at %s sf %s :: %s' % (c, e.get('model'), tn, mid(bx), e.get('spawnflags'), ' | '.join(why) or 'NOTHING FOUND'))

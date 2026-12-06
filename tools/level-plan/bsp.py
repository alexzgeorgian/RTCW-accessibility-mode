# Reads a Quake 3 / RTCW .bsp: brushes as (mins, maxs, planes, contents) for a model.
import struct
class Bsp:
    def __init__(s, path):
        d = open(path, 'rb').read(); s.d = d
        L = lambda i: struct.unpack_from('<ii', d, 8 + i * 8)
        po, pl = L(2); s.planes = [struct.unpack_from('<4f', d, po + k * 16) for k in range(pl // 16)]
        so, sl = L(1); s.shaders = [struct.unpack_from('<64sii', d, so + k * 72) for k in range(sl // 72)]
        bo, bl = L(8); s.brushes = [struct.unpack_from('<3i', d, bo + k * 12) for k in range(bl // 12)]
        sdo, sdl = L(9); s.sides = [struct.unpack_from('<2i', d, sdo + k * 8) for k in range(sdl // 8)]
        mo, ml = L(7); s.models = [struct.unpack_from('<6f4i', d, mo + k * 40) for k in range(ml // 40)]
        eo, el = L(0); s.entities = d[eo:eo + el].decode('latin1')
    def model_brushes(s, m, mask=1 | 0x10000, offset=(0, 0, 0)):
        out = []
        fb, nb = s.models[m][8], s.models[m][9]
        for bi in range(fb, fb + nb):
            fs, ns, sh = s.brushes[bi]; cont = s.shaders[sh][2]
            if not cont & mask: continue
            pls = []; lo = [-1e9] * 3; hi = [1e9] * 3
            for k in range(fs, fs + ns):
                nx, ny, nz, dd = s.planes[s.sides[k][0]]
                dd2 = dd + nx * offset[0] + ny * offset[1] + nz * offset[2]
                pls.append((nx, ny, nz, dd2))
                for a, n in enumerate((nx, ny, nz)):
                    if n == 1: hi[a] = dd2
                    if n == -1: lo[a] = -dd2
            out.append((lo, hi, pls, cont, s.shaders[sh][0].split(b'\0')[0].decode()))
        return out
def inside(b, p):
    lo, hi, pls = b[0], b[1], b[2]
    if not (lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1] and lo[2] <= p[2] <= hi[2]): return False
    return all(nx * p[0] + ny * p[1] + nz * p[2] - dd <= 0 for nx, ny, nz, dd in pls)

# 마법 접두/접미사: 붙을 수 있는 아이템 종류(itype/etype)와 속성 코드(modNcode)를 모드 값으로. 순서대로 맞춤.
import struct, sys
VAN, F, MODF, INBIN, OUT = sys.argv[1:6]
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if any(r) and r[0] != 'Expansion']
def rr(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
h, it = rr(VAN + '/itemtypes.txt'); ci = h.index('Code'); T = {x[ci]: i for i, x in enumerate(it) if x[ci]}
h, pr = rr(VAN + '/properties.txt'); P = {x[0].lower(): i for i, x in enumerate(pr)}
vh, vr = rows(VAN + '/' + F + '.txt'); mh, mr = rows(MODF)
vb = open(VAN + '/' + F + '.bin', 'rb').read(); n = struct.unpack_from('<I', vb)[0]; sz = (len(vb) - 4) // n
d = bytearray(open(INBIN, 'rb').read())
B = [vb[4 + i * sz: 4 + (i + 1) * sz] for i in range(n)]
def find(col, M, w, empty):
    vals = [M.get(r[vh.index(col)], None) if r[vh.index(col)] else empty for r in vr]
    f = '<H' if w == 2 else '<i'
    hits = [o for o in range(0, sz - w + 1) if all(v is None or struct.unpack_from(f, b, o)[0] == v for v, b in zip(vals, B))]
    return hits
IT = ['itype%d' % i for i in range(1, 8) if 'itype%d' % i in vh]; ET = ['etype%d' % i for i in range(1, 6) if 'etype%d' % i in vh]
off = {}
for c in IT + ET:
    hs = find(c, T, 2, 0); off[c] = hs; 
for c in ('mod1code', 'mod2code', 'mod3code'):
    off[c] = find(c, {k: v for k, v in P.items()}, 4, -1) if False else None
# itype 들은 연속된 칸이라 첫 칸 기준으로 정리
base_i = min(off[IT[0]]); base_e = min(off[ET[0]])
print('itype 시작', base_i, 'etype 시작', base_e, {c: off[c][:3] for c in IT + ET})
ch = skip = 0
for i, (r, m) in enumerate(zip(vr, mr)):
    g = dict(zip(mh, m))
    ty = [g[c] for c in IT if g[c]]; et = [g[c] for c in ET if g[c]]
    if any(t not in T for t in ty + et): skip += 1; continue
    o = 4 + i * sz; old = bytes(d[o:o + sz])
    for k in range(len(IT)): struct.pack_into('<H', d, o + base_i + 2 * k, T[ty[k]] if k < len(ty) else 0)
    for k in range(len(ET)): struct.pack_into('<H', d, o + base_e + 2 * k, T[et[k]] if k < len(et) else 0)
    ch += bytes(d[o:o + sz]) != old
open(OUT, 'wb').write(d); print(F, '종류 바뀐 행', ch, '모드 전용 종류라 건너뜀', skip)

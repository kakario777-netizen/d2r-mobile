# 숫자 칸 덮어쓰기: 원본 txt와 bin을 대조해 칸 위치를 자동으로 찾고, 모드 txt의 숫자를 같은 키 행에 써 넣음.
# 사용: numpatch.py <원본txt> <원본bin> <모드txt> <출력bin> <키칸> <칸1,칸2,...> [--append]
#   --append: 모드에만 있는 행을 마지막 행을 본떠 뒤에 추가(키 순서대로; monlvl 같은 단순 표용)
import struct, sys
VT, VB, MT, OUT, KEY, COLS = sys.argv[1:7]; APPEND = '--append' in sys.argv
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    if KEY == '#':   # 순서대로 맞춤(이름 빈 줄도 행으로 침)
        return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if any(r) and r[0] != 'Expansion']
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
def num(s):
    try: return int(float(s))
    except: return 0
vh, vr = rows(VT); mh, mr = rows(MT)
d = bytearray(open(VB, 'rb').read()); n = struct.unpack_from('<I', d)[0]; sz = (len(d) - 4) // n
assert n == len(vr), (n, len(vr))
B = [d[4 + i * sz: 4 + (i + 1) * sz] for i in range(n)]
FM = {1: '<b', 2: '<h', 4: '<i'}; FU = {1: '<B', 2: '<H', 4: '<I'}
def locate(col):
    vals = [num(r[vh.index(col)]) for r in vr]
    if not any(vals): return None
    best = []
    for w in (4, 2, 1):
        for o in range(0, sz - w + 1):
            for f in (FM[w], FU[w]):
                if all(struct.unpack_from(f, b, o)[0] == v for v, b in zip(vals, B)):
                    best.append((o, w, f)); break
    if not best: return None
    offs = {o for o, w, f in best}
    if len(offs) > 1:   # 같은 값이 다른 칸에도 있으면 가장 넓은 폭이 맞는 첫 칸
        top = max(w for o, w, f in best); best = [x for x in best if x[1] == top]
        if len({o for o, w, f in best}) > 1: return 'ambig'
    return best[0]
loc = {}
for c in COLS.split(','):
    if '=' in c:   # 직접 지정: 칸이름=위치:폭
        c, _, ow = c.partition('='); q = ow.split(':'); o, w = int(q[0]), int(q[1]); l = (o, w, FU[w] if q[2:] == ['u'] else FM[w])
    else: l = locate(c)
    loc[c] = l
    print(c, l)
mk = {}
if KEY == '#':
    for i, r in enumerate(mr): r.append(str(i)); mk[str(i)] = r
    for i, r in enumerate(vr): r.append(str(i))
    vh = vh + ['#']; mh = mh + ['#']
else:
    for r in mr: mk.setdefault(r[mh.index(KEY)], r)
ch = 0
def write(b, g, h):
    global ch
    for c, l in loc.items():
        if not l or l == 'ambig' or c not in h: continue
        raw = g[h.index(c)].strip()
        try: float(raw)
        except ValueError:
            if raw: continue   # 글자 값(스킬 이름 등)은 건드리지 않음
        o, w, f = l; v = num(raw)
        lo, hi = (-(1 << (8 * w - 1)), (1 << (8 * w - 1)) - 1) if f == FM[w] else (0, (1 << (8 * w)) - 1)
        v = max(lo, min(hi, v))
        if struct.unpack_from(f, b, o)[0] != v: struct.pack_into(f, b, o, v); ch += 1
out = []
for i, r in enumerate(vr):
    b = bytearray(B[i]); m = mk.get(r[vh.index(KEY)])
    if m: write(b, m, mh)
    out.append(bytes(b))
if APPEND:
    vk = {r[vh.index(KEY)] for r in vr}
    for r in mr:
        if r[mh.index(KEY)] in vk: continue
        b = bytearray(out[-1]); write(b, r, mh); out.append(bytes(b))
open(OUT, 'wb').write(struct.pack('<I', len(out)) + b''.join(out))
print('바뀐 칸', ch, '행', len(out))

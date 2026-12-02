# 유니크 uniqueitems.txt -> uniqueitems.bin (348바이트). 원본 순서 유지 + 새 유니크는 뒤에 추가.
# 원본에 없는 기본 아이템을 쓰는 유니크는 뺌, 원본에 없는 속성은 그 줄만 뺌, 모드 전용 그림은 기본 아이템 그림으로.
import struct, sys
VAN, MOD, BIN, OUT = sys.argv[1:5]
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from parmap import ParMap
PM = ParMap(VAN, _os.environ.get('YG_MODX', '/tmp/ymod/x/data/global/excel'))   # 엽굵 스킬·몬스터 번호 → 이 게임 번호(없으면 그 속성 뺌)
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
h, pr = rows(VAN + '/properties.txt'); P = {x[0].lower(): i for i, x in enumerate(pr)}
h, sk = rows(VAN + '/skills.txt'); S = {x[0].lower(): i for i, x in enumerate(sk)}
CODES = set(); GFX = set()
for f in ('weapons', 'armor', 'misc'):
    h, r = rows(VAN + '/' + f + '.txt'); c = h.index('code')
    for x in r:
        CODES.add(x[c])
        for k in ('invfile', 'uniqueinvfile', 'setinvfile', 'flippyfile'):
            if k in h and x[h.index(k)]: GFX.add(x[h.index(k)])
COL = ['whit', 'lgry', 'dgry', 'blac', 'lblu', 'dblu', 'cblu', 'lred', 'dred', 'cred', 'lgrn', 'dgrn', 'cgrn', 'lyel', 'dyel', 'lgld', 'dgld', 'lpur', 'dpur', 'oran', 'bwht']
def col(s): return COL.index(s) if s in COL else 0xff
def num(s, d=0):
    try: return int(float(s))
    except: return d
def sstr(b, o, n, s):
    b[o:o + n] = bytes(n); k = s.encode('latin1', 'replace')[:n - 1]; b[o:o + len(k)] = k
class Bad(Exception): pass
def blank():
    b = bytearray(348); b[60] = b[61] = 0xff; struct.pack_into('<i', b, 144, -1)
    for k in range(12): struct.pack_into('<i', b, 152 + 16 * k, -1)
    return b
def enc(h, r, tpl, gfxok):
    g = dict(zip(h, r)); b = bytearray(tpl)
    if g['code'] and g['code'] not in CODES: raise Bad('code')
    sstr(b, 2, 34, g['index']); struct.pack_into('<H', b, 36, num(g['version']))
    b[40:44] = (g['code'] + '    ')[:4].encode()
    fl = (1 if num(g['spawnable']) else 0) | (8 if num(g['disableChronicle']) else 0) | (2 if num(g['nolimit']) else 0) | (4 if num(g['disabled']) else 0)
    struct.pack_into('<I', b, 44, fl); struct.pack_into('<I', b, 48, num(g['carry1'])); struct.pack_into('<I', b, 52, num(g['rarity']))
    struct.pack_into('<HH', b, 56, num(g['lvl']), num(g['lvl req']))
    b[60] = col(g['chrtransform']); b[61] = col(g['invtransform'])
    for o, k in ((62, 'flippyfile'), (94, 'invfile')):
        if gfxok(g[k]): sstr(b, o, 32, g[k])
    struct.pack_into('<ii', b, 128, num(g['cost mult']), num(g['cost add']))
    struct.pack_into('<hh', b, 140, num(g['firstLadderSeason']), num(g['lastLadderSeason']))
    struct.pack_into('<i', b, 148, num(g['dropsfxframe']))
    for i in range(1, 13):
        c = g['prop%d' % i].lower(); par = g['par%d' % i]
        pv = PM.fix(c, par)
        if pv is None: struct.pack_into('<iiii', b, 136 + 16 * i, -1, 0, 0, 0); continue   # 신규 스킬(포기)을 부르는 속성은 뺌
        struct.pack_into('<iiii', b, 136 + 16 * i, P.get(c, -1), pv, num(g['min%d' % i]), num(g['max%d' % i]))
    struct.pack_into('<I', b, 344, num(g['diablocloneweight']))
    return bytes(b)
van = open(BIN, 'rb').read(); vn = struct.unpack_from('<I', van)[0]
vrec = [van[4 + i * 348: 4 + (i + 1) * 348] for i in range(vn)]
vh, vr = rows(VAN + '/uniqueitems.txt')
bad = 0
for i, r in enumerate(vr):
    try: e = enc(vh, r, vrec[i], lambda s: True)
    except Bad: e = None
    if e != vrec[i]:
        bad += 1
        if bad < 6: print(i, r[0], e and [k for k in range(348) if e[k] != vrec[i][k]][:12])
print('원본 재현 불일치', bad, '/', vn)
if OUT == '-': sys.exit()
mh, mr = rows(MOD); mk = {}
for r in mr: mk.setdefault(r[0], r)
out = []; ch = 0
for i, r in enumerate(vr):
    m = mk.get(r[0]); e = None
    try: same = enc(vh, r, vrec[i], lambda s: True) == vrec[i]
    except Bad: same = False
    if same and m and m[mh.index('code')] == r[vh.index('code')]:
        try: e = enc(mh, m, vrec[i], lambda s: s in GFX); ch += e != vrec[i]
        except Bad: e = None
    out.append(e or vrec[i])
vk = {r[0] for r in vr}; add = skip = 0; added = []
for r in mr:
    if r[0] in vk: continue
    try: out.append(enc(mh, r, blank(), lambda s: s in GFX)); add += 1; added.append(r)
    except Bad: skip += 1
open(OUT, 'wb').write(struct.pack('<I', len(out)) + b''.join(out))
import os
if os.environ.get('YG_UNIQ_TXT'):   # 큐브 변환기가 새 유니크 이름 → 번호를 알 수 있게 확장 txt(원본 + 추가된 줄, 같은 순서)
    with open(os.environ['YG_UNIQ_TXT'], 'w', encoding='latin1', newline='') as w:
        w.write(open(VAN + '/uniqueitems.txt', encoding='latin1', newline='').read().rstrip('\r\n') + '\r\n')
        for r in added: w.write('\t'.join(r[mh.index(c)] if c in mh else '' for c in vh) + '\r\n')
print('원본 유니크 수치 변경', ch, '추가', add, '못넣음', skip, '총', len(out))

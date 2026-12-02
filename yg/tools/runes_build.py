# 룬워드 runes.txt -> runes.bin (232바이트 레코드). 원본 순서 유지 + 새 룬워드는 뒤에 추가.
# 원본에 없는 룬/종류가 있으면 그 룬워드는 뺌, 원본에 없는 속성은 그 줄만 뺌.
import struct, sys
VAN, MOD, BIN, OUT = sys.argv[1:5]   # 원본 txt 폴더, 모드 runes.txt, 원본 runes.bin, 출력
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from parmap import ParMap
PM = ParMap(VAN, _os.environ.get('YG_MODX', '/tmp/ymod/x/data/global/excel'))   # 엽굵 스킬·몬스터 번호 → 이 게임 번호(없으면 그 속성 뺌)
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
h, it = rows(VAN + '/itemtypes.txt'); ci = h.index('Code'); T = {x[ci]: i for i, x in enumerate(it) if x[ci]}
h, pr = rows(VAN + '/properties.txt'); P = {x[0]: i for i, x in enumerate(pr)}
h, sk = rows(VAN + '/skills.txt'); S = {x[0].lower(): i for i, x in enumerate(sk)}
I = {}; n = 0
for f in ('weapons', 'armor', 'misc'):
    h, r = rows(VAN + '/' + f + '.txt'); c = h.index('code')
    for x in r: I.setdefault(x[c], n); n += 1
def num(s, d=0):
    try: return int(float(s))
    except: return d
def enc(h, r):
    g = dict(zip(h, r)); b = bytearray(232)
    k = g['Name'].encode('latin1')[:63]; b[0:len(k)] = k
    struct.pack_into('<hh', b, 64, num(g['firstLadderSeason']), num(g['lastLadderSeason']))
    b[68] = 1 if num(g['complete']) else 0
    b[228] = 1 if num(g['disallowCraftingInLadder']) else 0; b[229] = 1 if num(g['disallowCraftingInNonLadder']) else 0
    ty = [g['itype%d' % i] for i in range(1, 7) if g['itype%d' % i]]
    if any(t not in T for t in ty): ty = [t for t in ty if t in T]
    if g['complete'] and not ty: return None
    for i, t in enumerate(ty): struct.pack_into('<H', b, 74 + 2 * i, T[t])
    ety = [T[g['etype%d' % i]] for i in range(1, 4) if g['etype%d' % i] in T]
    for i, t in enumerate(ety): struct.pack_into('<H', b, 86 + 2 * i, t)
    for i in range(6):
        c = g['Rune%d' % (i + 1)]
        if c and c not in I: return None
        struct.pack_into('<i', b, 92 + 4 * i, I[c] if c else -1)
    j = 0
    for i in range(1, 8):
        c = g['T1Code%d' % i]
        if not c or c not in P: continue
        par = g['T1Param%d' % i]
        pv = PM.fix(c, par)   # 스킬 이름·번호 → 이 게임 스킬 번호
        if pv is None: continue
        struct.pack_into('<iiii', b, 116 + 16 * j, P[c], pv, num(g['T1Min%d' % i]), num(g['T1Max%d' % i])); j += 1
    if g['complete'] and (j == 0 or all(g['T1Code%d' % i] in ('', 'reversalrune') for i in range(1, 8))): return None   # 역순 룬워드(역순 표시 능력치만)는 전처럼 뺌   # 속성이 하나도 안 남으면(모드 전용 속성뿐, 예: 룬 역순 빼기) 넣지 않음
    for k2 in range(j, 7): struct.pack_into('<i', b, 116 + 16 * k2, -1)
    return bytes(b)
van = open(BIN, 'rb').read(); vn = struct.unpack_from('<I', van)[0]
vrec = [van[4 + i * 232: 4 + (i + 1) * 232] for i in range(vn)]
vh, vr = rows(VAN + '/runes.txt')
# 원본 그대로 다시 만들어 보기
bad = sum(enc(vh, r) != vrec[i] for i, r in enumerate(vr))
print('원본 재현 불일치', bad, '/', vn)
mh, mr = rows(MOD)
mk = {}
for r in mr: mk.setdefault(r[0], r)
out = []; kept = 0
for i, r in enumerate(vr):
    m = mk.get(r[0]); e = enc(mh, m) if m else None
    out.append(e if e else vrec[i]); kept += e is not None
vk = {r[0] for r in vr}; add = skip = 0
for r in mr:
    if r[0] in vk: continue
    e = enc(mh, r)
    if e: out.append(e); add += 1
    else: skip += 1
open(OUT, 'wb').write(struct.pack('<I', len(out)) + b''.join(out))
print('원본행 모드값', kept, '추가', add, '못넣음', skip, '총', len(out))

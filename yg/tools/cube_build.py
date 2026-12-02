# 큐브 조합 cubemain.txt -> cubemain.bin (344바이트 레코드). 원본 순서 유지 + 새 조합은 뒤에 추가.
# 원본 데이터에 없는 아이템/종류/속성을 쓰는 조합은 뺌.
import struct, sys
VAN, MOD, BIN, OUT = sys.argv[1:5]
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
U = {}
for f, qq in (('uniqueitems', 7), ('setitems', 5)):
    h, r = rows(VAN + '/' + f + '.txt'); c = h.index('code') if 'code' in h else h.index('item')
    for i, x in enumerate(r): U.setdefault(x[0], (i + 1, x[c], qq))
Q = {'low': 1, 'nor': 2, 'hiq': 3, 'mag': 4, 'set': 5, 'rar': 6, 'uni': 7, 'crf': 8, 'tmp': 9}
FIN = {'nos': 4, 'sock': 8, 'eth': 0x10, 'noe': 0x20, 'upg': 0x80, 'bas': 0x100, 'exc': 0x200, 'eli': 0x400, 'nru': 0x800}
FOUT = {'mod': 1, 'sock': 2, 'eth': 4, 'uns': 0x10, 'rem': 0x20, 'reg': 0x40, 'exc': 0x80, 'eli': 0x100, 'rep': 0x200, 'rch': 0x400}
SPECIAL = {'Cow Portal': 1, 'Pandemonium Portal': 2, 'Pandemonium Finale Portal': 3, 'Red Portal': 4}
class Bad(Exception): pass
def num(s, d=0):
    try: return int(float(s))
    except: return d
def parts(s): return [p.strip() for p in s.strip().strip('"').split(',') if p.strip()]
def enc_in(s):
    p = parts(s); b = bytearray(8)
    if not p: return bytes(b)
    code, fl, idx, uid, q, qty = p[0], 0, 0, 0, 0, 0
    if code == 'any': fl, idx = 1, 0xffff
    elif code in T: fl, idx = 2, T[code]
    elif code in I: fl, idx = 1, I[code]
    elif code in U and U[code][1] in I: fl, idx, uid, q = 0x41, I[U[code][1]], U[code][0], U[code][2]   # 이름으로 지정한 유니크/세트
    else: raise Bad('in ' + code)
    for x in p[1:]:
        k, _, v = x.partition('=')
        if k in Q: q = Q[k]
        elif k in FIN: fl |= FIN[k]
        elif k == 'qty': qty = num(v)
        else: raise Bad('inflag ' + x)
    struct.pack_into('<HHHBB', b, 0, fl, idx, uid, q, qty); return bytes(b)
def enc_out(g, pre, rowi):
    b = bytearray(89); s = g['output ' + pre] if pre else g['output']
    p = parts(s)
    for k in range(5): struct.pack_into('<i', b, 29 + 12 * k, -1)
    if not p: return bytes(b)
    if pre == '': struct.pack_into('<I', b, 0, rowi)
    code = p[0]; fl = item = uid = q = qty = lv12 = 0
    if code in SPECIAL: ty = SPECIAL[code]
    elif code == 'usetype': ty = 0xff
    elif code == 'useitem': ty = 0xfe
    elif code in I: ty, item = 0xfc, I[code]
    elif code in T: ty, item = 0xfd, T[code]
    elif code in U and U[code][1] in I: ty, fl, item, uid, q = 0xfc, 8, I[U[code][1]], U[code][0], U[code][2]
    else: raise Bad('out ' + code)
    pres = []; sufs = []
    p = [p[0]] + [('qty=' + p[i + 1] if x == 'qty' and i + 1 < len(p) and p[i + 1].isdigit() else x) for i, x in enumerate(p[1:], 1) if not (x.isdigit() and p[i - 1] == 'qty')]   # "qty,5" 같은 표기도 받음
    for x in p[1:]:
        k, _, v = x.partition('=')
        if k in Q: q = Q[k]
        elif k in FOUT:
            fl |= FOUT[k]
            if k == 'sock' and v: qty = num(v)
        elif k == 'qty': qty = num(v)
        elif k == 'lvl': lv12 = num(v)
        elif k == 'pre': pres.append(num(v))
        elif k == 'suf': sufs.append(num(v))
        else: raise Bad('outflag ' + x)
    struct.pack_into('<HHHBBBB', b, 4, fl, item, uid, q, qty, lv12, ty)
    k0 = (pre + ' ') if pre else ''
    b[14] = num(g[k0 + 'lvl']) & 0xff; b[15] = num(g[k0 + 'plvl']) & 0xff; b[16] = num(g[k0 + 'ilvl']) & 0xff
    for i, v in enumerate(pres[:3]): struct.pack_into('<H', b, 17 + 2 * i, v)
    for i, v in enumerate(sufs[:3]): struct.pack_into('<H', b, 23 + 2 * i, v)
    j = 0
    for m in range(1, 6):
        c = g['%smod %d' % (k0, m)]
        if not c: continue
        if c not in P: continue   # 엽굵 PC 전용 속성(도감 개수 등)은 빼고 나머지 속성만 붙임
        par = g['%smod %d param' % (k0, m)]
        pv = PM.fix(c, par)
        if pv is None: continue   # 신규 스킬(포기)을 부르는 속성만 뺌
        struct.pack_into('<iHhhH', b, 29 + 12 * j, P[c], pv & 0xffff, num(g['%smod %d min' % (k0, m)]), num(g['%smod %d max' % (k0, m)]), num(g['%smod %d chance' % (k0, m)]))
        j += 1
    return bytes(b)
def enc(h, r, rowi):
    g = dict(zip(h, r)); b = bytearray(344)
    cl = g['class']
    CL = {'ama': 0, 'sor': 1, 'nec': 2, 'pal': 3, 'bar': 4, 'dru': 5, 'ass': 6, 'war': 7}
    b[0] = 1 if num(g['enabled']) else 0; b[1] = num(g['min diff']); b[2] = CL.get(cl, 0xff); b[3] = num(g['op'])
    struct.pack_into('<iihhhh', b, 4, num(g['param']), num(g['value']), num(g['numinputs']), num(g['version']), num(g['firstLadderSeason']), num(g['lastLadderSeason']))
    for i in range(7): b[20 + 8 * i: 28 + 8 * i] = enc_in(g['input %d' % (i + 1)])
    for i, pre in enumerate(('', 'b', 'c')):
        if pre and not g['output ' + pre]:
            o = bytearray(89)
            for k in range(5): struct.pack_into('<i', o, 29 + 12 * k, -1)
        else: o = enc_out(g, pre, rowi)
        b[76 + 89 * i: 165 + 89 * i] = o
    return bytes(b)
van = open(BIN, 'rb').read(); vn = struct.unpack_from('<I', van)[0]
vrec = [van[4 + i * 344: 4 + (i + 1) * 344] for i in range(vn)]
vh, vr = rows(VAN + '/cubemain.txt')
bad = 0
for i, r in enumerate(vr):
    try: e = enc(vh, r, i)
    except Bad as x: e = None; print('원본 실패', i, x)
    if e != vrec[i]:
        bad += 1
        if bad <= 8 and e: print(i, r[0][:50], [k for k in range(344) if e[k] != vrec[i][k]][:10])
print('원본 재현 불일치', bad, '/', vn)
if OUT == '-': sys.exit()
mh, mr = rows(MOD)
vset = {}
for i, r in enumerate(vr): vset.setdefault(tuple(r), i)
out = list(vrec); add = skip = 0
from collections import Counter; why = Counter()
vkeys = {tuple(r[1:]) for r in vr}
for r in mr:
    if tuple(r[1:]) in vkeys: continue
    try: out.append(enc(mh, r, len(out))); add += 1
    except Bad as x: skip += 1; why[str(x)] += 1
open(OUT, 'wb').write(struct.pack('<I', len(out)) + b''.join(out))
print('추가', add, '못넣음', skip, '총', len(out), why.most_common(12))

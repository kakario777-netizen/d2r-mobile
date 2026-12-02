# 세트 아이템 setitems.bin(460바이트)에 모드 수치만 덮어씀(능력치·레벨·희귀도). 새 세트는 sets 표가 필요해서 안 넣음.
import struct, sys
VAN, MOD, BIN, OUT = sys.argv[1:5]
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from parmap import ParMap
PM = ParMap(VAN, _os.environ.get('YG_MODX', '/tmp/ymod/x/data/global/excel'))   # 엽굵 스킬·몬스터 번호 → 이 게임 번호(없으면 그 속성 뺌)
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
h, pr = rows(VAN + '/properties.txt'); P = {x[0].lower(): i for i, x in enumerate(pr)}
h, sk = rows(VAN + '/skills.txt'); S = {x[0].lower(): i for i, x in enumerate(sk)}
def num(s, d=0):
    try: return int(float(s))
    except: return d
SLOTS = [('prop%d' % i, 'par%d' % i, 'min%d' % i, 'max%d' % i) for i in range(1, 10)] + \
        [('aprop%d%s' % (i, s), 'apar%d%s' % (i, s), 'amin%d%s' % (i, s), 'amax%d%s' % (i, s)) for i in range(1, 6) for s in 'ab']
def enc(h, r, tpl):
    g = dict(zip(h, r)); b = bytearray(tpl)
    struct.pack_into('<HHI', b, 52, num(g['lvl']), num(g['lvl req']), num(g['rarity']))
    struct.pack_into('<ii', b, 60, num(g['cost mult']), num(g['cost add']))
    for k, (pc, pa, mi, ma) in enumerate(SLOTS):
        par = g[pa]; pv = PM.fix(g[pc], par)
        if pv is None: struct.pack_into('<iiii', b, 152 + 16 * k, -1, 0, 0, 0); continue   # 이 게임에 없는 스킬·몬스터
        struct.pack_into('<iiii', b, 152 + 16 * k, P.get(g[pc].lower(), -1), pv, num(g[mi]), num(g[ma]))
    return bytes(b)
van = open(BIN, 'rb').read(); vn = struct.unpack_from('<I', van)[0]
vrec = [van[4 + i * 460: 4 + (i + 1) * 460] for i in range(vn)]
vh, vr = rows(VAN + '/setitems.txt'); mh, mr = rows(MOD); mk = {r[0]: r for r in mr}
ok = [enc(vh, r, vrec[i]) == vrec[i] for i, r in enumerate(vr)]
print('원본 재현', sum(ok), '/', vn)
out = []; ch = 0
for i, r in enumerate(vr):
    m = mk.get(r[0]); e = vrec[i]
    if ok[i] and m and m[mh.index('item')] == r[vh.index('item')]: e = enc(mh, m, vrec[i]); ch += e != vrec[i]
    out.append(e)
open(OUT, 'wb').write(struct.pack('<I', len(out)) + b''.join(out)); print('수치 변경', ch)

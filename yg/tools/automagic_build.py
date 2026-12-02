# automagic.bin(140B/줄, 마법 접사와 같은 구조): 원본 44줄 그대로 + 모드의 새 줄(새 무기·방어구 바탕의 'auto prefix' 그룹 300~ 등) 덧붙임.
# 줄 구조: 0 이름 char[32] | 34 version h | 36/52/68 mod 1~3 (속성 번호 i, param i, min i, max i) | 84 spawnable h | 86 transformcolor B
#          88 level i | 92 group i | 96 maxlevel i | 100 rare B | 101 levelreq B | 102 classspecific B | 103 class B | 104 classlevelreq h
#          106 itype1~7 H | 120 etype1~5 H | 130 frequency h | 132 multiply i | 136 add i  (원본 재현 검사로 확인)
# 사용: automagic_build.py <원본 txt 폴더> <확장 txt 폴더(/tmp/tbx: 새 종류·새 속성 포함)> <모드 excel 폴더> <RomFS> <출력 폴더>
#   automagic: 원본 줄 + 모드 새 줄 / magicprefix·magicsuffix: 모드 표 전체를 다시 만듦(같은 인코더, 각 표 원본 재현 검사)
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_path as P
VAN, TBX, MODX, ROM, OUTD = sys.argv[1:6]
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from parmap import ParMap
PM = ParMap(TBX, _os.environ.get('YG_MODX', '/tmp/ymod/x/data/global/excel'))   # 엽굵 스킬·몬스터 번호 → 이 게임 번호(없으면 그 속성 뺌)
R = 140
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1') if l.strip()]
    h = L[0]; return h, [r + [''] * (len(h) - len(r)) for r in L[1:] if r[0] != 'Expansion']
num = lambda s: int(float(s)) if s.strip() else 0
th, tr = rows(TBX + '/itemtypes.txt'); T = {x[th.index('Code')]: i for i, x in enumerate(tr) if x[th.index('Code')]}
sh, sr = rows(TBX + '/skills.txt'); SK = {x[0].lower(): i for i, x in enumerate(sr)}
ph, pr = rows(TBX + '/properties.txt'); PR = {x[0].lower(): i for i, x in enumerate(pr)}
gh, gr = rows(VAN + '/propertygroups.txt'); PR.update({x[0].lower(): 0x10000 + i for i, x in enumerate(gr)})   # 속성 묶음 = 65536 + 번호
vb = P.read(ROM, 'data/global/excel/magicprefix.bin'); vh, vr = rows(VAN + '/magicprefix.txt'); vn = struct.unpack_from('<I', vb)[0]
def learn(col, off):   # 문자열 → 바이트: 원본 접두사·접미사 두 표에서 배움
    m = {}
    for TB in ('magicprefix', 'magicsuffix'):
        b_ = P.read(ROM, 'data/global/excel/%s.bin' % TB); h_, r_ = rows(VAN + '/%s.txt' % TB)
        for i, x in enumerate(r_[:struct.unpack_from('<I', b_)[0]]): m.setdefault(x[h_.index(col)], b_[4 + i * R + off])
    return m
LC = {'transformcolor': (86, learn('transformcolor', 86)), 'classspecific': (102, learn('classspecific', 102)), 'class': (103, learn('class', 103))}
def enc(h, r):
    g = dict(zip(h, r)); b = bytearray(R)
    nm = g['Name'].encode('latin1')[:31]; b[0:len(nm)] = nm
    struct.pack_into('<h', b, 34, num(g['version']))
    for k in range(3):
        c = g['mod%dcode' % (k + 1)].lower(); pa = g['mod%dparam' % (k + 1)].strip()
        pv = PM.fix(c, pa) if c else 0   # 스킬 이름·번호 → 이 게임 번호, 없으면 이 속성 뺌
        if pv is None: c = ''; pv = 0
        struct.pack_into('<iiii', b, 36 + 16 * k, PR.get(c, -1) if c else -1, pv if c else 0, num(g['mod%dmin' % (k + 1)]) if c else 0, num(g['mod%dmax' % (k + 1)]) if c else 0)
    struct.pack_into('<h', b, 84, num(g['spawnable']))
    for c, (o, m) in LC.items(): b[o] = m.get(g[c], m.get('', 0))
    struct.pack_into('<iii', b, 88, num(g['level']), num(g['group']), num(g['maxlevel']))
    b[100] = num(g['rare']); b[101] = min(255, num(g['levelreq'])); struct.pack_into('<h', b, 104, num(g['classlevelreq']))
    for k in range(7): struct.pack_into('<H', b, 106 + 2 * k, T.get(g.get('itype%d' % (k + 1), '')[:4], 0))
    for k in range(5): struct.pack_into('<H', b, 120 + 2 * k, T.get(g.get('etype%d' % (k + 1), '')[:4], 0))
    struct.pack_into('<hii', b, 130, num(g['frequency']), num(g['multiply']), num(g['add']))
    return bytes(b)
for TB in ('magicprefix', 'magicsuffix'):
    xb = P.read(ROM, 'data/global/excel/%s.bin' % TB); xh, xr = rows(VAN + '/%s.txt' % TB); xn = struct.unpack_from('<I', xb)[0]
    bad = [(i, xr[i][0]) for i in range(xn) if enc(xh, xr[i]) != xb[4 + i * R:4 + (i + 1) * R]]
    print('%s 원본 재현 불일치 %d / %d' % (TB, len(bad), xn), bad[:4])
    mh, mr = rows(MODX + '/%s.txt' % TB)
    open('%s/%s.bin' % (OUTD, TB), 'wb').write(struct.pack('<I', len(mr)) + b''.join(enc(mh, r) for r in mr))
    print('%s 모드 표 %d줄로 다시 만듦' % (TB, len(mr)))
_unused = [(i, vr[i][0], [k for k in range(R) if enc(vh, vr[i])[k] != vb[4 + i * R + k]][:6]) for i in range(vn) if enc(vh, vr[i]) != vb[4 + i * R:4 + (i + 1) * R]]
ab = P.read(ROM, 'data/global/excel/automagic.bin'); an = struct.unpack_from('<I', ab)[0]
mh, mr = rows(MODX + '/automagic.txt')
skip = [r[0] for r in mr[an:] if any(r[mh.index(c)] and r[mh.index(c)][:4] not in T for c in mh if c.startswith(('itype', 'etype')))]
new = [enc(mh, r) for r in mr[an:]]
open(OUTD + '/automagic.bin', 'wb').write(struct.pack('<I', an + len(new)) + ab[4:4 + an * R] + b''.join(new))
print('automagic 원본 %d + 새 %d줄 (모르는 종류 있는 줄 %d)' % (an, len(new), len(skip)))

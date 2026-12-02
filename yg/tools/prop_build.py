# properties.bin(48B/줄) 에 모드의 새 속성(poke·doll·onlyoneitem·gembag_allgem·color-dye …)을 모드 순서대로 덧붙이고,
# 유니크·큐브·룬워드 빌더가 새 속성 코드를 알아보도록 확장 properties.txt 를 씀(빌더는 'Expansion' 줄을 뺀 줄 순서 = bin 번호).
# 줄 구조: +0 u16 번호, +2 set×7(B), +10 val×7(h), +24 func×7(B), +32 stat×7(H, 없음 ffff), +46 uiRangeType(H)
# 사용: prop_build.py <원본 txt 폴더(/tmp/tb)> <모드 properties.txt> <확장 itemstatcost.txt> <RomFS> <출력 bin> <확장 properties.txt 출력>
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_path as P
VAN, MODT, ISC, ROM, OUTB, EXT = sys.argv[1:7]
R = 48
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1') if l.strip()]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:]]
ih, ir = rows(ISC); STAT = {r[0]: int(r[ih.index('*ID')]) for r in ir if r[ih.index('*ID')].strip().isdigit()}
for i, r in enumerate(ir): STAT.setdefault(r[0], i)
def enc(h, r, idx):
    g = dict(zip(h, r)); n = lambda c: int(g.get(c) or 0)
    b = bytearray(R); struct.pack_into('<H', b, 0, idx)
    for k in range(7):
        b[2 + k] = n('set%d' % (k + 1)); struct.pack_into('<h', b, 10 + 2 * k, n('val%d' % (k + 1)))
        b[24 + k] = n('func%d' % (k + 1))
        s = g.get('stat%d' % (k + 1), '')
        struct.pack_into('<H', b, 32 + 2 * k, STAT[s] if s in STAT else 0xffff)
    struct.pack_into('<H', b, 46, n('uiRangeType'))
    return b
orig = P.read(ROM, 'data/global/excel/properties.bin'); vn = struct.unpack_from('<I', orig)[0]
vh, vr = rows(VAN + '/properties.txt'); vr = [r for r in vr if r[0] != 'Expansion']
bad = [(i, vr[i][0]) for i in range(vn) if enc(vh, vr[i], i) != orig[4 + i * R:4 + (i + 1) * R]]
print('원본 재현 불일치 %d / %d' % (len(bad), vn), bad[:6])
mh, mr = rows(MODT); have = {r[0] for r in vr}
new = [r for r in mr if r[0] != 'Expansion' and r[0] not in have]
nost = sorted({r[mh.index('stat%d' % k)] for r in new for k in range(1, 8) if r[mh.index('stat%d' % k)] and r[mh.index('stat%d' % k)] not in STAT})
out = bytearray(struct.pack('<I', vn + len(new))) + orig[4:4 + vn * R]
for i, r in enumerate(new): out += enc(mh, r, vn + i)
open(OUTB, 'wb').write(out)
if os.path.lexists(EXT): os.remove(EXT)   # /tmp/tbx 의 파일은 원본으로 이어진 링크일 수 있음 → 원본을 덮지 않게 링크를 끊고 씀
with open(EXT, 'w', encoding='latin1', newline='') as f:
    f.write('\t'.join(vh) + '\r\n')
    for r in vr: f.write('\t'.join(r) + '\r\n')
    for r in new: g = dict(zip(mh, r)); f.write('\t'.join(g.get(c, '') for c in vh) + '\r\n')
print('새 속성 %d개 덧붙임 (총 %d), 모르는 능력치 %d %s' % (len(new), vn + len(new), len(nost), nost[:6]))

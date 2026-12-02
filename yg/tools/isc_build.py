# itemstatcost.bin(324B/줄) 에 모드의 새 능력치(*ID 368~)를 순서대로 덧붙임. 기존 줄은 입력 bin 그대로(수치 변경은 이미 들어가 있음).
# 칸 위치는 원본 txt→bin 대조로 찾았고, 원본 368줄을 txt 에서 다시 만들어 bin 과 똑같은지 먼저 검사함.
# 사용: isc_build.py <원본 txt 폴더(/tmp/tb)> <모드 itemstatcost.txt> <입력 bin> <출력 bin> <문자열 폴더(우리 것)> <RomFS> [확장 txt 출력]
import json, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_overlay as C, casc_path as P
from pathlib import Path
VAN, MODT, INB, OUTB, STR, ROM = sys.argv[1:7]
EXT = sys.argv[7] if len(sys.argv) > 7 else None
R = 324
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1') if l.strip()]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:]]
# 문자열 키 → id (우리 덮어쓰는 파일 우선, 나머지는 원본)
SID = {}
for f in os.listdir(STR):
    if f.endswith('.json'):
        try:
            for e in json.load(open(os.path.join(STR, f), encoding='utf-8-sig')):
                if isinstance(e, dict) and 'Key' in e: SID.setdefault(e['Key'], e['id'])
        except Exception: pass
for k in P._paths(C.load_vfs1(Path(ROM))):
    if k.startswith('data/local/lng/strings') and k.endswith('.json') and 'legacy' not in k and 'meta' not in k:
        try:
            for e in json.loads(P.read(ROM, k).decode('utf-8-sig')): SID.setdefault(e['Key'], e['id'])
        except BaseException: pass
EMPTY = 5382
ev = [l.split('\t')[0] for l in P.read(ROM, 'data/global/excel/events.txt').decode('latin1').split('\n')[1:] if l.strip()]
EV = {e.lower(): i for i, e in enumerate(ev)}
def enc(h, r, stat):
    g = dict(zip(h, r)); n = lambda c: int(g.get(c) or 0)
    b = bytearray(R)
    struct.pack_into('<I', b, 0, n('*ID'))
    b[4] = (1 if n('Send Other') else 0) | (2 if n('Signed') else 0) | (4 if n('damagerelated') else 0) | (8 if n('direct') else 0)
    b[5] = (1 if n('UpdateAnimRate') else 0) | (2 if n('fMin') else 0) | (4 if n('fCallback') else 0) | (8 if n('Saved') else 0)
    b[8] = n('Send Bits'); b[9] = n('Send Param Bits'); struct.pack_into('<H', b, 10, n('CSvBits'))
    struct.pack_into('<ii', b, 12, n('Multiply'), n('Add')); b[20] = n('ValShift'); b[21] = n('Save Bits')
    struct.pack_into('<H', b, 22, n('1.09-Save Bits')); struct.pack_into('<iiI', b, 24, n('Save Add'), n('1.09-Save Add'), n('Save Param Bits'))
    struct.pack_into('<IH', b, 40, n('MinAccr'), n('Encode'))
    st = lambda c: stat.get(g[c], 0xffff) if g.get(c) else 0xffff
    struct.pack_into('<H', b, 46, st('maxstat'))
    struct.pack_into('<hBB', b, 48, n('descpriority'), n('descfunc'), n('descval'))
    s = lambda c: SID.get(g[c], EMPTY) if g.get(c) else EMPTY
    struct.pack_into('<HHH', b, 52, s('descstrpos'), s('descstrneg'), s('descstr2'))
    struct.pack_into('<hH', b, 58, n('dgrp'), n('dgrpfunc')); b[61] = n('dgrpval') if False else b[61]
    struct.pack_into('<HHH', b, 62, s('dgrpstrpos'), s('dgrpstrneg'), s('dgrpstr2'))
    e = lambda c: EV.get(g[c].lower(), 0xffff) if g.get(c) else 0xffff
    struct.pack_into('<HHhh', b, 68, e('itemevent1'), e('itemevent2'), n('itemeventfunc1'), n('itemeventfunc2'))
    struct.pack_into('<I', b, 76, n('keepzero')); b[80] = n('op'); b[81] = n('op param')
    struct.pack_into('<HHHH', b, 82, st('op base'), st('op stat1'), st('op stat2'), st('op stat3'))
    struct.pack_into('<II', b, 316, n('stuff'), n('advdisplay'))
    return b
van = open(INB, 'rb').read(); vn = struct.unpack_from('<I', van)[0]
vh, vr = rows(VAN + '/itemstatcost.txt'); vstat = {r[0]: i for i, r in enumerate(vr)}
orig = P.read(ROM, 'data/global/excel/itemstatcost.bin')
bad = []
for i in range(vn):
    a = enc(vh, vr[i], vstat); o = orig[4 + i * R:4 + (i + 1) * R]
    d = [k for k in range(R) if a[k] != o[k]]
    if d: bad.append((i, vr[i][0], d[:8]))
print('원본 재현 불일치 %d / %d' % (len(bad), vn), bad[:6])
mh, mr = rows(MODT); stat = {r[0]: i for i, r in enumerate(mr)}
new = [r for r in mr if int(r[mh.index('*ID')] or 0) >= vn]
assert [int(r[mh.index('*ID')]) for r in new] == list(range(vn, vn + len(new))), '새 능력치 번호가 연속이 아님'
miss = sorted({r[mh.index(c)] for r in new for c in ('descstrpos', 'descstrneg', 'descstr2') if r[mh.index(c)] and r[mh.index(c)] not in SID})
out = bytearray(struct.pack('<I', vn + len(new))) + van[4:4 + vn * R]
for r in new: out += enc(mh, r, stat)
open(OUTB, 'wb').write(out)
if EXT:   # 다른 빌더(유니크·큐브 등)가 쓸 확장 txt: 원본 줄 + 새 줄(모드 열 순서를 원본 열에 맞춤)
    if os.path.lexists(EXT): os.remove(EXT)   # /tmp/tbx 의 파일은 원본으로 이어진 링크일 수 있음 → 원본을 덮지 않게 링크를 끊고 씀
    with open(EXT, 'w', encoding='latin1', newline='') as f:
        f.write('\t'.join(vh) + '\r\n')
        for r in vr: f.write('\t'.join(r) + '\r\n')
        for r in new: g = dict(zip(mh, r)); f.write('\t'.join(g.get(c, '') for c in vh) + '\r\n')
print('새 능력치 %d개 덧붙임 (총 %d), 설명 문자열 없음 %d %s' % (len(new), vn + len(new), len(miss), miss[:8]))

# 엽굵 신규 몬스터(기존 몬스터 그림 재활용)를 monstats.bin 맨 뒤에 추가하고, 원래 지역(levels)·이름 있는 보스(superuniques)가 쓰게 연결.
#  - 바탕: 모드 BaseId 몬스터(원본에 있으면 그것, 아니면 같은 그림 코드의 원본 몬스터)의 기록을 복사 → 그림·스킬·AI 그대로
#  - 덮어씀: 이름표, 이름 문자열, 레벨·체력·저항·공격력·경험치, 드랍표(TC), 색 변환(TransLvl)
# 사용: monsters_build.py <원본txt> <모드excel> <monstats.bin(수치·TC 반영본)> <levels.bin(반영본)> <superuniques.bin(반영본)> <treasureclassex.bin(엽굵)> <출력폴더>
import struct, sys, json
VAN, MOD, MSBIN, LVBIN, SUBIN, TCBIN, OUT = sys.argv[1:8]
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
def num(s, d=0):
    try: return int(float(s))
    except: return d
vh, vr = rows(VAN + '/monstats.txt'); mh, mr = rows(MOD + '/monstats.txt')
vb = open(VAN + '/monstats.bin', 'rb').read(); n = struct.unpack_from('<I', vb)[0]; SZ = 508
VB = [vb[4 + i * SZ: 4 + (i + 1) * SZ] for i in range(n)]
cur = open(MSBIN, 'rb').read(); CUR = [cur[4 + i * SZ: 4 + (i + 1) * SZ] for i in range(n)]
I = {r[0]: i for i, r in enumerate(vr)}
h2, r2 = rows(VAN + '/monstats2.txt'); I2 = {r[0]: i for i, r in enumerate(r2)}
def locate(col, rowsv, recs, sz):
    vals = [num(r[vh.index(col)] if col in vh else '') for r in rowsv]
    if not any(vals): return None
    for w, f in ((4, '<i'), (2, '<h'), (1, '<B'), (2, '<H')):
        hits = [o for o in range(sz - w + 1) if all(struct.unpack_from(f, b, o)[0] == v for v, b in zip(vals, recs))]
        if len(hits) == 1: return (hits[0], f)
    return None
NUMC = [c for c in mh if c in vh and any(c.startswith(p) for p in ('Level', 'Exp', 'Res', 'minHP', 'maxHP', 'MinHP', 'MaxHP', 'AC', 'A1M', 'A2M', 'A1TH', 'A2TH', 'ToBlock', 'Velocity', 'Run', 'MinGrp', 'MaxGrp', 'PartyMin', 'PartyMax'))]
LOC = {c: locate(c, vr, VB, SZ) for c in NUMC}; LOC = {c: l for c, l in LOC.items() if l}
# 드랍표
d = open(TCBIN, 'rb').read(); tn = struct.unpack_from('<I', d)[0]; TC = {}
for i in range(tn): TC.setdefault(d[4 + i * 772: 4 + i * 772 + 48].split(b'\0')[0].decode('latin1'), i + 161)
G = ['TreasureClass', 'TreasureClassChamp', 'TreasureClassUnique', 'TreasureClassQuest', 'TreasureClassDesecrated', 'TreasureClassDesecratedChamp', 'TreasureClassDesecratedUnique']
TCC = [(c, 192 + 2 * k) for k, c in enumerate(G)] + [(c + '(N)', 208 + 2 * k) for k, c in enumerate(G)] + [(c + '(H)', 224 + 2 * k) for k, c in enumerate(G)]
# 이름 문자열(모드 monsters.json: 새 키는 뒤에 추가)
sv = json.load(open('/tmp/ygv/files/monsters.json', encoding='utf-8-sig')) if __import__('os').path.exists('/tmp/ygv/files/monsters.json') else None
mstr = json.load(open('/tmp/ygv/files/monsters.json', encoding='utf-8-sig'))   # 병합본(신규 몬스터 색 이름 yg_<Id> 포함)
if sv is None:
    import os
    vs = None
SID = {e['Key']: e['id'] for e in mstr}
vk = set(I); new = [r for r in mr if r[0] not in vk]
NI = {r[0]: n + k for k, r in enumerate(new)}; ALL = dict(I); ALL.update(NI)
codei = {}
for i, r in enumerate(vr): codei.setdefault(r[vh.index('Code')], i)
out = []; tpl_miss = 0
for k, r in enumerate(new):
    g = dict(zip(mh, r)); base = g['BaseId']
    seen = 0
    while base in NI and seen < 10:   # 바탕이 신규 몬스터면 그 바탕을 따라감
        base = dict(zip(mh, next(x for x in new if x[0] == base)))['BaseId']; seen += 1
    t = I.get(base, codei.get(g['Code']))
    if t is None: t = 0; tpl_miss += 1
    b = bytearray(CUR[t])
    struct.pack_into('<H', b, 0, n + k); b[2:50] = bytes(48); nm = r[0].encode('latin1')[:47]; b[2:2 + len(nm)] = nm
    struct.pack_into('<HH', b, 50, ALL.get(g['BaseId'], t), ALL.get(g['NextInClass'], 0xffff) if g['NextInClass'] else 0xffff)
    nk = 'yg_' + r[0] if 'yg_' + r[0] in SID else g['NameStr']   # 원래 몬스터 이름을 쓰는 신규 몬스터는 색 입힌 이름표로
    if nk in SID: struct.pack_into('<H', b, 54, SID[nk])
    if g['MonStatsEx'] in I2: struct.pack_into('<H', b, 76, I2[g['MonStatsEx']])
    for c, (o, f) in LOC.items():
        raw = g[c].strip()
        try: float(raw)
        except ValueError:
            if raw: continue
        v = num(raw); w = struct.calcsize(f); lo, hi = ((-(1 << (8 * w - 1)), (1 << (8 * w - 1)) - 1) if f.islower() or f in ('<i', '<h', '<b') else (0, (1 << (8 * w)) - 1))
        struct.pack_into(f, b, o, max(lo, min(hi, v)))
    b[136] = 7   # 색 변환 단계: 엽굵 신규 몬스터는 원래 몬스터와 다른 색으로
    for c, o in TCC:
        if g.get(c) in TC: struct.pack_into('<H', b, o, TC[g[c]])
    out.append(bytes(b))
open(OUT + '/monstats.bin', 'wb').write(struct.pack('<I', n + len(out)) + cur[4:4 + n * SZ] + b''.join(out))
# 지역: 원래 지역의 mon/nmon/umon 칸을 모드 값으로(신규 몬스터 번호 포함)
lh, lr = rows(VAN + '/levels.txt'); Mlh, Mlr = rows(MOD + '/levels.txt'); Ml = {r[0]: r for r in Mlr}
lb = bytearray(open(LVBIN, 'rb').read()); ln = struct.unpack_from('<I', lb)[0]; lsz = (len(lb) - 4) // ln
LB = [bytes(lb[4 + i * lsz: 4 + (i + 1) * lsz]) for i in range(ln)]
vlb = open(VAN + '/levels.bin', 'rb').read(); VLB = [vlb[4 + i * lsz: 4 + (i + 1) * lsz] for i in range(ln)]
cols = [c for c in lh if (c[:3] in ('mon',) or c[:4] in ('nmon', 'umon')) and c.rstrip('0123456789') in ('mon', 'nmon', 'umon')]
lch = 0
for c in cols:
    vals = [I.get(r[lh.index(c)], None) if r[lh.index(c)] else 0xffff for r in lr]
    hits = [o for o in range(lsz - 1) if all(v is None or struct.unpack_from('<H', b, o)[0] == v for v, b in zip(vals, VLB))]
    if len(hits) != 1: continue
    o = hits[0]
    for i, r in enumerate(lr):
        m = Ml.get(r[0])
        if not m: continue
        mv = m[Mlh.index(c)] if c in Mlh else ''
        if mv in ALL and (mv in NI) and ALL[mv] != struct.unpack_from('<H', lb, 4 + i * lsz + o)[0]:
            struct.pack_into('<H', lb, 4 + i * lsz + o, ALL[mv]); lch += 1
open(OUT + '/levels.bin', 'wb').write(lb)
# 이름 있는 보스: 종류(Class)가 신규 몬스터면 연결
sh, sr = rows(VAN + '/superuniques.txt'); Msh, Msr = rows(MOD + '/superuniques.txt'); Ms = {r[0]: r for r in Msr}
sb = bytearray(open(SUBIN, 'rb').read()); vsb = open(VAN + '/superuniques.bin', 'rb').read(); sn = struct.unpack_from('<I', sb)[0]; ssz = (len(sb) - 4) // sn
vals = [I.get(r[sh.index('Class')]) for r in sr]
hits = [o for o in range(ssz - 1) if all(v is None or struct.unpack_from('<H', vsb, 4 + i * ssz + o)[0] == v for i, v in enumerate(vals))]
sch = 0
if len(hits) >= 1:
    o = hits[0]
    for i, r in enumerate(sr):
        m = Ms.get(r[0])
        if m and m[Msh.index('Class')] in NI: struct.pack_into('<H', sb, 4 + i * ssz + o, NI[m[Msh.index('Class')]]); sch += 1
open(OUT + '/superuniques.bin', 'wb').write(sb)
print('신규 몬스터', len(out), '바탕 못 찾음', tpl_miss, '숫자 칸', len(LOC), '지역 칸 연결', lch, '보스 연결', sch, 'Class 위치', hits[:2], '지역 열', len(cols))

# 엽굵 새 무기·방어구 바탕(+ 그 바탕이 쓰는 새 아이템 종류)을 weapons.bin / armor.bin / itemtypes.bin 뒤에 붙임.
# - 아이템 번호는 무기→방어구→기타 순이라 무기 W·방어구 A 개를 붙이면 기타(룬·보석·포켓볼 등) 번호가 W+A 만큼 밀림
#   → gems.bin 의 아이템 번호(+40)를 전부 보정. 큐브·유니크·드랍 표 빌더는 /tmp/tbx 의 확장 txt 로 번호를 다시 계산하므로 이 다음에 돌려야 함.
# - 새 줄: 같은 종류의 원본 바탕을 틀로 복사한 뒤 칸 위치를 아는 값(공격력·방어력·요구치·내구도·소켓·레벨·코드 등)을 모드 값으로.
# - 새 종류: 원본 상위 종류(Equiv1)를 틀로, 장착 부위·클래스 전용·소켓 수·룬워드 분류 등 모드 값(문자열→번호는 원본 표에서 배움).
# - 그림: 모드 items.json 의 그림이 원본에 있으면 그대로, 모드 전용 그림이면 모바일 크기(.lowend) 인벤 그림 + 틀 바탕의 3D 모델(json 복사), 없으면 틀 바탕 그림.
# 사용: wa_build.py <원본 txt 폴더(/tmp/tb)> <모드 excel> <files 폴더> <확장 txt 폴더(/tmp/tbx)> <모드 data 상위> <RomFS> <그림 출력폴더> <추가 tsv>
import json, os, re, shutil, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_overlay as C, casc_path as P
from pathlib import Path
VAN, MOD, O, TBX, MODD, ROM, IMGO, TSV = sys.argv[1:9]
R = 448
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1') if l.strip()]
    h = L[0]; return h, [r + [''] * (len(h) - len(r)) for r in L[1:] if r[0] != 'Expansion']
def num(s, d=0):
    try: return int(float(s))
    except Exception: return d
# ---------- 아이템 종류 ----------
th, tr = rows(TBX + '/itemtypes.txt')          # additems 가 늘린 표(원본 + 기타용 새 종류)
TB = bytearray(open(O + '/itemtypes.bin', 'rb').read()); tn = struct.unpack_from('<I', TB)[0]; TR = 232
assert tn == len(tr), (tn, len(tr))
T = {x[th.index('Code')]: i for i, x in enumerate(tr)}
trec = [bytes(TB[4 + i * TR:4 + (i + 1) * TR]) for i in range(tn)]
vth, vtr = rows(VAN + '/itemtypes.txt')
def learn(col, off):   # 원본 표에서 문자열 → 바이트 대응 배우기
    m = {}
    for i, x in enumerate(vtr): m.setdefault(x[vth.index(col)], trec[i][off])
    return m
LM = {c: (o, learn(c, o)) for c, o in (('BodyLoc1', 10), ('BodyLoc2', 11), ('StaffMods', 31), ('Class', 32), ('UICategory', 227), ('RunewordCategory1', 228), ('RunewordCategory2', 229))}
Mth, Mtr = rows(MOD + '/itemtypes.txt'); MT = {x[Mth.index('Code')]: dict(zip(Mth, x)) for x in Mtr}
newt = []; newtrow = []
def tidx(t, depth=0):
    if not t: return None
    if t in T: return T[t]
    if t not in MT or depth > 6: return None
    g = MT[t]; e1 = tidx(g['Equiv1'], depth + 1); e2 = tidx(g['Equiv2'], depth + 1)
    base = e1 if e1 is not None else T['misc']
    b = bytearray(trec[base] if base < tn else newt[base - tn])
    b[0:4] = (t + '    ')[:4].encode(); struct.pack_into('<HH', b, 4, e1 if e1 is not None else 0, e2 if e2 is not None else 0)
    for c, o in ((('Repair', 8), ('Body', 9), ('Throwable', 16), ('Reload', 17), ('ReEquip', 18), ('AutoStack', 19), ('Magic', 20), ('Rare', 21), ('Normal', 22), ('Beltable', 23),
                  ('MaxSockets1', 24), ('MaxSockets2', 25), ('MaxSockets3', 26), ('MaxSocketsLevelThreshold1', 27), ('MaxSocketsLevelThreshold2', 28), ('TreasureClass', 29), ('Rarity', 30))):
        if g.get(c, '').strip(): b[o] = num(g[c]) & 0xff
    for c, (o, m) in LM.items():
        if g.get(c, '') in m: b[o] = m[g[c]]
    for c, o in (('Shoots', 12), ('Quiver', 14)):
        k = tidx(g.get(c, ''), depth + 1); struct.pack_into('<H', b, o, k if k is not None else 0)
    T[t] = tn + len(newt); newt.append(bytes(b))
    x = [g.get(c, '') for c in th]; newtrow.append(x); return T[t]
# ---------- 무기·방어구 바탕 ----------
SID = {}
for f in ('item-runes', 'item-names', 'item-gems', 'item-nameaffixes', 'item-modifiers'):
    for e in json.load(open('%s/%s.json' % (O, f), encoding='utf-8-sig')): SID.setdefault(e['Key'], e['id'])
NUM = [('version', 254, 'h'), ('rarity', 268, 'B'), ('spawnable', 323, 'B'), ('mindam', 271, 'B'), ('maxdam', 272, 'B'), ('2handmindam', 275, 'B'), ('2handmaxdam', 276, 'B'),
       ('minmisdam', 273, 'B'), ('maxmisdam', 274, 'B'), ('rangeadder', 277, 'B'), ('speed', 224, 'i'), ('StrBonus', 278, 'h'), ('DexBonus', 280, 'h'), ('reqstr', 282, 'h'), ('reqdex', 284, 'h'),
       ('durability', 289, 'B'), ('nodurability', 290, 'B'), ('level', 269, 'B'), ('levelreq', 335, 'B'), ('cost', 232, 'i'), ('gamble cost', 220, 'i'), ('magic lvl', 336, 'B'),
       ('auto prefix', 256, 'h'), ('1or2handed', 333, 'B'), ('2handed', 299, 'B'), ('component', 292, 'B'), ('invwidth', 286, 'B'), ('invheight', 287, 'B'), ('stackable', 322, 'B'),
       ('minstack', 236, 'i'), ('maxstack', 240, 'i'), ('spawnstack', 244, 'i'), ('hasinv', 327, 'B'), ('gemsockets', 328, 'B'), ('gemapplytype', 334, 'B'), ('dropsfxframe', 312, 'B'),
       ('unique', 313, 'B'), ('quest', 314, 'B'), ('questdiffcheck', 315, 'B'), ('missiletype', 258, 'h'), ('qntwarning', 326, 'B'), ('durwarning', 325, 'B'), ('lightradius', 319, 'B'),
       ('belt', 320, 'B'), ('bitfield1', 228, 'i'), ('minac', 212, 'i'), ('maxac', 216, 'i'), ('block', 288, 'B'), ('rArm', 293, 'B'), ('lArm', 294, 'B'), ('Torso', 295, 'B'),
       ('Legs', 296, 'B'), ('rSPad', 297, 'B'), ('lSPad', 298, 'B'), ('Transform', 337, 'B'), ('InvTrans', 338, 'B'), ('SkipName', 340, 'B'), ('Nameable', 341, 'B')]
STR = [('code', 128), ('normcode', 132), ('ubercode', 136), ('ultracode', 140), ('alternategfx', 144), ('wclass', 200), ('2handedwclass', 204), ('TMogType', 208), ('NightmareUpgrade', 428), ('HellUpgrade', 432)]
LIM = {'B': (0, 255), 'h': (-32768, 32767), 'i': (-2 ** 31, 2 ** 31 - 1)}
van = P._paths(C.load_vfs1(Path(ROM)))
VJ = {}
for x in json.loads(P.read(ROM, 'data/hd/items/items.json').decode('utf-8-sig')): VJ.update(x)
MJ = {}
for x in json.load(open(MODD + '/data/hd/items/items.json', encoding='utf-8-sig')): MJ.update(x)
add = {}; lines = []; cnt = {}; img = {'원본 그림': 0, '모드 그림': 0, '틀 그림': 0}
os.makedirs(IMGO, exist_ok=True)
for t, cat in (('weapons', 'weapon'), ('armor', 'armor')):
    vh, vr = rows(VAN + '/%s.txt' % t); vc = [x[vh.index('code')] for x in vr]
    B = bytearray(open('%s/%s.bin' % (O, t), 'rb').read()); n = len(vr); assert struct.unpack_from('<I', B)[0] >= n   # 다시 돌려도 되게: 원본 개수까지만(앞서 붙인 줄은 버림)
    mh, mr = rows(MOD + '/%s.txt' % t); new = []; txt = []
    for x in mr:
        g = dict(zip(mh, x)); c = g['code']
        if not c or c in vc or c in add: continue
        same = [i for i, y in enumerate(vr) if y[vh.index('type')] == g['type']]
        if not same:   # 새 종류: 상위 종류가 같은 원본 바탕
            e = MT.get(g['type'], {}).get('Equiv1', '')
            same = [i for i, y in enumerate(vr) if y[vh.index('type')] == e] or [i for i, y in enumerate(vr) if g.get('wclass') and y[vh.index('wclass')] == g['wclass']] or [0]
        tpl = min(same, key=lambda i: abs(num(vr[i][vh.index('level')]) - num(g['level'])))
        b = bytearray(B[4 + tpl * R:4 + (tpl + 1) * R])
        for col, o, f in NUM:
            if col in g:
                v = max(LIM[f][0], min(LIM[f][1], num(g[col])))
                struct.pack_into('<' + f, b, o, v)
        for col, o in STR:
            v = (g.get(col) or ('xxx' if col in ('NightmareUpgrade', 'HellUpgrade') else '')).encode('latin1')[:4]
            if col in ('wclass', '2handedwclass', 'TMogType') and not v: continue
            b[o:o + 4] = (v + b'    ')[:4] if v else bytes(4)   # 원본처럼 3글자 코드는 공백으로 채움(\0 이면 코드 찾기 실패 → 도박 표 읽다 게임 중단, 세이브도 깨짐)
        ti = tidx(g['type']); t2 = tidx(g['type2']) if g['type2'] else 0
        if ti is None: continue
        struct.pack_into('<HH', b, 302, ti, t2 or 0)
        struct.pack_into('<H', b, 252, SID.get(g['namestr'] or c, SID.get(c, struct.unpack_from('<H', b, 252)[0])))
        new.append(bytes(b)); add[c] = (t, vc[tpl])
        txt.append([g.get(k, '') for k in vh])
        # 그림
        a = MJ.get(c, {}).get('asset'); ta = VJ.get(vc[tpl], {}).get('asset')
        if a and ('data/hd/global/ui/items/%s/%s.sprite' % (cat, a.lower())) in van: asset = a; img['원본 그림'] += 1
        elif a and os.path.exists('%s/data/hd/global/ui/items/%s/%s.lowend.sprite' % (MODD, cat, a)) and ta:
            flat = re.sub(r'[^a-z0-9_]', '_', a.lower().replace('/', '_')); asset = 'yg/' + flat
            shutil.copy('%s/data/hd/global/ui/items/%s/%s.lowend.sprite' % (MODD, cat, a), '%s/%s_%s.sprite' % (IMGO, cat, flat))
            lines.append('+data/hd/global/ui/items/%s/yg/%s.sprite\t%s/%s_%s.sprite' % (cat, flat, IMGO, cat, flat))
            jp = 'data/hd/items/%s/%s.json' % (cat, ta.lower())
            if jp in van:
                open('%s/%s_%s.json' % (IMGO, cat, flat), 'wb').write(P.read(ROM, jp))
                lines.append('+data/hd/items/%s/yg/%s.json\t%s/%s_%s.json' % (cat, flat, IMGO, cat, flat))
            img['모드 그림'] += 1
        else: asset = ta; img['틀 그림'] += 1
        if asset: VJ[c] = {'asset': asset}; add[c] = add[c] + (asset,)
    open('%s/%s.bin' % (O, t), 'wb').write(struct.pack('<I', n + len(new)) + bytes(B[4:4 + n * R]) + b''.join(new))
    cnt[t] = len(new)
    p = '%s/%s.txt' % (TBX, t)
    if os.path.lexists(p): os.remove(p)
    with open(p, 'w', encoding='latin1', newline='') as w:
        w.write(open(VAN + '/%s.txt' % t, encoding='latin1', newline='').read().rstrip('\r\n') + '\r\n')
        for x in txt: w.write('\t'.join(x) + '\r\n')
# 새 종류 저장
open(O + '/itemtypes.bin', 'wb').write(struct.pack('<I', tn + len(newt)) + bytes(TB[4:4 + tn * TR]) + b''.join(newt))
with open(TBX + '/itemtypes.txt', 'a', encoding='latin1', newline='') as w:
    for x in newtrow: w.write('\t'.join(x) + '\r\n')
# 기타 아이템 번호 밀림 → gems.bin 아이템 번호 보정
shift = cnt['weapons'] + cnt['armor']
G = bytearray(open(O + '/gems.bin', 'rb').read()); gn = struct.unpack_from('<I', G)[0]; gs = (len(G) - 4) // gn
for i in range(gn): struct.pack_into('<I', G, 4 + i * gs + 40, struct.unpack_from('<I', G, 4 + i * gs + 40)[0] + shift)
open(O + '/gems.bin', 'wb').write(G)
# items.json
J = json.loads(open(O + '/items.json', 'rb').read().decode('utf-8-sig')); have = {next(iter(x)) for x in J}
for c, v in add.items():
    if len(v) > 2 and c not in have: J.append({c: {'asset': v[2]}})
open(O + '/items.json', 'w', encoding='utf-8').write(json.dumps(J, ensure_ascii=False, indent=1))
seen = set(); lines = [l for l in lines if not (l.split('\t')[0] in seen or seen.add(l.split('\t')[0]))]   # 같은 그림을 여러 바탕이 쓰면 한 번만
open(TSV, 'w').write('\n'.join(lines) + '\n')
print('새 무기 %d·방어구 %d (기타 번호 +%d 보정, 보석 %d줄), 새 종류 %d %s, 그림 %s' % (cnt['weapons'], cnt['armor'], shift, gn, len(newt), [x[th.index('Code')] for x in newtrow], img))

# 엽굵 전용 아이템 추가(룬 + 재료·카드·가방 등). misc.bin / itemtypes.bin / gems.bin 맨 뒤에 붙여서 기존 번호는 안 바뀜.
#  - 룬(rune/runh 종류): 원래 룬처럼(소켓 능력치 gems.bin 포함) — addrunes_build 를 대신함
#  - 그 밖: 모드 종류가 원본에 없으면 종류(itemtypes)도 추가(같은 계열 원본 종류를 '상위 종류'로)
#  - 그림: 모드 그림이 원본에 있으면 그 아이템을 본뜨고, 없으면 a계열 룬 → 같은 번호 원래 룬, 그 밖 → 보석(완벽한 다이아)
# 사용: additems_build.py <원본txt> <모드excel> <misc.bin(수치 반영본)> <코드목록 파일> <출력폴더> <확장 txt 폴더>
import struct, sys, json, os
VAN, MOD, MISCBIN, CODEFILE, OUT, TBX = sys.argv[1:7]
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
def num(s, d=0):
    try: return int(float(s))
    except: return d
h, pr = rows(VAN + '/properties.txt'); P = {x[0].lower(): i for i, x in enumerate(pr)}
ntot = 0; INV = {}
for f in ('weapons', 'armor', 'misc'):
    h, r = rows(VAN + '/' + f + '.txt'); ntot += len(r)
vh, vr = rows(VAN + '/misc.txt'); vcodes = [r[vh.index('code')] for r in vr]
for r in vr:
    if r[vh.index('invfile')]: INV.setdefault(r[vh.index('invfile')], r[vh.index('code')])
mh, mr = rows(MOD + '/misc.txt'); mm = {r[mh.index('code')]: r for r in mr}
th, tr = rows(VAN + '/itemtypes.txt'); T = {x[th.index('Code')]: i for i, x in enumerate(tr)}
Mth, Mtr = rows(MOD + '/itemtypes.txt'); MT = {x[Mth.index('Code')]: x for x in Mtr}
SID = {}
for f in ('item-runes', 'item-names', 'item-gems', 'item-nameaffixes'):
    for e in json.load(open('/tmp/ygv/files/%s.json' % f, encoding='utf-8-sig')): SID.setdefault(e['Key'], e['id'])
md = open(MISCBIN, 'rb').read(); mn = struct.unpack_from('<I', md)[0]; mrec = [md[4 + i * 448: 4 + (i + 1) * 448] for i in range(mn)]
gd = open(VAN + '/gems.bin', 'rb').read(); gn = struct.unpack_from('<I', gd)[0]; gsz = (len(gd) - 4) // gn
grec = [gd[4 + i * gsz: 4 + (i + 1) * gsz] for i in range(gn)]
gh, gr = rows(VAN + '/gems.txt'); gtpl = grec[[r[0] for r in gr].index('El Rune')]
Gh, Gr = rows(MOD + '/gems.txt'); Gm = {r[Gh.index('code')]: r for r in Gr}
td = open(VAN + '/itemtypes.bin', 'rb').read(); tn = struct.unpack_from('<I', td)[0]; tsz = (len(td) - 4) // tn
trec = [td[4 + i * tsz: 4 + (i + 1) * tsz] for i in range(tn)]
codes = [c for c in open(CODEFILE).read().split(',') if c and c in mm and c not in vcodes]
RUNE = {'rune', 'runh'}
order = list(codes); codes.sort(key=lambda c: (mm[c][mh.index('type')] not in RUNE, order.index(c)))   # 룬 먼저(지난번과 같은 번호)
# 새 종류
newtypes = []; trows = []
def tidx(t, depth=0):
    if t in T: return T[t]
    if t not in MT or depth > 5: return T['misc']
    eq = MT[t][Mth.index('Equiv1')]; base = tidx(eq, depth + 1) if eq else T['misc']
    b = bytearray(trec[T['misc']]); b[0:4] = (t + '    ')[:4].encode(); struct.pack_into('<HH', b, 4, base, 0)
    T[t] = tn + len(newtypes); newtypes.append(bytes(b))
    x = list(tr[[r[th.index('Code')] for r in tr].index('misc')]); x[th.index('Code')] = t; x[0] = MT[t][0]; x[th.index('Equiv1')] = {v: k for k, v in T.items()}[base]
    trows.append(x); return T[t]
for t_ in os.environ.get('YG_EXTRA_TYPES', '').split(','):   # 큐브가 종류로 쓰는 모드 종류(무작위 인형 등)
    if t_: tidx(t_)
newmisc = []; newgem = []; txtrows = []; IMG = {}
for k, c in enumerate(codes):
    g = dict(zip(mh, mm[c])); ty = g['type']
    if ty in RUNE: tc = 'r%02d' % (num(c[1:]) if c[0] == 'c' else ((num(c[1:]) - 34) % 33) + 1); tt = T['rune']
    else:
        tt = tidx(ty)
        # 그림(HD 이미지) 고르기: 크기·종류가 닮은 원래 아이템 그림을 빌려 씀 (기록 자체는 퀘스트템이 아닌 작은 부적을 바탕으로)
        w_, h_ = num(g['invwidth'], 1), num(g['invheight'], 1); nm = (g['name'] + ' ' + g['invfile']).lower()
        # 퀘스트템 그림은 피함(헷갈리지 않게): 몬스터볼 → 완벽한 루비, 가방 → 심장, 도감·인형가방 → 드래곤 스톤(오브), 책 → 확인의 책, 인형 → 중형 부적/걸쇠 오브
        if (w_, h_) == (1, 1): tc = 'gpr' if ty == 'pokb' else 'cm1' if ty in ('scha', 'ulta') else 'hrt' if ty in ('gbag', 'bagx', 'bag1') else 'gpw'
        elif (w_, h_) == (1, 2): tc = 'cm2' if ty.startswith('dol') else 'tbk' if ty.startswith('bag') else 'cm2'
        elif (w_, h_) == (1, 3): tc = 'cm3'
        elif ty in ('expt', 'stup'): tc = 'ibk'
        elif ty == 'dols': tc = 'IMG:orb/clasped_orb'
        else: tc = 'IMG:orb/dragon_stone'
    IMG[c] = tc
    tc = tc if tc in vcodes else 'gpw'   # HD 그림은 items.json 으로 연결
    b = bytearray(mrec[vcodes.index(tc if ty in RUNE else 'cm1')])
    if ty not in RUNE:   # 크기·퀘스트·겹치기 등은 모드 값으로 (바탕 기록의 퀘스트 표시 등이 따라오지 않게)
        b[286] = num(g['invwidth'], 1); b[287] = num(g['invheight'], 1); b[300] = num(g['useable']); b[313] = num(g['unique'])
        b[314] = num(g['quest']); b[315] = num(g['questdiffcheck']); b[322] = num(g['stackable']); b[323] = num(g['spawnable'])
        struct.pack_into('<iii', b, 236, num(g['minstack']), num(g['maxstack']), num(g['spawnstack']))
    b[128:132] = (c + '    ').encode()[:4]; b[144:148] = (c + '    ').encode()[:4]
    struct.pack_into('<H', b, 252, SID.get(g['namestr'] or c, SID.get(c, struct.unpack_from('<H', b, 252)[0])))
    b[268] = min(255, num(g['rarity'])); b[269] = min(255, num(g['level'])); b[335] = min(255, num(g['levelreq']))
    b[337] = b[338] = 19 if ty in RUNE else 17   # 색 변환: 엽굵 룬 = 주황, 그 밖의 엽굵 아이템 = 연보라 (원래 아이템과 한눈에 구분)
    struct.pack_into('<i', b, 232, num(g['cost'], 1)); struct.pack_into('<HH', b, 302, tt, tidx(g['type2']) if ty not in RUNE and g['type2'] else 0)
    newmisc.append(bytes(b))
    if ty in RUNE:
        G = Gm.get(c); gb = bytearray(gtpl)
        nm = (G[0] if G else c).encode('latin1')[:31]; gb[0:32] = bytes(32); gb[0:len(nm)] = nm
        lt = (G[Gh.index('letter')] if G else c + 'L').encode()[:7]; gb[32:40] = bytes(8); gb[32:32 + len(lt)] = lt
        struct.pack_into('<I', gb, 40, ntot + k)
        if G:
            gg = dict(zip(Gh, G))
            for s, part in enumerate(('weapon', 'helm', 'shield')):
                for m in range(3):
                    pc = gg['%sMod%dCode' % (part, m + 1)].lower()
                    struct.pack_into('<iiii', gb, 48 + 48 * s + 16 * m, P.get(pc, -1), num(gg['%sMod%dParam' % (part, m + 1)]), num(gg['%sMod%dMin' % (part, m + 1)]), num(gg['%sMod%dMax' % (part, m + 1)]))
        newgem.append(bytes(gb))
    t = vr[vcodes.index(tc)][:]; t[vh.index('code')] = c; t[vh.index('name')] = g['name']; t[vh.index('type')] = 'rune' if ty in RUNE else ty; t[vh.index('type2')] = '' if ty in RUNE else g['type2']
    txtrows.append(t)
open(OUT + '/misc.bin', 'wb').write(struct.pack('<I', mn + len(newmisc)) + b''.join(mrec + newmisc))
open(OUT + '/gems.bin', 'wb').write(struct.pack('<I', gn + len(newgem)) + b''.join(grec + newgem))
open(OUT + '/itemtypes.bin', 'wb').write(struct.pack('<I', tn + len(newtypes)) + b''.join(trec + newtypes))
os.makedirs(TBX, exist_ok=True)
for f in os.listdir(VAN):
    p = TBX + '/' + f
    if not os.path.lexists(p): os.symlink(VAN + '/' + f, p)
for f, extra in (('misc.txt', txtrows), ('itemtypes.txt', trows)):
    os.remove(TBX + '/' + f)
    with open(TBX + '/' + f, 'w', encoding='latin1', newline='') as w:
        w.write(open(VAN + '/' + f, encoding='latin1', newline='').read().rstrip('\r\n') + '\r\n')
        for t in extra: w.write('\t'.join(t) + '\r\n')
# HD 그림 목록(items.json)에 새 코드 추가: 빌려 쓸 원래 아이템의 그림 이름으로
if os.environ.get('YG_ITEMS_JSON'):
    base = json.loads(open(os.environ['YG_ITEMS_JSON'], 'rb').read().decode('utf-8-sig')); A = {}
    for x in base: A.update(x)
    base += [{c: ({'asset': tc[4:]} if tc.startswith('IMG:') else A[tc])} for c, tc in IMG.items() if tc.startswith('IMG:') or tc in A]
    open(OUT + '/items.json', 'w', encoding='utf-8').write(json.dumps(base, ensure_ascii=False, indent=1))
print('새 아이템', len(codes), '(룬', len(newgem), ') 새 종류', len(newtypes), [t[th.index('Code')] for t in trows])

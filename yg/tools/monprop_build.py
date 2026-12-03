# 엽굵 몬스터 특성(monprop: 면역·오라·죽을 때 스킬 등)을 monprop.bin 으로 만들고, 몬스터마다 MonProp 번호(monstats.bin +78)를 엽굵대로 연결.
#  레코드 312바이트: Id u32 | 18칸 × (속성 i32, par i32, min i32, max i32) [보통 6·악몽 6·지옥 6] | chance 18바이트 | 2바이트
#  속성 번호 = 확장 properties.txt 순서, 스킬 par 는 ParMap 으로 이 게임 번호(없는 스킬이면 그 칸만 비움)
# 사용: monprop_build.py <원본txt> <확장txt(properties)> <모드excel> <monstats.bin ...(덮어씀)> -o <출력폴더>
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from parmap import ParMap
a = sys.argv[1:]; OUT = a[a.index('-o') + 1]; a = a[:a.index('-o')]
VAN, TBX, MOD = a[:3]; MSBINS = a[3:]
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
def num(s):
    try: return int(float(s))
    except: return 0
_, pr = rows(TBX + '/properties.txt'); PI = {}
for i, r in enumerate(pr): PI.setdefault(r[0].lower(), i)
PM = ParMap(TBX, MOD)
SLOTS = [(k, d) for d in ('', ' (N)', ' (H)') for k in range(1, 7)]
def enc(h, r, idx):
    g = dict(zip(h, r)); b = bytearray(312); struct.pack_into('<I', b, 0, idx); miss = 0
    for s, (k, d) in enumerate(SLOTS):
        p = g.get('prop%d%s' % (k, d), '').strip(); pid = PI.get(p.lower()) if p else None
        par = PM.fix(p, g.get('par%d%s' % (k, d), '')) if p else 0
        if pid is None or par is None:
            miss += bool(p); struct.pack_into('<iiii', b, 4 + s * 16, -1, 0, 0, 0); continue
        struct.pack_into('<iiii', b, 4 + s * 16, pid, par, num(g.get('min%d%s' % (k, d))), num(g.get('max%d%s' % (k, d))))
        b[292 + s] = num(g.get('chance%d%s' % (k, d))) & 0xff
    return bytes(b), miss
# 원본 재현 확인
vh, vr = rows(VAN + '/monprop.txt'); vb = open(VAN + '/monprop.bin', 'rb').read()
ok = sum(enc(vh, r, i)[0] == vb[4 + i * 312: 4 + (i + 1) * 312] for i, r in enumerate(vr))
print('monprop 원본 재현 %d/%d' % (ok, len(vr)))
mh, mr = rows(MOD + '/monprop.txt'); recs = []; MI = {}; miss = 0
for r in mr:
    if r[0] in MI: continue
    MI[r[0]] = len(recs); e, m = enc(mh, r, len(recs)); recs.append(e); miss += m
for r in vr:   # 원본에만 있는 줄은 뒤에 그대로
    if r[0] not in MI: MI[r[0]] = len(recs); recs.append(enc(vh, r, len(recs))[0])
os.makedirs(OUT, exist_ok=True)
open(OUT + '/monprop.bin', 'wb').write(struct.pack('<I', len(recs)) + b''.join(recs))
# 몬스터 연결: 우리 monstats 순서(원본 + 엽굵 신규를 엽굵 순서로)
sh, sv = rows(VAN + '/monstats.txt'); Mh, Mv = rows(MOD + '/monstats.txt')
order = [r[0] for r in sv]; vset = set(order)
order += [r[0] for r in Mv if r[0] not in vset]
mp = {r[0]: r[Mh.index('MonProp')] for r in Mv}; vp = {r[0]: r[sh.index('MonProp')] for r in sv}
for f in MSBINS:
    b = bytearray(open(f, 'rb').read()); n = struct.unpack_from('<I', b)[0]; SZ = (len(b) - 4) // n; set_ = 0
    for i in range(min(n, len(order))):
        k = mp.get(order[i], vp.get(order[i], '')); v = MI.get(k, 0xffff) if k else 0xffff
        struct.pack_into('<H', b, 4 + i * SZ + 78, v); set_ += v != 0xffff
    open(f, 'wb').write(b); print(f, '특성 연결', set_)
print('monprop %d줄(빠진 칸 %d: 이 게임에 없는 스킬·속성)' % (len(recs), miss))

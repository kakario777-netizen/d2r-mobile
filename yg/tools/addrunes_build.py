# 엽굵 전용 룬(c01~c60, 34~56번)을 misc.bin 맨 뒤에 추가 + 소켓에 넣었을 때 능력치(gems.bin)도 추가.
# 그림은 원래 룬 그림을 돌려 씀(c01 -> El 그림, 34번 이상 -> 순서대로 원래 룬 그림). 종류는 전부 '룬'.
# 사용: addrunes_build.py <원본txt폴더> <모드excel> <misc.bin(수치 반영본)> <codes(쉼표)> <출력폴더> <확장 txt폴더>
import struct, sys, json, os, shutil
VAN, MOD, MISCBIN, CODES, OUT, TBX = sys.argv[1:7]
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
def num(s, d=0):
    try: return int(float(s))
    except: return d
h, pr = rows(VAN + '/properties.txt'); P = {x[0].lower(): i for i, x in enumerate(pr)}
ntot = 0
for f in ('weapons', 'armor', 'misc'):
    h, r = rows(VAN + '/' + f + '.txt'); ntot += len(r)
vh, vr = rows(VAN + '/misc.txt'); vcodes = [r[vh.index('code')] for r in vr]
mh, mr = rows(MOD + '/misc.txt'); mm = {r[mh.index('code')]: r for r in mr}
SID = {}
for f in ('item-runes', 'item-names'):
    for e in json.load(open('/tmp/ygv/files/%s.json' % f, encoding='utf-8-sig')): SID.setdefault(e['Key'], e['id'])
md = open(MISCBIN, 'rb').read(); mn = struct.unpack_from('<I', md)[0]
mrec = [md[4 + i * 448: 4 + (i + 1) * 448] for i in range(mn)]
gd = open(VAN + '/gems.bin', 'rb').read(); gn = struct.unpack_from('<I', gd)[0]; gsz = (len(gd) - 4) // gn
grec = [gd[4 + i * gsz: 4 + (i + 1) * gsz] for i in range(gn)]
gh, gr = rows(VAN + '/gems.txt'); gtpl = grec[[r[0] for r in gr].index('El Rune')]
Gh, Gr = rows(MOD + '/gems.txt'); Gm = {r[Gh.index('code')]: r for r in Gr}
add = [c for c in CODES.split(',') if c in mm and c not in vcodes]
newmisc = []; newgem = []; txtrows = []
for k, c in enumerate(add):
    g = dict(zip(mh, mm[c]))
    tc = 'r%02d' % (num(c[1:]) if c[0] == 'c' else ((num(c[1:]) - 34) % 33) + 1)   # 그림 본뜰 원래 룬
    tc = tc if tc in vcodes else 'r01'
    b = bytearray(mrec[vcodes.index(tc)])
    b[128:132] = (c + ' ').encode()[:4]; b[144:148] = (c + ' ').encode()[:4]
    struct.pack_into('<H', b, 252, SID.get(g['namestr'] or c, struct.unpack_from('<H', b, 252)[0]))
    b[268] = min(255, num(g['rarity'])); b[269] = min(255, num(g['level'])); b[335] = min(255, num(g['levelreq']))
    struct.pack_into('<i', b, 232, num(g['cost'], 1))
    newmisc.append(bytes(b))
    # 소켓 능력치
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
    t = vr[vcodes.index(tc)][:]; t[vh.index('code')] = c; t[vh.index('name')] = g['name']; t[vh.index('type')] = 'rune'
    txtrows.append(t)
open(OUT + '/misc.bin', 'wb').write(struct.pack('<I', mn + len(newmisc)) + b''.join(mrec + newmisc))
open(OUT + '/gems.bin', 'wb').write(struct.pack('<I', gn + len(newgem)) + b''.join(grec + newgem))
# 다른 변환기가 새 룬 번호를 알 수 있게 확장 txt 폴더(원본 txt + misc.txt 뒤에 새 줄)
os.makedirs(TBX, exist_ok=True)
for f in os.listdir(VAN):
    p = TBX + '/' + f
    if not os.path.exists(p): os.symlink(VAN + '/' + f, p)
os.remove(TBX + '/misc.txt')
with open(TBX + '/misc.txt', 'w', encoding='latin1', newline='') as w:
    w.write(open(VAN + '/misc.txt', encoding='latin1', newline='').read().rstrip('\r\n') + '\r\n')
    for t in txtrows: w.write('\t'.join(t) + '\r\n')
print('새 룬', len(add), '아이템 번호', ntot, '~', ntot + len(add) - 1, '소켓 능력치 있음', sum(1 for c in add if c in Gm))

# 드랍율 모드: monstats.bin / superuniques.bin 의 드랍표(TC) 번호를 모드 값으로 바꿈. 엽굵 TC가 들어간 treasureclassex.bin 기준.
import struct, sys
VAN, MOD, TCBIN, OUTDIR = sys.argv[1:5]
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
d = open(TCBIN, 'rb').read(); n = struct.unpack_from('<I', d)[0]
TC = {}
for i in range(n): TC.setdefault(d[4 + i * 772: 4 + i * 772 + 48].split(b'\0')[0].decode('latin1'), i + 161)
def go(f, sz, key, cols):
    vh, vr = rows(VAN + '/' + f + '.txt'); mh, mr = rows(MOD + '/' + f + '.txt')
    b = bytearray(open(VAN + '/' + f + '.bin', 'rb').read()); mk = {}
    for r in mr: mk.setdefault(r[mh.index(key)], r)
    ch = miss = 0
    for i, r in enumerate(vr):
        m = mk.get(r[vh.index(key)])
        if not m: continue
        for c, o in cols:
            v, mv = r[vh.index(c)], m[mh.index(c)]
            if mv == v: continue
            if mv and mv not in TC: miss += 1; continue
            struct.pack_into('<H', b, 4 + i * sz + o, TC[mv] if mv else 0); ch += 1
    open(OUTDIR + '/' + f + '.bin', 'wb').write(b); print(f, '바뀐 칸', ch, '없는 TC', miss)
G = ['TreasureClass', 'TreasureClassChamp', 'TreasureClassUnique', 'TreasureClassQuest', 'TreasureClassDesecrated', 'TreasureClassDesecratedChamp', 'TreasureClassDesecratedUnique']
cols = [(c, 192 + 2 * k) for k, c in enumerate(G)] + [(c + '(N)', 208 + 2 * k) for k, c in enumerate(G)] + [(c + '(H)', 224 + 2 * k) for k, c in enumerate(G)] + [('TreasureClassHerald(H)', 238)]
go('monstats', 508, 'Id', cols)
go('superuniques', 52, 'Superunique', [('TC', 38), ('TC Desecrated', 40), ('TC(N)', 42), ('TC(N) Desecrated', 44), ('TC(H)', 46), ('TC(H) Desecrated', 48)])

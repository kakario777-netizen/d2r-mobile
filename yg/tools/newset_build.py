# 새 세트 추가: sets.bin(300바이트)에 세트 정의, setitems.bin(460바이트)에 세트 아이템을 뒤에 붙임.
# 사용: newset_build.py <원본txt폴더> <모드excel폴더> <setitems.bin(수치 반영본)> <item-names.json> <출력폴더>
import struct, sys, json
VAN, MOD, SETBIN, NAMES, OUT = sys.argv[1:6]
def rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:] if r and r[0] and r[0] != 'Expansion']
def num(s, d=0):
    try: return int(float(s))
    except: return d
h, pr = rows(VAN + '/properties.txt'); P = {x[0].lower(): i for i, x in enumerate(pr)}
h, sk = rows(VAN + '/skills.txt'); S = {x[0].lower(): i for i, x in enumerate(sk)}
CODES = set()
for f in ('weapons', 'armor', 'misc'):
    h, r = rows(VAN + '/' + f + '.txt'); c = h.index('code'); CODES |= {x[c] for x in r}
SID = {e['Key']: e['id'] for e in json.load(open(NAMES, encoding='utf-8-sig'))}
def prop(b, o, g, c, pa, mi, ma):
    par = g[pa]; pv = num(par, None) if par.strip() else 0
    if pv is None: pv = S.get(par.lower(), 0)
    struct.pack_into('<iiii', b, o, P.get(g[c].lower(), -1), pv, num(g[mi]), num(g[ma]))
PS = [('PCode%d%s' % (i, s), 'PParam%d%s' % (i, s), 'PMin%d%s' % (i, s), 'PMax%d%s' % (i, s)) for i in range(2, 6) for s in 'ab']
FS = [('FCode%d' % i, 'FParam%d' % i, 'FMin%d' % i, 'FMax%d' % i) for i in range(1, 9)]
def enc_set(h, r, tpl, idx):
    g = dict(zip(h, r)); b = bytearray(tpl)
    struct.pack_into('<HH', b, 0, idx, SID.get(g['name'], SID.get(g['index'], 0)))
    for k, s in enumerate(PS): prop(b, 20 + 16 * k, g, *s)
    for k, s in enumerate(FS): prop(b, 148 + 16 * k, g, *s)
    return bytes(b)
vs = open(VAN + '/sets.bin', 'rb').read(); vn = struct.unpack_from('<I', vs)[0]
srec = [vs[4 + i * 300: 4 + (i + 1) * 300] for i in range(vn)]
sh, sr = rows(VAN + '/sets.txt')
print('세트 원본 재현', sum(enc_set(sh, r, srec[i], i) == srec[i] for i, r in enumerate(sr)), '/', vn)
mh, mr = rows(MOD + '/sets.txt'); vk = {r[0] for r in sr}
SI = {r[0]: i for i, r in enumerate(sr)}; sout = list(srec); mk = {r[0]: r for r in mr}
for i, r in enumerate(sr):
    if r[0] in mk and enc_set(sh, r, srec[i], i) == srec[i]: sout[i] = enc_set(mh, mk[r[0]], srec[i], i)
for r in mr:
    if r[0] in vk: continue
    SI[r[0]] = len(sout); sout.append(enc_set(mh, r, srec[0], len(sout)))
# 세트 아이템
si = open(SETBIN, 'rb').read(); ni = struct.unpack_from('<I', si)[0]
irec = [si[4 + i * 460: 4 + (i + 1) * 460] for i in range(ni)]
ih, ir = rows(VAN + '/setitems.txt'); bycode = {}
for i, r in enumerate(ir): bycode.setdefault(r[ih.index('item')], irec[i])
SLOTS = [('prop%d' % i, 'par%d' % i, 'min%d' % i, 'max%d' % i) for i in range(1, 10)] + \
        [('aprop%d%s' % (i, s), 'apar%d%s' % (i, s), 'amin%d%s' % (i, s), 'amax%d%s' % (i, s)) for i in range(1, 6) for s in 'ab']
mh, mr = rows(MOD + '/setitems.txt'); ivk = {r[0] for r in ir}; iout = list(irec); add = 0
for r in mr:
    g = dict(zip(mh, r))
    if r[0] in ivk or g['set'] not in SI or g['item'] not in CODES: continue
    b = bytearray(bycode.get(g['item'], irec[0]))
    b[2:36] = bytes(34); k = g['index'].encode('latin1')[:33]; b[2:2 + len(k)] = k
    b[40:44] = (g['item'] + '    ')[:4].encode(); struct.pack_into('<I', b, 44, 1 if num(g['spawnable']) else 0)
    struct.pack_into('<H', b, 48, SI[g['set']]); struct.pack_into('<HHI', b, 52, num(g['lvl']), num(g['lvl req']), num(g['rarity']))
    struct.pack_into('<ii', b, 60, num(g['cost mult']), num(g['cost add'])); b[149] = num(g['add func'])
    for j, s in enumerate(SLOTS): prop(b, 152 + 16 * j, g, *s)
    iout.append(bytes(b)); add += 1
open(OUT + '/sets.bin', 'wb').write(struct.pack('<I', len(sout)) + b''.join(sout))
open(OUT + '/setitems.bin', 'wb').write(struct.pack('<I', len(iout)) + b''.join(iout))
print('새 세트', len(sout) - vn, '새 세트 아이템', add)

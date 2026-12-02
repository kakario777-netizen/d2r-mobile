# 일반 엽굵 모드용 드랍 표: 원본 드랍율 그대로 + 엽굵 새 아이템도 나옴.
# 엽굵 드랍 표(tc_build 결과, 원본 행 순서 + 새 행 뒤)에서 원본에 있던 행은 원본 기록(Picks·NoDrop·품질·아이템·확률·조건)으로 되돌리고,
# 엽굵이 그 행에 넣은 "새 것"(원본에 없던 아이템 코드나 새 드랍 표 이름)만 빈 칸에 엽굵 확률로 덧붙임. 새 행(새 몬스터·보스·포켓볼 묶음 등)은 그대로.
# 몬스터 쪽은 드랍 표 번호가 같으므로 드랍율 모드와 같은 monstats/superuniques 를 씀.
# 사용: tc_norm_build.py <원본 excel 폴더(/tmp/tb)> <엽굵 드랍 표 bin> <출력 bin>
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import binfer as B
vdir, mbin, out = sys.argv[1:4]
vh, vr = B.read_txt(vdir + '/treasureclassex.txt')
vn, size, vrecs = B.records(open(vdir + '/treasureclassex.bin', 'rb').read())
mn, _, mrecs = B.records(open(mbin, 'rb').read())
ok = set()
for t in ('weapons', 'armor', 'misc'):
    th, tr = B.read_txt('%s/%s.txt' % (vdir, t)); ok |= {x[th.index('code')] for x in tr}
for t in ('uniqueitems', 'setitems'):
    th, tr = B.read_txt('%s/%s.txt' % (vdir, t)); ok |= {x[th.index('index')] for x in tr}
ok |= {r[0] for r in vr}
item = lambda rec, k: bytes(rec[72 + 64 * k:136 + 64 * k]).split(b'\0')[0].decode('latin1')
def is_new(s):
    base = s.split(',')[0].strip('"')
    return s and base not in ok and not base.startswith('gld')
outs = []; added = 0; rows = 0
for i in range(mn):
    m = mrecs[i]
    if i >= vn: outs.append(m); continue
    rec = bytearray(vrecs[i]); have = {item(rec, k) for k in range(10)}
    free = [k for k in range(10) if not item(rec, k)]
    extra = [(item(m, k), struct.unpack_from('<i', m, 712 + 4 * k)[0]) for k in range(10) if is_new(item(m, k)) and item(m, k) not in have]
    for (it, pr), k in zip(extra, free):
        e = it.encode('latin1')[:63]; rec[72 + 64 * k:136 + 64 * k] = bytes(64); rec[72 + 64 * k:72 + 64 * k + len(e)] = e
        struct.pack_into('<i', rec, 712 + 4 * k, pr); added += 1
    rows += bool(extra)
    outs.append(bytes(rec))
open(out, 'wb').write(struct.pack('<I', len(outs)) + b''.join(outs))
print('일반 모드 드랍 표: 원본 %d행 확률 유지, 새 아이템 %d칸 추가(%d행), 새 행 %d' % (vn, added, rows, mn - vn))

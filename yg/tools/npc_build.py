# 상인 표(npc.bin 76B): 모드 npc.txt 의 수리비 배율(rep mult +12)·최대 매입가(max buy +64, (N) +68, (H) +72)를 원본 bin 에 씀
# 사용: npc_build.py <RomFS> <모드 npc.txt> <출력 npc.bin>
import struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_path as P
rom, txt, out = sys.argv[1:4]
b = bytearray(P.read(rom, 'data/global/excel/npc.bin')); n = struct.unpack_from('<I', b)[0]; R = 76
L = [l.rstrip('\r\n').split('\t') for l in open(txt, encoding='latin1') if l.strip()]; h = L[0]
for i, r in enumerate(L[1:n + 1]):
    for c, o in (('rep mult', 12), ('max buy', 64), ('max buy (N)', 68), ('max buy (H)', 72)):
        v = r[h.index(c)]
        if v.strip(): struct.pack_into('<i', b, 4 + i * R + o, int(v))
open(out, 'wb').write(b); print('상인 %d명 매입 한도·수리비' % n)

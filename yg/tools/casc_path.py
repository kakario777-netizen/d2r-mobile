# 덮어쓴 파일(기본 오버레이가 이미 바꾼 파일)도 경로로 찾아 읽고/바꾸기 위한 보조 도구.
# dm/tools/casc_overlay.py 는 원본 키로만 찾으므로(이미 바뀐 파일은 못 찾음) 고치지 않고 감싸서 씀.
# 사용: casc_path.py read <RomFS> <논리경로> <출력파일>
#       casc_path.py overlay <RomFS> <출력폴더> <replacements.tsv> --thin   (casc_overlay 와 같은데, 이미 바뀐 파일도 경로로 찾아 교체)
import struct, sys, os
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools'))
import casc_overlay as C

def _paths(vfs):
    path_off, path_size, vfs_off, vfs_size, cft_off, cft_size = struct.unpack('>IIIIII', vfs[12:36])
    field = C.offset_field_size(cft_size); out = {}
    for _, p, value, folder, _ in C.walk_paths(vfs, path_off, path_off + path_size):
        if folder is not None: continue
        e = vfs_off + value
        if vfs[e] != 1: continue
        cft = int.from_bytes(vfs[e + 9:e + 9 + field], 'big')
        out[p.decode('latin1').lower()] = cft_off + cft
    return out

_cache = {}
def cft_pos(vfs, logical):
    k = id(vfs)
    if k not in _cache: _cache[k] = _paths(vfs)
    m = _cache[k]; l = logical.lower()
    for cand in (l, l.split(':', 1)[-1], 'data:' + l):
        if cand in m: return m[cand]
    tail = [p for p in m if p.endswith(l.split(':', 1)[-1])]
    if len(tail) == 1: return m[tail[0]]
    raise SystemExit('경로를 못 찾음: ' + logical + ' 후보 %d' % len(tail))

def read(romfs, logical):
    src = Path(romfs); vfs = C.load_vfs1(src); pos = cft_pos(vfs, logical)
    ekey = bytes(vfs[pos:pos + 16]); enc = struct.unpack('>I', vfs[pos + 16:pos + 20])[0]
    fn = src / 'data' / ('%02d-%08d.data' % (ekey[9], ekey[10]))
    with open(fn, 'rb') as f: f.seek(int.from_bytes(ekey[11:16], 'big')); raw = f.read(enc)
    if raw[:4] == b'BLTE': return C.read_data_file(src / 'data', ekey, enc)
    import zlib
    try: return zlib.decompress(raw)
    except zlib.error: return raw   # 규격 n = 원본 그대로

if __name__ == '__main__':
    if sys.argv[1] == 'read':
        open(sys.argv[4], 'wb').write(read(sys.argv[2], sys.argv[3])); print('ok', os.path.getsize(sys.argv[4]))
    elif sys.argv[1] == 'overlay':
        orig = C.cft_position
        def pos(vfs_content, cft_offset, cft_end, manifest, logical):
            row = manifest.get(logical)
            if row is not None and vfs_content.find(bytes.fromhex(row[6]), cft_offset, cft_end) >= 0: return orig(vfs_content, cft_offset, cft_end, manifest, logical)
            return cft_pos(vfs_content, logical)
        C.cft_position = pos
        sys.exit(C.main(['casc_overlay.py'] + sys.argv[2:]))

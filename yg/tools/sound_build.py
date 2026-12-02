# 엽굵 모드 아이템 소리(룬마다 다른 소리·포켓볼·인형·카드·책·유니크 반지 등)를 모바일판에 넣음.
# - 소리 파일: 모드 flac → 스위치 Opus(16kHz, 100바이트 고정 패킷, 패킷마다 [크기 BE][final range BE]) → data/global/sfx/item/yg/<이름>.opus 추가
# - sounds.bin: 모드가 바꾼 줄(인덱스 같음) 중 item\ 소리만, 원본 item_rune 줄을 틀로 이름·파일·볼륨만 바꿈(리다이렉트 없음)
# - misc.bin(308 dropsound, 310 usesound)·weapons/armor.bin(308/310): 모드 txt 값으로
# 사용: sound_build.py <모드 data 상위폴더> <RomFS> <우리 files 폴더> <소리 출력폴더> <추가 tsv>
import ctypes, os, re, struct, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_path as P
MOD, ROM, FILES, OUT, TSV = sys.argv[1:6]
EX = MOD + '/data/global/excel/'
os.makedirs(OUT, exist_ok=True)
def txt(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1')]
    return L[0], [r + [''] * (len(L[0]) - len(r)) for r in L[1:]]

# ---- 스위치 Opus 인코더 (libopus) ----
op = ctypes.CDLL('libopus.so.0')
op.opus_encoder_create.restype = ctypes.c_void_p
op.opus_encoder_ctl.argtypes = [ctypes.c_void_p, ctypes.c_int]
op.opus_encode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
def nx_opus(src):
    ch = 2 if '2' == subprocess.run(['ffprobe', '-v', '0', '-select_streams', 'a:0', '-show_entries', 'stream=channels', '-of', 'csv=p=0', src],
                                    capture_output=True, text=True).stdout.strip()[:1] else 1
    pcm = subprocess.run(['ffmpeg', '-v', '0', '-i', src, '-ac', str(ch), '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    err = ctypes.c_int(); e = op.opus_encoder_create(16000, ch, 2049, ctypes.byref(err))
    op.opus_encoder_ctl(e, 4006, ctypes.c_int(0))        # VBR 끔
    op.opus_encoder_ctl(e, 4002, ctypes.c_int(40000))    # 40kbps × 20ms = 100바이트
    look = ctypes.c_int(); op.opus_encoder_ctl(e, 4027, ctypes.byref(look))
    fs = 320 * ch * 2; pcm += bytes((-len(pcm)) % fs + fs)   # 끝 여유 한 프레임
    data = bytearray(); buf = ctypes.create_string_buffer(400); rng = ctypes.c_uint32()
    for o in range(0, len(pcm), fs):
        n = op.opus_encode(e, pcm[o:o + fs], 320, buf, 400)
        if n != 100: raise SystemExit('패킷 크기 %d: %s' % (n, src))
        op.opus_encoder_ctl(e, 4031, ctypes.byref(rng))
        data += struct.pack('>II', n, rng.value) + buf.raw[:n]
    hdr = struct.pack('<IIBBHIIIIH', 0x80000001, 24, 0, ch, 108, 16000, 32, 0, 0, look.value) + bytes(2)
    return hdr + struct.pack('<II', 0x80000004, len(data)) + bytes(data)

# ---- sounds.bin ----
S = bytearray(P.read(ROM, 'data/global/excel/sounds.bin')); n = struct.unpack_from('<I', S)[0]; R = 312
row = lambda i: 4 + i * R
name = lambda i: bytes(S[row(i) + 2:row(i) + 50]).split(b'\0')[0].decode('latin1')
vidx = {name(i): i for i in range(n)}
tpl = bytes(S[row(vidx['item_rune']):row(vidx['item_rune']) + R])
vt = [l.rstrip('\r').split('\t') for l in P.read(ROM, 'data/global/excel/sounds.txt').decode('latin1').split('\n') if l.strip()]
mh, mr = txt(EX + 'sounds.txt'); fi = mh.index('FileName')
midx = {}; lines = []; done = set(); nsnd = 0
for i, r in enumerate(mr):
    midx[r[0]] = i
    if i >= n or vt[i + 1][:fi + 1] == r[:fi + 1] or not r[fi].lower().startswith('item\\'): continue
    base = re.sub(r'[^a-z0-9_]', '_', r[fi][5:].rsplit('.', 1)[0].lower())
    src = MOD + '/data/hd/global/sfx/item/' + r[fi][5:]
    if not os.path.exists(src): continue
    if base not in done:
        open('%s/%s.opus' % (OUT, base), 'wb').write(nx_opus(src)); done.add(base)
        lines.append('+data/global/sfx/item/yg/%s.opus\t%s/%s.opus' % (base, OUT, base))
    b = bytearray(tpl); struct.pack_into('<H', b, 0, i)
    b[2:50] = bytes(48); b[2:2 + len(r[0][:47])] = r[0][:47].encode('latin1')
    fn = ('item\\yg\\%s.flac' % base).encode('latin1'); b[50:212] = bytes(162); b[50:50 + len(fn)] = fn
    vmin, vmax = mh.index('Volume Min'), mh.index('Volume Max')
    b[181] = min(255, int(r[vmin] or 255)); b[182] = min(255, int(r[vmax] or 255)); b[187] = b[188] = 0
    S[row(i):row(i) + R] = b; nsnd += 1
open(FILES + '/sounds.bin', 'wb').write(S)
lines.append('data/global/excel/sounds.bin\t%s/sounds.bin' % FILES)
snd = lambda v: midx.get(v, 0xffff) if v else 0xffff

# ---- 아이템 표 ----
def patch_items(binf, txtf, R, key, off, keyoff, keylen):
    if not os.path.exists(binf): return 0
    b = bytearray(open(binf, 'rb').read()); cnt = struct.unpack_from('<I', b)[0]
    h, rs = txt(txtf); kc = h.index(key); m = {r[kc]: r for r in rs if r[kc]}
    ch = 0
    for i in range(cnt):
        o = 4 + i * R; k = bytes(b[o + keyoff:o + keyoff + keylen]).split(b'\0')[0].decode('latin1').strip()
        r = m.get(k)
        if not r: continue
        for col, d in zip(('dropsound', 'usesound'), off):
            v = snd(r[h.index(col)])
            if v != 0xffff and struct.unpack_from('<H', b, o + d)[0] != v: struct.pack_into('<H', b, o + d, v); ch += 1
    open(binf, 'wb').write(b); return ch
c1 = patch_items(FILES + '/misc.bin', EX + 'misc.txt', 448, 'code', (308, 310), 128, 4)
c2 = patch_items(FILES + '/weapons.bin', EX + 'weapons.txt', 448, 'code', (308, 310), 128, 4)
c3 = patch_items(FILES + '/armor.bin', EX + 'armor.txt', 448, 'code', (308, 310), 128, 4)
c4 = 0   # uniqueitems.bin 에는 소리 칸이 없음(원본 Annihilus 도 txt 에만 있고 bin 에 없음) → 유니크 전용 소리는 못 넣음
open(TSV, 'w').write('\n'.join(lines) + '\n')
print('소리 줄 %d, 파일 %d, 아이템 소리 바꿈 misc %d weapons %d armor %d unique %d' % (nsnd, len(done), c1, c2, c3, c4))

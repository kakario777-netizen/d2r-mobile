# 인벤토리 세로 9칸(엽굵) + 용병 장비칸(목걸이·반지·장갑·벨트·신발) + 큐브 13×13 + 도박 목록 보충
# - inventory.bin(240B/줄): 플레이어 클래스 줄(+'2' 줄)·용병 줄을 모드 값으로. 칸 묶음 = 좌·우·위·아래(i32×4) + 너비·높이(B×2) + 2 = 20B
#   0 inv | 16 gridX,gridY | 20 grid | 36 gridBox W,H | 40 rArm 60 torso 80 lArm 100 head 120 neck 140 rHand 160 lHand 180 belt 200 feet 220 gloves
#   모드에 없는 클래스(워록)는 아마존 줄 값을 씀. 창고·큐브·거래 줄은 원본 유지(모바일 창고 페이지와 엮여 있음).
# - 화면: 터치판은 0touch(터치 위젯) → Xtouch_lay 인벤토리 → Xtouch_lay 원본 인벤토리 순으로 이어받음.
#   Xtouch_lay/playerinventoryexpansionlayouthd.json = 모드 컨트롤러 인벤토리(엽굵 전용 패널 버튼은 뺌, 배경은 모드 9칸 배경 저사양 그림을 v2/yg 에)
#   0touch 쪽 무기 교체 탭 터치 영역을 모드 위치로. 용병 화면은 원본에 칸 위젯이 이미 있어 표 값만 바꿈.
# 사용: inv_build.py <RomFS> <모드 data 상위> <출력폴더> <추가 tsv>
import json, os, re, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_path as P
ROM, MODD, OUT, TSV = sys.argv[1:5]
O_FILES = sys.argv[5] if len(sys.argv) > 5 else '/tmp/ygv/files'   # 우리 아이템 표(도박 목록용)
os.makedirs(OUT, exist_ok=True); lines = []
def rows(t):
    L = [l.rstrip('\r\n').split('\t') for l in t.split('\n') if l.strip()]
    h = L[0]; return h, [r + [''] * (len(h) - len(r)) for r in L[1:] if r[0] != 'Expansion']
B = bytearray(P.read(ROM, 'data/global/excel/inventory.bin')); n = struct.unpack_from('<I', B)[0]; R = 240
vh, vr = rows(P.read(ROM, 'data/global/excel/inventory.txt').decode('latin1')); assert len(vr) == n
mh, mr = rows(open(MODD + '/data/global/excel/inventory.txt', encoding='latin1').read()); M = {r[0]: dict(zip(mh, r)) for r in mr}
BLK = [('inv', 0), ('grid', 20), ('rArm', 40), ('torso', 60), ('lArm', 80), ('head', 100), ('neck', 120), ('rHand', 140), ('lHand', 160), ('belt', 180), ('feet', 200), ('gloves', 220)]
num = lambda s: int(float(s)) if s.strip() else 0
CLS = ('Amazon', 'Sorceress', 'Necromancer', 'Paladin', 'Barbarian', 'Druid', 'Assassin', 'Warlock')
done = []
for i, r in enumerate(vr):
    name = r[0]; base = name[:-1] if name.endswith('2') else name
    cube = name in ('Transmogrify Box Page 1', 'Transmogrify Box2')   # 큐브 13×13
    if base not in CLS and base != 'Hireling' and not cube: continue
    g = M.get(name) or M.get('Amazon2' if name.endswith('2') else 'Amazon')
    o = 4 + i * R
    for b, off in BLK:
        for k, c in enumerate(('Left', 'Right', 'Top', 'Bottom')): struct.pack_into('<i', B, o + off + 4 * k, num(g[b + c]))
        if b == 'grid':
            B[o + 16] = num(g['gridX']) & 0xff; B[o + 17] = (8 if base in CLS else num(g['gridY'])) & 0xff   # 캐릭터: 10×8 하나(부적 효과는 인벤토리 어디서나)
            B[o + 36] = num(g['gridBoxWidth']) & 0xff; B[o + 37] = num(g['gridBoxHeight']) & 0xff
        elif b != 'inv':
            B[o + off + 16] = num(g[b + 'Width']) & 0xff; B[o + off + 17] = num(g[b + 'Height']) & 0xff
    done.append(name)
open(OUT + '/inventory.bin', 'wb').write(B); lines.append('data/global/excel/inventory.bin\t%s/inventory.bin' % OUT)
# 인벤토리 화면
L = json.load(open(MODD + '/data/global/ui/layouts/controller/playerinventoryexpansionlayouthd.json', encoding='utf-8-sig'))
DROP = {c['name'] for c in L['children'] if c['name'].startswith('hudStr')}   # 변환(convert) 버튼은 남김: 큐브 13×13 이라 엽굵처럼 인벤토리에서 변환
L['children'] = [c for c in L['children'] if c['name'] not in DROP]
for c in L['children']:
    if c['name'] == 'background': c['fields']['filename'] = 'Controller/Panel/InventoryPanel/V2/yg/InventoryBG2'
    if c['name'] == 'grid': c['fields']['cellCount'] = {'x': 10, 'y': 8}   # 화면엔 위 8줄만(아래 8줄 = 부적 소지품)
arm = {c['name']: c['fields']['rect'] for c in L['children'] if c['name'] in ('background_right_arm', 'background_left_arm')}
# 엽굵 PC 컨트롤러 레이아웃 파일을 통째로 쓰면 폰 게임이 그 파일을 버리고 원본 화면을 씀(데이터 39 실측: 원본 4줄 격자·배경 그대로).
# 원본 터치 레이아웃(xtouch)을 뼈대로, 같은 이름 위젯의 위치(rect)만 엽굵 값으로, 배경 그림·격자 줄 수만 바꿈
# 격자: 10×8 하나, 칸 원래 크기. 배경은 invbg_charm.py 가 10×8 로 다시 그림
GRIDF = {'rect': {'x': 194, 'y': 586}, 'cellCount': {'x': 10, 'y': 8}}
# 금화·허리띠를 격자 오른쪽 띠(주머니 아래)로: 패드 모드 하단 버튼 설명 줄이 원래 자리(맨 아래)를 가림. 터치 모드도 같이(0touch 는 xtouch 를 이어받음)
# 원래 금화 칸 그림 왼쪽 위(322,1478) 기준 금화 버튼 +14,+28 / 금액 +73,+32, 허리띠 칸 그림(682,1478) 기준 허리띠 +3,+7. 허리띠는 칸이 4개라 오른쪽 띠(약 400)에 맞게 0.8배
GX, GY, BX, BY, BS = 1182, 915, 1178, 1030, 0.8
MOVE = {'gold_button': {'rect': {'x': GX + 14, 'y': GY + 28}}, 'gold_amount': {'rect': {'x': GX + 73, 'y': GY + 32}},
        'Belt': {'rect': {'x': BX + round(3 * BS), 'y': BY + round(7 * BS)}, 'scale': BS}}
FRAMES = [{'type': 'ImageWidget', 'name': 'yg_gold_frame', 'fields': {'rect': {'x': GX, 'y': GY}, 'filename': 'Controller/Panel/InventoryPanel/V2/yg/InvGold'}},
          {'type': 'ImageWidget', 'name': 'yg_belt_frame', 'fields': {'rect': {'x': BX, 'y': BY}, 'filename': 'Controller/Panel/InventoryPanel/V2/yg/InvBelt'}}]
def _frames(ch):   # 배경 바로 뒤에 칸 그림(금화·허리띠 위젯보다 먼저 = 아래에 그려짐)
    i = next((k for k, c in enumerate(ch) if c.get('name') == 'background'), 0); ch[i + 1:i + 1] = [json.loads(json.dumps(x)) for x in FRAMES]
def _loose(t):
    t = re.sub(r'//[^\n]*', '', t); t = re.sub(r',(\s*[}\]])', r'\1', t); return json.loads(t)
V = _loose(P.read(ROM, 'data/global/ui/layouts/xtouch_lay/playerinventoryexpansionlayouthd.json').decode('utf-8-sig'))
MR = {c['name']: c.get('fields', {}) for c in L['children']}
def _walk(ch):
    for c in ch:
        f = c.setdefault('fields', {}); m = MR.get(c['name'], {})
        if 'rect' in m: f['rect'] = m['rect']
        if 'anchor' in m: f['anchor'] = m['anchor']
        if c['name'] == 'background': f['filename'] = 'Controller/Panel/InventoryPanel/V2/yg/InventoryBG2'
        if c['name'] == 'grid': f.update(GRIDF)
        if c['name'] in MOVE: f.update(MOVE[c['name']])
        _walk(c.get('children', []))
_walk(V['children']); _frames(V['children'])
names = {c['name'] for c in V['children']}
if 'grid' not in names: V['children'].append({'type': 'InventoryGridWidget', 'name': 'grid', 'fields': dict(GRIDF)})
L = V
json.dump(L, open(OUT + '/inv_xt.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
lines.append('data/global/ui/layouts/xtouch_lay/playerinventoryexpansionlayouthd.json\t%s/inv_xt.json' % OUT)
# 패드(컨트롤러) 모드는 Controller/ 경로를 그대로 씀 → 원본 컨트롤러 레이아웃도 같은 방식으로(위치·배경·격자) | pad mode uses the Controller/ path as is
C = _loose(P.read(ROM, 'data/global/ui/layouts/controller/playerinventoryexpansionlayouthd.json').decode('utf-8-sig'))
_walk(C['children']); _frames(C['children'])
if 'grid' not in {c['name'] for c in C['children']}: C['children'].append({'type': 'InventoryGridWidget', 'name': 'grid', 'fields': dict(GRIDF)})
json.dump(C, open(OUT + '/inv_ct.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
lines.append('data/global/ui/layouts/controller/playerinventoryexpansionlayouthd.json\t%s/inv_ct.json' % OUT)
src = MODD + '/data/hd/global/ui/controller/panel/inventorypanel/v2/inventorybg2.lowend.sprite'
import subprocess; subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'invbg_charm.py'), src, OUT + '/inventorybg2.sprite'], check=True)
lines.append('+data/hd/global/ui/controller/panel/inventorypanel/v2/yg/inventorybg2.sprite\t%s/inventorybg2.sprite' % OUT)
# 금화·허리띠 칸 그림(배경에서 잘라낸 것)을 새 그림 파일로(DXT5, 원본 컨트롤러 그림 머리 빌림; 1픽셀 = 레이아웃 2단위)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'ios', 'tools'))
_av = sys.argv; sys.argv = sys.argv[:1]; import gen_widestash_art as _G; sys.argv = _av
from PIL import Image as _Im
_L = _G.lib(); _hb = _G.orig(ROM, 'stash/v2/stashpanelbg')
for _nm, _sc in (('gold', 1.0), ('belt', BS)):
    _im = _Im.open(OUT + '/inventorybg2.sprite.%s.png' % _nm).convert('RGBA')
    if _sc != 1.0: _im = _im.resize((round(_im.width * _sc), round(_im.height * _sc)), _Im.LANCZOS)
    open(OUT + '/inv%s.sprite' % _nm, 'wb').write(_G.pack(_L, _hb, _G.bc3(_im), _im.width, _im.height, _im.width))
    lines.append('+data/hd/global/ui/controller/panel/inventorypanel/v2/yg/inv%s.sprite\t%s/inv%s.sprite' % (_nm, OUT, _nm))
t = P.read(ROM, 'data/global/ui/layouts/0touch_console_switch_lay/playerinventoryexpansionlayouthd.json').decode('utf-8-sig')
for w, key in (('weaponswap_right_arm', 'background_right_arm'), ('weaponswap_left_arm', 'background_left_arm')):
    a = arm[key]
    t, k = re.subn(r'("name": "%s",\s*"fields": \{.*?"rect": \{ "x": )\d+(, "y": )\d+' % w, lambda m: m.group(1) + str(a['x']) + m.group(2) + str(a['y']), t, count=1, flags=re.S)
    assert k == 1, w
# 백보낭·보관 버튼은 격자 오른쪽 빈 띠로(호스트 dm_pouch.c 도 엽굵 모드에서 같은 좌표)
t, k1 = re.subn(r'("name": "TouchPouch", "fields": \{ "rect": \{ "x": )\d+, "y": \d+, "width": 280, "height": 128 \}', r'\g<1>1187, "y": 800, "width": 280, "height": 128, "scale": 0.66 }', t)
t, k2 = re.subn(r'("name": "TouchPouchIcon", "fields": \{ "rect": \{ "x": )\d+, "y": \d+, "scale": 0.95 \}', r'\g<1>1197, "y": 809, "scale": 0.62 }', t)
t, k3 = re.subn(r'("name": "TouchPouchCount", "fields": \{ "rect": \{ "x": )\d+, "y": \d+, "width": 140, "height": 128 \}', r'\g<1>1255, "y": 800, "width": 110, "height": 85 }', t)
t, k4 = re.subn(r'("name": "TouchStore", "fields": \{ "rect": \{ "x": )\d+, "y": \d+, "width": 366, "scale": 0.74 \}', r'\g<1>1187, "y": 700, "width": 366, "scale": 0.5 }', t)
# 「부적함」 버튼 없음: 인벤토리는 10×8 하나, 부적 효과는 인벤토리 어디서나(원래 게임대로)
assert k1 == k2 == k3 == k4 == 1, (k1, k2, k3, k4)
t = t.replace('"basedOn": "Controller/PlayerInventoryExpansionLayoutHD.json"', '"basedOn": "Xtouch_lay/PlayerInventoryExpansionLayoutHD.json"', 1)   # 위 터치 레이아웃을 확실히 이어받게(경로 바꿔치기에 기대지 않음)
open(OUT + '/inv_0t.json', 'w', encoding='utf-8').write(t)
lines.append('data/global/ui/layouts/0touch_console_switch_lay/playerinventoryexpansionlayouthd.json\t%s/inv_0t.json' % OUT)
# 큐브 화면(13×13): 터치판 큐브 화면에 엽굵 배경·격자 위치, 큐브 안 변환 버튼은 격자 아래로
for _cl, _cn in (('xtouch_lay', 'cube_xt.json'), ('controller', 'cube_ct.json')):   # 터치판·패드판 둘 다
  t = P.read(ROM, 'data/global/ui/layouts/%s/horadriccubelayouthd.json' % _cl).decode('utf-8-sig')
  t, a = re.subn(r'"Controller/Panel/HoradricCube/V2/HoradricCubeBG"', '"Controller/Panel/InventoryPanel/V2/yg/HoradricCubeBG2"', t)
  t, b_ = re.subn(r'("name": "grid",\s*"fields": \{\s*"rect": \{ "x": )\d+(, "y": )\d+', r'\g<1>12\g<2>6', t)
  t, c_ = re.subn(r'("name": "convert",\s*"fields": \{\s*"rect": \{ "x": )\d+(, "y": )\d+', r'\g<1>589\g<2>1300', t)
  if not (a == b_ == 1): print('큐브 화면 건너뜀', _cl, a, b_, c_); continue
  open(OUT + '/' + _cn, 'w', encoding='utf-8').write(t)
  lines.append('data/global/ui/layouts/%s/horadriccubelayouthd.json\t%s/%s' % (_cl, OUT, _cn))
open(OUT + '/horadriccubebg2.sprite', 'wb').write(open(MODD + '/data/hd/global/ui/controller/panel/horadriccube/v2/horadriccubebg2.lowend.sprite', 'rb').read())
lines.append('+data/hd/global/ui/controller/panel/inventorypanel/v2/yg/horadriccubebg2.sprite\t%s/horadriccubebg2.sprite' % OUT)
# 도박 목록: 모드 gamble.txt 의 코드 중 아이템 표에 있는 것 전부(12B: 코드 4 + 0 8)
G = bytearray(open(O_FILES + '/gamble.bin', 'rb').read()); gn = struct.unpack_from('<I', G)[0]
have = {bytes(G[4 + i * 12:8 + i * 12]).strip(b' \0').decode('latin1') for i in range(gn)}
codes = set()
for tb in ('weapons', 'armor', 'misc'):
    xb = open('%s/%s.bin' % (O_FILES, tb), 'rb').read(); xn = struct.unpack_from('<I', xb)[0]
    codes |= {xb[4 + i * 448 + 128:4 + i * 448 + 132].strip(b' \0').decode('latin1') for i in range(xn)}
gh_, gr_ = rows(open(MODD + '/data/global/excel/gamble.txt', encoding='latin1').read())
add = [r[1] for r in gr_ if len(r) > 1 and r[1] and r[1] in codes and r[1] not in have]
for c in add: G += (c + '    ')[:4].encode() + bytes(8)
struct.pack_into('<I', G, 0, gn + len(add)); open(OUT + '/gamble.bin', 'wb').write(G)
lines.append('data/global/excel/gamble.bin\t%s/gamble.bin' % OUT)
print('큐브 13×13 화면, 도박 목록 +%d %s' % (len(add), add))
open(TSV, 'w').write('\n'.join(lines) + '\n')
print('인벤토리 표 %d줄(%s…), 화면: 엽굵 전용 버튼 %d개 뺌, 무기 교체 탭 %s' % (len(done), ', '.join(done[:3]), len(DROP), arm))

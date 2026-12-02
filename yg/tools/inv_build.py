# 인벤토리 세로 9칸(엽굵) + 용병 장비칸(목걸이·반지·장갑·벨트·신발)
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
    if base not in CLS and base != 'Hireling': continue
    g = M.get(name) or M.get('Amazon2' if name.endswith('2') else 'Amazon')
    o = 4 + i * R
    for b, off in BLK:
        for k, c in enumerate(('Left', 'Right', 'Top', 'Bottom')): struct.pack_into('<i', B, o + off + 4 * k, num(g[b + c]))
        if b == 'grid':
            B[o + 16] = num(g['gridX']) & 0xff; B[o + 17] = num(g['gridY']) & 0xff
            B[o + 36] = num(g['gridBoxWidth']) & 0xff; B[o + 37] = num(g['gridBoxHeight']) & 0xff
        elif b != 'inv':
            B[o + off + 16] = num(g[b + 'Width']) & 0xff; B[o + off + 17] = num(g[b + 'Height']) & 0xff
    done.append(name)
open(OUT + '/inventory.bin', 'wb').write(B); lines.append('data/global/excel/inventory.bin\t%s/inventory.bin' % OUT)
# 인벤토리 화면
L = json.load(open(MODD + '/data/global/ui/layouts/controller/playerinventoryexpansionlayouthd.json', encoding='utf-8-sig'))
DROP = {'convert'} | {c['name'] for c in L['children'] if c['name'].startswith('hudStr')}
L['children'] = [c for c in L['children'] if c['name'] not in DROP]
for c in L['children']:
    if c['name'] == 'background': c['fields']['filename'] = 'Controller/Panel/InventoryPanel/V2/yg/InventoryBG2'
arm = {c['name']: c['fields']['rect'] for c in L['children'] if c['name'] in ('background_right_arm', 'background_left_arm')}
json.dump(L, open(OUT + '/inv_xt.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
lines.append('data/global/ui/layouts/xtouch_lay/playerinventoryexpansionlayouthd.json\t%s/inv_xt.json' % OUT)
src = MODD + '/data/hd/global/ui/controller/panel/inventorypanel/v2/inventorybg2.lowend.sprite'
open(OUT + '/inventorybg2.sprite', 'wb').write(open(src, 'rb').read())
lines.append('+data/hd/global/ui/controller/panel/inventorypanel/v2/yg/inventorybg2.sprite\t%s/inventorybg2.sprite' % OUT)
t = P.read(ROM, 'data/global/ui/layouts/0touch_console_switch_lay/playerinventoryexpansionlayouthd.json').decode('utf-8-sig')
for w, key in (('weaponswap_right_arm', 'background_right_arm'), ('weaponswap_left_arm', 'background_left_arm')):
    a = arm[key]
    t, k = re.subn(r'("name": "%s",\s*"fields": \{.*?"rect": \{ "x": )\d+(, "y": )\d+' % w, lambda m: m.group(1) + str(a['x']) + m.group(2) + str(a['y']), t, count=1, flags=re.S)
    assert k == 1, w
open(OUT + '/inv_0t.json', 'w', encoding='utf-8').write(t)
lines.append('data/global/ui/layouts/0touch_console_switch_lay/playerinventoryexpansionlayouthd.json\t%s/inv_0t.json' % OUT)
open(TSV, 'w').write('\n'.join(lines) + '\n')
print('인벤토리 표 %d줄(%s…), 화면: 엽굵 전용 버튼 %d개 뺌, 무기 교체 탭 %s' % (len(done), ', '.join(done[:3]), len(DROP), arm))

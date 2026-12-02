# 엽굵 모드의 HD 아이템 그림(인벤 .sprite, 바닥 모델 .json)을 새 아이템에 연결.
# 오버레이는 "기존 폴더 아래 새 하위 폴더 하나"만 추가할 수 있으므로, 모드 그림을 misc/yg/ 한 폴더에 평평하게 넣는다.
# 사용: hdimg_build.py <모드 data 상위폴더> <RomFS> <newitems.txt> <items.json(고칠 파일)> <출력폴더> <추가 tsv>
import json, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_overlay as C, casc_path as P
from pathlib import Path

mod, romfs, newitems, items_json, out, tsv = sys.argv[1:7]
def load(f):
    d = {}
    for x in json.loads(open(f, 'rb').read().decode('utf-8-sig')): d.update(x)
    return d
M = load(mod + '/data/hd/items/items.json')
van = P._paths(C.load_vfs1(Path(romfs)))
codes = [c.strip() for c in open(newitems).read().replace('\n', ',').split(',') if c.strip()]
SPR = mod + '/data/hd/global/ui/items/misc/'
GND = mod + '/data/hd/items/misc/'
os.makedirs(out, exist_ok=True)
items = json.loads(open(items_json, 'rb').read().decode('utf-8-sig'))
pos = {next(iter(x)): i for i, x in enumerate(items)}
lines = []; done = {}; nmod = nvan = ngnd = 0
for c in codes:
    a = M.get(c, {}).get('asset')
    if not a: continue
    if os.path.exists(SPR + a + '.sprite'):
        if a not in done:
            flat = re.sub(r'[^a-z0-9_]', '_', a.lower().replace('/', '_'))
            # 모바일판은 칸당 49px 그림(.sprite 하나)만 씀 → 모드의 저사양(.lowend) 그림이 그 크기와 같음
            src = SPR + a + ('.lowend.sprite' if os.path.exists(SPR + a + '.lowend.sprite') else '.sprite')
            shutil.copy(src, out + '/' + flat + '.sprite')
            lines.append('+data/hd/global/ui/items/misc/yg/%s.sprite\t%s/%s.sprite' % (flat, out, flat))
            g = GND + a + '.json'
            if os.path.exists(g):
                refs = re.findall(r'"path"\s*:\s*"([^"]+)"', open(g, encoding='utf-8-sig').read())
                if all(r.lower() in van or r.lower()[:-6] + '_lod0.model' in van for r in refs):
                    shutil.copy(g, out + '/' + flat + '.json'); ngnd += 1
                    lines.append('+data/hd/items/misc/yg/%s.json\t%s/%s.json' % (flat, out, flat))
            done[a] = 'yg/' + flat
        asset = done[a]; nmod += 1
    elif ('data/hd/global/ui/items/misc/' + a.lower() + '.sprite') in van:
        asset = a; nvan += 1
    else:
        continue
    e = {c: {'asset': asset}}
    if c in pos: items[pos[c]] = e
    else: items.append(e)
open(items_json, 'w', encoding='utf-8').write(json.dumps(items, ensure_ascii=False, indent=1))
open(tsv, 'w').write('\n'.join(lines) + '\n')
print('모드 그림 %d (파일 %d, 바닥모델 %d), 원본 그림 %d, 코드 %d' % (nmod, len(lines), ngnd, nvan, len(codes)))

# 엽굵 새 유니크의 전용 그림(uniques.json)을 연결. 그림 이름은 normal/uber/ultra 세 칸.
# - 원본에 있는 그림이면 그대로
# - 모드 전용이면 모바일 크기(.lowend) 인벤 그림을 <종류>/yg/u_<이름>.sprite 로 넣고, 3D 모델(장착·바닥)은 그 유니크 바탕 아이템의 원본 모델 json 을 복사
#   (모델을 못 구하는 무기·방어구는 전용 그림을 포기하고 바탕 그림으로 — 모델 없는 무기를 들면 위험해서)
# 사용: uniqimg_build.py <모드 data 상위> <RomFS> <files 폴더(items.json 최종본)> <유니크 확장 txt> <그림 출력폴더> <추가 tsv>
import json, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_overlay as C, casc_path as P
from pathlib import Path
MODD, ROM, O, UTXT, IMGO, TSV = sys.argv[1:7]
van = P._paths(C.load_vfs1(Path(ROM)))
def jl(b):
    d = {}
    for x in json.loads(b.decode('utf-8-sig')): d.update(x)
    return d
M = jl(open(MODD + '/data/hd/items/uniques.json', 'rb').read())
VL = json.loads(P.read(ROM, 'data/hd/items/uniques.json').decode('utf-8-sig')); V = {}
for x in VL: V.update(x)
IJ = jl(open(O + '/items.json', 'rb').read())
L = [l.rstrip('\r\n').split('\t') for l in open(UTXT, encoding='latin1')]; h = L[0]
key = lambda s: re.sub(r'\s+', '_', s.strip().lower())
U = {}
for r in L[1:]:
    if r and r[0]: U.setdefault(key(r[0]), r[h.index('code')]); U.setdefault(key(r[0]).replace("'", ''), r[h.index('code')])
os.makedirs(IMGO, exist_ok=True)
lines = []; done = {}; st = {'원본 그림': 0, '모드 그림': 0, '바탕 그림': 0, '건너뜀': 0}
def cat_of(a):
    for c in ('weapon', 'armor', 'misc'):
        if ('data/hd/global/ui/items/%s/%s.sprite' % (c, a.lower())) in van: return c, 'van'
    for c in ('weapon', 'armor', 'misc'):
        if os.path.exists('%s/data/hd/global/ui/items/%s/%s.lowend.sprite' % (MODD, c, a)): return c, 'mod'
    return None, None
out = []
for k, ent in M.items():
    if k in V: continue
    base = IJ.get(U.get(k, ''), {}).get('asset')
    new = {}
    for tier, a in (ent.items() if isinstance(ent, dict) else (('normal', ent), ('uber', ent), ('ultra', ent))):
        c, where = cat_of(a)
        if where == 'van': new[tier] = a; st['원본 그림'] += 1; continue
        if where == 'mod':
            flat = 'u_' + re.sub(r'[^a-z0-9_]', '_', a.lower().replace('/', '_'))
            jp = ('data/hd/items/%s/%s.json' % (c, base.lower())) if base and not base.startswith('yg/') else None
            if c != 'misc' and not (jp and jp in van):
                if base: new[tier] = base; st['바탕 그림'] += 1
                continue
            if flat not in done:
                shutil.copy('%s/data/hd/global/ui/items/%s/%s.lowend.sprite' % (MODD, c, a), '%s/%s_%s.sprite' % (IMGO, c, flat))
                lines.append('+data/hd/global/ui/items/%s/yg/%s.sprite\t%s/%s_%s.sprite' % (c, flat, IMGO, c, flat))
                if jp and jp in van:
                    open('%s/%s_%s.json' % (IMGO, c, flat), 'wb').write(P.read(ROM, jp))
                    lines.append('+data/hd/items/%s/yg/%s.json\t%s/%s_%s.json' % (c, flat, IMGO, c, flat))
                done[flat] = 1
            new[tier] = 'yg/' + flat; st['모드 그림'] += 1; continue
        if base: new[tier] = base; st['바탕 그림'] += 1
        else: st['건너뜀'] += 1
    if new:
        for tier in ('normal', 'uber', 'ultra'): new.setdefault(tier, new.get('normal') or next(iter(new.values())))
        out.append({k: new})
open(O + '/uniques.json', 'w', encoding='utf-8').write(json.dumps(VL + out, ensure_ascii=False, indent=1))
lines.append('data/hd/items/uniques.json\t%s/uniques.json' % O)
open(TSV, 'w').write('\n'.join(lines) + '\n')
print('새 유니크 그림 %d개 항목, %s, 파일 %d' % (len(out), st, len(lines) - 1))

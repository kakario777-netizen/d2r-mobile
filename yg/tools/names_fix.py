# 엽굵 아이템 이름을 모드 원래 이름으로 되돌리고, 모드에만 있는 문자열 키(인형·도감·닉네임 유니크 이름, 속성 설명 등)를 채움.
# - item-names / item-runes: 앞 색 코드를 ÿc; 로 바꿔 둔 항목 → 모드 원문(모드 전용 아이콘 글자 U+E000–F8FF 만 뺌)
# - item-gems / item-nameaffixes / item-modifiers: 우리 파일 어디에도 없는 모드 키를 그 파일에 추가(새 id 는 전체 최대값 다음부터)
# 사용: names_fix.py <모드 strings 폴더> <우리 strings 폴더(files)> <RomFS>
import json, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dm', 'tools'))
MOD, OUT, ROM = sys.argv[1:4]
import unicodedata
class _P:   # 모드 전용 글꼴 아이콘(사용자 영역·미할당 글자: U+E000–F8FF, U+FFBF 등)은 모바일 글꼴에 없어 네모로 나옴 → 뺌
    @staticmethod
    def sub(r, t): return ''.join(ch for ch in t if unicodedata.category(ch) not in ('Co', 'Cn'))
PUA = _P()
def clean(e):
    e = dict(e)
    for lang in list(e):
        if isinstance(e[lang], str) and lang not in ('Key',): e[lang] = PUA.sub('', e[lang])
    return e
FILES = ['item-names', 'item-runes', 'item-gems', 'item-nameaffixes', 'item-modifiers']
ours = {f: json.load(open('%s/%s.json' % (OUT, f), encoding='utf-8-sig')) for f in FILES}
mod = {f: json.load(open('%s/%s.json' % (MOD, f), encoding='utf-8-sig')) for f in FILES}
have = set(); maxid = 0; vids = set()
for f in FILES:
    for e in ours[f]: have.add(e['Key']); maxid = max(maxid, e['id'])
# 덮어쓰지 않는 원본 문자열 파일 전부(ui·keybinds·skills 등)의 키와 id — 새 키 id 가 겹치면 엉뚱한 글자가 뜸
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_overlay as C, casc_path as CP
from pathlib import Path
for k in CP._paths(C.load_vfs1(Path(ROM))):
    if not (k.startswith('data/local/lng/strings') and k.endswith('.json')) or 'legacy' in k or 'meta' in k: continue
    if k[22:].lstrip('/')[:-5] in FILES: continue
    try:
        for e in json.loads(CP.read(ROM, k).decode('utf-8-sig')): have.add(e['Key']); vids.add(e['id'])
    except BaseException: pass
rev = 0
for f in ('item-names', 'item-runes'):
    m = {e['Key']: clean(e) for e in mod[f]}
    for e in ours[f]:
        k = e['Key']; v = e.get('koKR') or ''
        if k in m and v.startswith('ÿc;') and v != m[k].get('koKR'):
            for lang in ('koKR', 'enUS'):
                if m[k].get(lang): e[lang] = m[k][lang]
            rev += 1
add = 0
used = {e['id'] for f in FILES for e in ours[f]} | vids
free = (i for i in range(1, 65536) if i not in used)   # 문자열 id 는 16비트: 빈 번호를 씀
for f in FILES:
    for e in mod[f]:
        if e['Key'] in have: continue
        e = clean(e); e['id'] = next(free); ours[f].append(e); have.add(e['Key']); add += 1
# 모드가 skills·npcs·shrines·ui 문자열에 둔 새 키(능력치 설명 DeathStat·KillStat, 칭호 유니크 'nickname ar' 등)는 item-modifiers 에 넣음(게임은 id 로 찾음)
for f in ('skills', 'npcs', 'shrines', 'ui'):
    try: src = json.load(open('%s/%s.json' % (MOD, f), encoding='utf-8-sig'))
    except Exception: continue
    for e in src:
        if e['Key'] in have: continue
        e = clean(e); e['id'] = next(free); ours['item-modifiers'].append(e); have.add(e['Key']); add += 1
for f in FILES:
    for e in ours[f]:
        for lang in list(e):
            if lang not in ('Key', 'id') and isinstance(e[lang], str): e[lang] = PUA.sub('', e[lang])
# 모드 원래 id 가 아닌 줄(모드 id 가 16비트를 넘거나 새로 넣은 키)은 전부 높은 빈 구간으로 옮김.
# 예전엔 1번부터 빈 번호를 채웠는데, 원본 ui.json 등 한국어 글자 파일은 여기 RomFS 에 없는 묶음(27번)에 있어 못 읽으니
# 낮은 번호가 원본 메뉴 글자 id 와 겹침 → 게임 글자 전체가 깨지고 그 글자를 그리느라 렉(데이터 31 실측). 모드 파일 어디에도 안 쓰는 37038–46534 구간만 씀
vanv = set(vids)   # 여기서 읽히는 원본 id(keybinds 등)
modid = {}
for f in os.listdir(MOD):
    if f.endswith('.json'):
        try:
            for e in json.load(open('%s/%s' % (MOD, f), encoding='utf-8-sig')):
                if isinstance(e, dict) and 'id' in e: modid.setdefault(e['Key'], e['id']); vids.add(e['id'])
        except Exception: pass
band = iter(i for i in range(37038, 46535) if i not in vids)
moved = 0; taken = {e['id'] for f in FILES for e in ours[f] if modid.get(e['Key']) == e['id']}
for f in FILES:
    for e in ours[f]:
        m = modid.get(e['Key'])
        if m is None or m == e['id']: continue   # 모드에 없는 키(원본 그대로) / 이미 모드 id
        if m <= 65535 and m not in taken and m not in vanv: e['id'] = m   # 모드가 쓰던 id 로 되돌림
        else: e['id'] = next(band)
        taken.add(e['id']); moved += 1
print('높은 구간으로 옮긴 id %d' % moved)
for f in FILES: json.dump(ours[f], open('%s/%s.json' % (OUT, f), 'w', encoding='utf-8-sig'), ensure_ascii=False, indent=2)
print('원래 이름으로 %d, 빠진 키 추가 %d' % (rev, add))

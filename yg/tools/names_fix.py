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
#  단, 엽굵 표(excel txt)가 실제로 쓰는 키만(DeathStat·KillStat·DiabFire·DiabLight·nickname ar 등). 나머지 약 490개(신규 스킬·안내 창 글자)는
#  넣으면 게임 글자 표 전체가 깨짐(데이터 38 실측) → 안 넣고, 예전 실행에서 들어간 것도 뺌
import glob as _g
_cells = set()
for _t in _g.glob(os.environ.get('YG_TBX', '/tmp/tbx') + '/*.txt'):   # 우리가 만든 표(엽굵 신규 스킬 등은 뺀 것) 기준
    for _l in open(_t, encoding='latin1'): _cells.update(_l.rstrip('\r\n').split('\t'))
_extra = set()
_cells |= {'DeathStat', 'KillStat', 'DiabFire', 'DiabLight', 'nickname ar'}   # 체인 첫 단계라 /tmp/tbx 가 아직 원본일 수 있음: 우리 표가 실제로 쓰는 추가 키(데이터 38 때 전체 표에서 확인)
for f in ('skills', 'npcs', 'shrines', 'ui'):
    try: src = json.load(open('%s/%s.json' % (MOD, f), encoding='utf-8-sig'))
    except Exception: continue
    for e in src:
        _extra.add(e['Key'])
        if e['Key'] in have or e['Key'] not in _cells: continue
        e = clean(e); e['id'] = next(free); ours['item-modifiers'].append(e); have.add(e['Key']); add += 1
_modim = {e['Key'] for e in mod['item-modifiers']}
import zlib as _z
_MAN = os.environ.get('YG_BASE_MANIFEST', '/mnt/user-data/uploads/S2X for D2R_v1.0.34.0_Reign of the Warlock DLC/S2X/D2R Mobile/data/base_manifest.psv')
vkey0 = set()
for _l in open(_MAN, encoding='utf-8'):
    if _l.startswith('data:data/local/lng/strings/item-modifiers.json|'):
        _f = _l.split('|'); _ek = bytes.fromhex(_f[6])
        with open('%s/data/%02d-%08d.data' % (ROM, _ek[9], _ek[10]), 'rb') as _h: _h.seek(int.from_bytes(_ek[11:16], 'big')); _raw = _h.read(int(_f[7]))
        try: _raw = _z.decompress(_raw)
        except _z.error: pass
        vkey0 = {e['Key'] for e in json.loads(_raw.decode('utf-8-sig'))}
assert vkey0, '원본 item-modifiers 를 못 읽음'
_b = len(ours['item-modifiers'])
ours['item-modifiers'] = [e for e in ours['item-modifiers'] if not (e['Key'] in _extra and e['Key'] not in _modim and e['Key'] not in _cells and e['Key'] not in vkey0)]
print('안 쓰는 추가 키 뺌 %d' % (_b - len(ours['item-modifiers'])))
for f in FILES:
    for e in ours[f]:
        for lang in list(e):
            if lang not in ('Key', 'id') and isinstance(e[lang], str): e[lang] = PUA.sub('', e[lang])
# 문자열 id 정리(데이터 31·32 실측: 글자 깨짐·렉):
#  - 원본에 있는 키는 원본 id 그대로(원본 id 는 기본 묶음 목록 base_manifest.psv 로 모든 strings*.json 을 직접 읽어 얻음, 최대 27022)
#  - 엽굵에만 있는 키는 27023–32767 에 차례로. 게임은 id 를 부호 있는 16비트로 다루는지 32768 이상(엽굵 PC id 는 65290 까지)이면 글자 전체가 깨짐
import zlib
MAN = os.environ.get('YG_BASE_MANIFEST', '/mnt/user-data/uploads/S2X for D2R_v1.0.34.0_Reign of the Warlock DLC/S2X/D2R Mobile/data/base_manifest.psv')
vkey = {}; vall = set()
for l in open(MAN, encoding='utf-8'):
    if not l.startswith('data:data/local/lng/strings') or '.json|' not in l: continue
    fl = l.rstrip('\n').split('|'); ek = bytes.fromhex(fl[6])
    try:
        with open('%s/data/%02d-%08d.data' % (ROM, ek[9], ek[10]), 'rb') as h: h.seek(int.from_bytes(ek[11:16], 'big')); raw = h.read(int(fl[7]))
        try: raw = zlib.decompress(raw)
        except zlib.error: pass
        for e in json.loads(raw.decode('utf-8-sig')):
            if isinstance(e, dict) and 'id' in e and 'Key' in e: vkey.setdefault(e['Key'], e['id']); vall.add(e['id'])
    except Exception: pass
assert len(vall) > 5000, '원본 문자열 id 를 못 읽음(base_manifest 경로 확인)'
nid = iter(i for i in range(1, max(vall)) if i not in vall); moved = 0   # 원본 최대 id 아래의 빈 번호(원본 id 전부를 알고 있으니 안 겹침). 최대값 위(27023~)를 쓰면 메뉴 글자가 깨짐(데이터 33 실측)
IDF = FILES + ['shrines', 'levels', 'monsters']   # 우리가 덮어쓰는 문자열 파일 전부
for f in IDF:
    if f not in ours: ours[f] = json.load(open('%s/%s.json' % (OUT, f), encoding='utf-8-sig'))
for f in IDF:
    for e in ours[f]:
        want = vkey[e['Key']] if e['Key'] in vkey else next(nid)
        if want != e['id']: e['id'] = want; moved += 1
print('문자열 id: 원본 키 원본 id, 엽굵 키는 원본 최대 %d 아래 빈 번호 (바꾼 줄 %d)' % (max(vall), moved))
# 원본 줄 모양 그대로: 필드 순서·언어 14개 정확히(엽굵 데이터에 qlPL·qtBR 같은 오타 필드가 있어 plPL·ptBR 가 빠진 줄이 93개),
# 한 언어 글자가 원본 최대(1625바이트)를 넘지 않게(엽굵 안내 글 Offmod02 등은 11787바이트) — 둘 다 글자 표 전체를 깨뜨릴 수 있음(데이터 36: 우리 글자 파일만 빼면 정상)
SHAPE = ['id', 'Key', 'enUS', 'zhTW', 'deDE', 'esES', 'frFR', 'itIT', 'koKR', 'plPL', 'esMX', 'jaJP', 'ptBR', 'ruRU', 'zhCN']
def cut(t, n=1500):
    b = t.encode('utf-8')
    return t if len(b) <= n else b[:n].decode('utf-8', 'ignore')
for f in IDF:
    ours[f] = [dict([('id', e['id']), ('Key', e['Key'])] + [(L, cut(str(e.get(L) or e.get({'plPL': 'qlPL', 'ptBR': 'qtBR'}.get(L, ''), '') or e.get('enUS') or ''))) for L in SHAPE[2:]]) for e in ours[f]]
# 원본엔 없는 두 가지 정리(데이터 37: item-modifiers 만 원본으로 바꾸면 정상):
#  - 키에 영어 아닌 글자(엽굵 'ChronicleItemModifierClassSkillRandomÿc3') → 원본 키는 전부 영문이라 게임 키 표가 깨질 수 있음: 그런 글자를 뺀 키로(겹치면 그 줄 버림)
#  - 원본 키의 %d 개수를 바꾼 글자(수량 'Quantity: %d of %d' 등) → 게임이 넘기는 값 수와 안 맞아 엉뚱한 값을 읽음: 원본 글자로 되돌림
import re as _re
_van = {}
for l in open(MAN, encoding='utf-8'):
    if not l.startswith('data:data/local/lng/strings/') or '.json|' not in l: continue
    fl = l.rstrip('\n').split('|'); ek = bytes.fromhex(fl[6]); nm = fl[0].split('/')[-1][:-5]
    if nm not in IDF: continue
    with open('%s/data/%02d-%08d.data' % (ROM, ek[9], ek[10]), 'rb') as h: h.seek(int.from_bytes(ek[11:16], 'big')); raw = h.read(int(fl[7]))
    try: raw = zlib.decompress(raw)
    except zlib.error: pass
    _van[nm] = {e['Key']: e for e in json.loads(raw.decode('utf-8-sig'))}
fixk = fixf = 0
for f in IDF:
    seen = {e['Key'] for e in ours[f] if e['Key'].isascii()}; out = []
    for e in ours[f]:
        if not e['Key'].isascii():
            k = ''.join(c for c in e['Key'] if c.isascii()); fixk += 1
            if not k or k in seen: continue
            e = dict(e); e['Key'] = k; seen.add(k)
        v = _van.get(f, {}).get(e['Key'])
        if v and any(str(e.get(L, '')).count('%') != str(v.get(L, '')).count('%') for L in ('enUS', 'koKR')):
            e = dict(v); e['id'] = v['id']; fixf += 1
        out.append(e)
    ours[f] = out
print('키 영문화 %d, %%자리 원본 복구 %d' % (fixk, fixf))
for f in IDF: ours[f].sort(key=lambda e: e['id'])   # 원본 파일처럼 id 오름차순(게임이 정렬돼 있다고 보고 찾음: 안 하면 엉뚱한 글자·빈칸, 데이터 34 실측)
for f in IDF: json.dump(ours[f], open('%s/%s.json' % (OUT, f), 'w', encoding='utf-8-sig'), ensure_ascii=False, indent=2)
print('원래 이름으로 %d, 빠진 키 추가 %d' % (rev, add))

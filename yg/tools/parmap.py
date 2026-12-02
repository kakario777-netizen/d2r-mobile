# 속성 파라미터 번호 맞추기: 엽굵은 스킬·몬스터를 '번호'로도 적는데, 이 게임(3.3, 워락 추가)과 엽굵의 번호가 다른 곳이 있음
# (스킬 281~290 은 서로 다른 스킬, 429번 이상은 엽굵 신규 스킬). 번호 → 엽굵 이름 → 이 게임 번호로 바꾸고, 없으면 그 속성 줄만 뺌.
#   스킬을 받는 속성 = properties 의 func1 11(타격 시 등)·12(무작위)·19(충전)·22(skill·aura·oskill)
#   몬스터를 받는 속성 = reanimate (몬스터 번호 = 우리 monstats 순서: 원본 + 엽굵 새 몬스터를 엽굵 순서로 뒤에, monsters_build 와 같음)
import os
def _rows(f):
    L = [l.rstrip('\r\n').split('\t') for l in open(f, encoding='latin1') if l.strip()]
    h = L[0]; return h, [dict(zip(h, r + [''] * (len(h) - len(r)))) for r in L[1:]]
class ParMap:
    def __init__(self, tbx, mod):
        _, ps = _rows(tbx + '/properties.txt')
        self.kind = {}
        for g in ps:
            f = g.get('func1', '')
            if f in ('11', '12', '19', '22'): self.kind[g['code'].lower()] = 'skill'
        self.kind['reanimate'] = 'mon'
        _, vs = _rows(tbx + '/skills.txt'); vs = [g for g in vs if g['skill'] and g['skill'] != 'Expansion']
        self.S = {}
        for i, g in enumerate(vs): self.S.setdefault(g['skill'].lower(), i)
        _, ms = _rows(mod + '/skills.txt')
        self.MS = {int(g['*Id']): g['skill'].lower() for g in ms if g.get('*Id', '').strip().isdigit()}
        _, vm = _rows(tbx + '/monstats.txt'); _, mm = _rows(mod + '/monstats.txt')
        vids = [g['Id'] for g in vm if g['Id'] and g['Id'] != 'Expansion']; vset = set(vids)
        self.MON = {k: i for i, k in enumerate(vids)}; n = len(vids)
        for g in mm:
            if g['Id'] and g['Id'] not in vset and g['Id'] not in self.MON: self.MON[g['Id']] = n; n += 1
        hc = '*hcIdx' if mm and '*hcIdx' in mm[0] else 'hcIdx'
        self.MM = {int(g[hc]): g['Id'] for g in mm if g.get(hc, '').strip().isdigit()}
        self.dropped = 0
    def fix(self, code, par):
        """반환: 이 게임에서 쓸 파라미터(int), 못 찾으면 None(그 속성 뺌). 스킬·몬스터 속성이 아니면 숫자 그대로 / 이름은 None 아님."""
        code = (code or '').lower(); par = (par or '').strip(); k = self.kind.get(code)
        isnum = par.lstrip('-').isdigit()
        if not k:
            return int(par) if isnum else (0 if not par else self.S.get(par.lower(), None))
        if not par: return 0
        if k == 'skill':
            name = self.MS.get(int(par)) if isnum else par.lower()
            v = self.S.get(name) if name is not None else None
        else:
            v = self.MON.get(self.MM.get(int(par), '')) if isnum else self.MON.get(par)
        if v is None: self.dropped += 1
        return v

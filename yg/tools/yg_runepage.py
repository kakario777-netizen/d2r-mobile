# 엽굵 룬 페이지: 창고의 원래 "룬" 탭(보물상자로 합치면서 숨겨 둔 페이지)을 엽굵 전용 룬 87종 칸으로 되살림.
# ① 바닥 그림: 보물상자 그림(gen_trove_art)을 바탕으로 칸 자리를 돌 표면으로 덮고, 원래 룬 페이지의 돌 칸 그림(축소 없이 원래 크기)을 격자로 붙임
# ② 화면 배치: 터치판·패드판 창고 배치 파일의 advancedstash_runes 컨테이너에 칸 위젯(물품 코드로 칸이 정해짐)을 넣음
# 사용: yg_runepage.py <원본 RomFS> <기본 오버레이까지 있는 RomFS> <새 룬 코드(쉼표)> <출력폴더>
import os, re, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'dm', 'ios', 'tools')); sys.path.insert(0, HERE)
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import gen_widestash_art as G, gen_trove_art as T, casc_path
from PIL import Image
ROMFS, ROMFS2, CODES, OUT = ARGS
codes = CODES.split(','); cr = [c for c in codes if c[0] == 'c']; hr = [c for c in codes if c[0] != 'c']
COLS, P, SZ, GAP, TOPY = 12, 52, 49, 16, 30          # 12열, 칸 간격 52px, 칸 49px(원래 크기), 강화 룬과 고급 룬 사이 16px
def geometry():
    g = {}; x0 = T.FR + (T.W - T.FR - T.FRR - ((COLS - 1) * P + SZ)) / 2
    def put(lst, y0):
        for i, c in enumerate(lst):
            r, k = divmod(i, COLS); n = min(COLS, len(lst) - r * COLS); xs = x0 + (COLS - n) * P / 2   # 마지막 줄은 가운데 정렬
            g[c] = (xs + k * P + SZ / 2, y0 + r * P + SZ / 2)
        return y0 + ((len(lst) + COLS - 1) // COLS) * P
    put(hr, put(cr, TOPY) + GAP)
    return g
def art():
    L = G.lib(); n = {k: G.decode(L, G.orig(ROMFS, v)) for k, v in G.ADV.items()}
    csh = G.decode(L, G.orig(ROMFS, 'charactersheet/v2/charactersheet_bg'))
    gems, runes, cons = n['AdvancedStash_Gems_Console'], n['AdvancedStash_Runes_Console'], n['AdvancedStash_Consumables_Console']
    out = T.build(gems, runes, cons, csh)
    tgt = T._stats(gems, [(165, 31, 178, 276), (226, 31, 239, 276), (287, 31, 300, 276)])
    st = T._stone(csh, T.W - 2 * T.FR + 6, T.H, tgt); band = st.crop((0, 0, st.width, T.YB - 14))
    out.paste(band, (T.FR - 3, 14))   # 보물상자의 칸·받침대·석판띠를 돌 표면으로 덮음(위 테두리·양옆 틀·아래 띠는 그대로)
    g = gems.crop((T.X0, 0, T.X1, T.H)); gw = g.width
    out.paste(g.crop((0, 0, T.FR - 3, T.YB)), (0, 0)); out.paste(g.crop((gw - T.FRR + 3, 0, gw, T.YB)), (T.W - T.FRR + 3, 0))
    pocket = runes.crop((93 - 4, 51 - 4, 93 + 45 + 4, 51 + 45 + 4))
    for c, (cx, cy) in geometry().items(): T._paste(out, pocket, cx, cy)
    b = G.orig(ROMFS, G.ADV['AdvancedStash_Runes_Console'])
    im = Image.new('RGBA', (652 + G.EX, runes.height)); im.paste(out, (T.X0, 0)); im.save(os.path.join(OUT, 'yg_runepage_preview.png'))
    ww, hh = im.size; open(os.path.join(OUT, 'advancedstash_runes_console.sprite'), 'wb').write(G.pack(L, b, G.bc3(im), ww, hh, ww))
def slots():
    out = {}
    for c, (cx, cy) in geometry().items():
        out[c] = (round((cx - SZ / 2 - (T.HALF - T.X0)) * 2), round((cy - SZ / 2) * 2) + 102, 98, 98)   # gen_trove_art.slots() 와 같은 좌표 환산
    return out
def layout(text):
    m = re.search(r'"name"\s*:\s*"advancedstash_runes"', text); i = text.find('"children"', m.end()); j = text.find('[', i)
    rows = ',\n'.join('                { "type": "AdvancedStashSlotWidget", "name": "%s", "fields": { "rect": { "width": %d, "height": %d, "x": %d, "y": %d }, "itemCode": "%s" } }' % (c, w, h, x, y, c)
                      for c, (x, y, w, h) in slots().items())
    k = j + 1; rest = text[k:]; close = rest.lstrip()
    return text[:k] + '\n' + rows + (',' if not close.startswith(']') else '') + rest
# 엽굵 모드판: 개인 창고 페이지 줄에 「<<」 첫 페이지 / 「>>」 끝 페이지 버튼(화살표 두 개를 겹쳐 그림). TouchPgPage 안에 넣어 개인 탭에서만 보임(dm_cursor.c 가 누름 처리)
def pgbuttons(text):
    i = text.find('"TouchPgPage_Text"');
    if i < 0: return text
    j = text.find('}}]', i); assert j > 0
    def arrow(nm, side, bx, ix):
        f = 'PANEL\\\\Stash\\\\Stash_%sArrow' % side
        return (', {"type": "ImageWidget", "name": "%s_Img", "fields": {"rect": {"x": %d, "y": 1159}, "filename": "%s"}}'
                ', {"type": "ButtonWidget", "name": "%s", "fields": {"rect": {"x": %d, "y": 1159, "width": 64, "height": 64}, "filename": "%s", "normalFrame": 0, "pressedFrame": 2, "hoveredFrame": 1, "disabledFrame": 3}}') % (nm, ix, f, nm, bx, f)
    add = arrow('TouchPgFirst', 'Left', 523, 543) + arrow('TouchPgLast', 'Right', 1085, 1065)
    return text[:j + 2] + add + text[j + 2:]
# 패드판(controller) 개인 창고 페이지 번호 양옆에 L / R 버튼 그림(공유 탭 StashNavigation 과 같은 ButtonLegendWidget). 터치판은 화살표 버튼이 따로 있음
def pgarrows(text, rel):   # 터치판: 개인 탭 전용 화살표(누르는 소리는 게임 버튼 기본 소리, 메시지는 빈 동작 — 넘김은 dm_cursor.c 가 함)
    if '/xtouch_lay/' not in rel or '"TouchPgL"' in text: return text
    i = text.index('"name": "TouchPgPage"'); k = text.index('"truncateWithEllipsis": true}}', i) + len('"truncateWithEllipsis": true}}')
    add = ''.join(', {"type": "ButtonWidget", "name": "TouchPg%s", "fields": {"rect": {"x": %d, "y": 1159, "width": 64, "height": 64}, "filename": "PANEL\\\\Stash\\\\Stash_%sArrow", "normalFrame": 0, "pressedFrame": 2, "hoveredFrame": 1, "disabledFrame": 3, "onClickMessage": "PanelManager:ClosePanel:TouchPgNoop"}}' % a for a in (('L', 611, 'Left'), ('R', 997, 'Right')))
    return text[:k] + add + text[k:]
# 개인 창고 페이지 글자: 공유 탭 CurrentSharedStashText 와 같은 자리(586+91, 1146+13, 326×64)·색·그림자
PGTXT_OLD = '"name": "TouchPgPage_Text", "fields": {"rect": {"x": 675, "y": 1159, "width": 322, "height": 64}, "text": "", "style": {"fontColor": "$FontColorGoldYellow", "pointSize": "$MediumFontSize", "alignment": {"h": "center", "v": "center"}}, "truncateWithEllipsis": true}}'
PGTXT_NEW = '"name": "TouchPgPage_Text", "fields": {"rect": {"x": 677, "y": 1159, "width": 326, "height": 64}, "text": "", "style": {"fontColor": "$PanelTitleColor", "pointSize": "$MediumFontSize", "alignment": {"h": "center", "v": "center"}, "spacing": "$MinimumSpacing", "dropShadow": "$DefaultDropShadow"}, "truncateWithEllipsis": true}}'
def pgtext(text): return text.replace(PGTXT_OLD, PGTXT_NEW)
def padlr(text, rel):
    if '/controller/' not in rel or 'TouchPgPadL' in text: return text
    i = text.index('"name": "TouchPgPage"'); k = text.index('"truncateWithEllipsis": true}}', i) + len('"truncateWithEllipsis": true}}')
    add = ''.join(', {"type": "ButtonLegendWidget", "name": "TouchPgPad%s", "fields": {"rect": {"x": %d, "y": 1159, "width": 64, "height": 64}, "presets": [{"action": "%s"}]}}' % a for a in (('L', 611, 'cycleLeft'), ('R', 997, 'cycleRight')))
    return text[:k] + add + text[k:]
os.makedirs(OUT, exist_ok=True); art()
for rel in ('data/global/ui/layouts/xtouch_lay/bankexpansionlayouthd.json', 'data/global/ui/layouts/controller/bankexpansionlayouthd.json'):
    t = casc_path.read(ROMFS2, rel).decode('utf-8-sig'); nt = pgtext(pgarrows(padlr(layout(t), rel), rel))   # 「<<」「>>」 버튼은 뺌(불편); 패드판엔 개인 페이지 번호 양옆 L/R 표시
    open(os.path.join(OUT, rel.replace('/', '__')), 'w', encoding='utf-8').write(nt)
print('칸', len(slots()), '그림·배치 완료')

# 엽굵 모드판: 게임 설정 「사용자 지정」 페이지 맨 아래에 「몬스터 저항 감소」 네 항목 단일 선택 줄을 붙인다.
# 키트가 만든 페이지(touch_layout.py _custom_page)를 그대로 두고, 행 묶음(TouchCustomRows) 끝에 위젯만 덧붙이고 높이를 늘림.
# 호스트 dm_custom.c 의 yg_resist 키(0 원본 / 1 엽굵 / 2 쉽게 / 3 어렵게)와 칸 이름을 맞춘다. 실제 적용은 dm_rift.c resist_apply.
# 사용: yg_options.py <기본 오버레이까지 있는 RomFS> <출력 json>
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casc_path as P
ROM, OUT = sys.argv[1:3]
REL = 'data/global/ui/layouts/controller/console/videooptionspanelhd.json'
t = P.read(ROM, REL).decode('utf-8-sig')
m = re.search(r'("name": "TouchCustomRows", "fields": \{ "rect": \{ "x": 0, "y": 0, "width": 1500, "height": )(\d+)', t); assert m
y0 = int(m.group(2)); H = 180
OPTS = (('TouchCustom_yg_resist', '몬스터 저항 감소: 원본', '보통 0 / 악몽 -40 / 지옥 -100'),
        ('TouchCustom_yg_resist_yg', '몬스터 저항 감소: 엽굵', '보통 -30 / 악몽 -200 / 지옥 -400'),
        ('TouchCustom_yg_resist_easy', '몬스터 저항 감소: 쉽게', '보통 0 / 악몽 0 / 지옥 0'),
        ('TouchCustom_yg_resist_hard', '몬스터 저항 감소: 어렵게', '보통 -50 / 악몽 -300 / 지옥 -600'))
def text(name, yy, hh, s, small):
    st = '{ "fontColor": "$FontColorGray", "pointSize": 30, "alignment": { "h": "left", "v": "center" } }' if small else '"$StyleSettingsText"'
    return '        { "type": "TextBoxWidget", "name": "%s", "fields": { "rect": { "x": 0, "y": %d, "width": 1200, "height": %d }, "text": "%s", "style": %s, "style/fontFace": "BlizzardGlobal" } },\n' % (name, yy, hh, s, st)
def box(name, yy):
    return ('        { "type": "ToggleButtonWidget", "name": "%s", "fields": {\n'
            '            "rect": { "x": 1315, "y": %d, "width": 70, "height": 70 }, "sound": "cursor_menu_select_hd",\n'
            '            "focusIndicatorPadding": "$OptionsToggleFocusIndicatorPadding", "focusIndicatorFilename": "$OptionsToggleFocusIndicatorFilename", "focusIndicatorOffset": { "x": 0, "y": -4 },\n'
            '            "filename": "Lobby\\\\CreateGame\\\\CreateGame_AdvancedCheckbox",\n'
            '            "untoggledFrame": 0, "untoggledPressedFrame": 1, "untoggledHoveredFrame": 3, "untoggledDisabledFrame": 2,\n'
            '            "toggledFrame": 4, "toggledPressedFrame": 5, "toggledHoveredFrame": 6,\n'
            '            "onClickMessage": "PanelManager:ClosePanel:%s" } },\n') % (name, yy, name)
add = '        { "type": "TextBoxWidget", "name": "TouchCustom_yg_resist_Text", "fields": { "rect": { "x": 0, "y": %d, "width": 1000, "height": %d }, "text": "" } },\n' % (y0, len(OPTS) * H)
for k, (nm, lab, hint) in enumerate(OPTS):
    yy = y0 + k * H
    add += text(nm + '_Label', yy + 10, 100, lab, False) + text(nm + '_Hint', yy + 100, 70, hint, True) + box(nm, yy + 15)
t = t[:m.start(2)] + str(y0 + len(OPTS) * H) + t[m.end(2):]
i = t.index('        { "type": "NineTileImageWidget", "name": "TouchCustomSel"')
t = t[:i] + add + t[i:]
open(OUT, 'w', encoding='utf-8').write(t)
print('사용자 지정 페이지: 몬스터 저항 감소 4줄 추가 (y %d → %d)' % (y0, y0 + len(OPTS) * H))

# 엽굵 인벤토리 배경(저사양 v31 600×790, 2배로 그려짐)을 10×16 격자(가방 위 8줄 + 부적 아래 8줄)용으로 다시 그린다.
# 원래 9줄 격자 자리를 지우고, 원래 칸 한 개를 27px 로 줄여 10×16 으로 깔고, 부적 칸은 보랏빛, 경계는 금색 띠, 왼쪽에 「가방」「부적」 글씨.
# 격자 위치·크기는 inv_build.py 의 GRID_X/GRID_Y/CELL(레이아웃 단위, 배경 원점 174,38 · 2배)과 맞춘다.
# 사용: invbg_charm.py <원본 sprite> <출력 sprite>
import struct, sys
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1:3]
GRID_X, GRID_Y, CELL = 414, 586, 54   # 레이아웃 단위(inv_build.py 와 같게)
BX, BY = 174, 38                      # 배경 그림 원점(레이아웃 단위)
b = bytearray(open(SRC, 'rb').read()); assert b[:4] == b'SPa1'
ver, fw, w, h = struct.unpack_from('<HHII', b, 4); assert (ver, w, h) == (31, 600, 790), (ver, w, h)
im = Image.frombytes('RGBA', (w, h), bytes(b[40:40 + w * h * 4]))
cell = im.crop((10, 274, 59, 323)).resize((CELL // 2 + 1, CELL // 2 + 1), Image.LANCZOS)   # 원래 칸(테두리 포함 49px) → 28px(이웃과 1px 겹침)
d = ImageDraw.Draw(im)
d.rectangle((0, 274, 510, 721), fill=(0, 0, 0, 0))
c = CELL // 2; x0, y0 = (GRID_X - BX) // 2, (GRID_Y - BY) // 2
for r in range(16):
    for k in range(10): im.alpha_composite(cell, (x0 + k * c, y0 + r * c))
tint = Image.new('RGBA', (10 * c, 8 * c), (90, 40, 140, 70)); im.alpha_composite(tint, (x0, y0 + 8 * c))
gold = (196, 160, 92, 255)
d = ImageDraw.Draw(im)
d.rectangle((x0 - 2, y0, x0 + 10 * c + 1, y0 + 8 * c - 1), outline=gold, width=2)
d.rectangle((x0 - 2, y0 + 8 * c - 1, x0 + 10 * c + 1, y0 + 16 * c + 1), outline=(170, 120, 220, 255), width=2)
d.rectangle((x0 - 3, y0 + 8 * c - 2, x0 + 10 * c + 2, y0 + 8 * c + 1), fill=gold)
f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 22, index=1)   # 한글 글리프 있는 묶음
for txt, yy, col in (('가방', y0 + 4 * c, gold), ('부적', y0 + 12 * c, (200, 160, 240, 255))):
    for i, ch in enumerate(txt):
        tw = d.textlength(ch, font=f); d.text((x0 - 16 - tw / 2, yy - 26 + i * 28), ch, font=f, fill=col, anchor='mt')
b[40:40 + w * h * 4] = im.tobytes()
open(OUT, 'wb').write(b)
im.save(OUT + '.png')

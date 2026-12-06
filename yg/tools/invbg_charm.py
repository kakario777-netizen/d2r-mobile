# 엽굵 인벤토리 배경(저사양 v31 600×790, 2배로 그려짐)의 9줄 격자를 화면 격자(10×8)에 맞게 8줄로 다시 그린다(빈 9번째 줄 없앰).
# 격자 위치는 inv_build.py GRIDF(레이아웃 단위, 배경 원점 174,38 · 2배)와 맞춘다.
# 사용: invbg_charm.py <원본 sprite> <출력 sprite>
import struct, sys
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1:3]
GRID_X, GRID_Y = 194, 586   # 레이아웃 단위(inv_build.py 와 같게)
BX, BY = 174, 38                      # 배경 그림 원점(레이아웃 단위)
b = bytearray(open(SRC, 'rb').read()); assert b[:4] == b'SPa1'
ver, fw, w, h = struct.unpack_from('<HHII', b, 4); assert (ver, w, h) == (31, 600, 790), (ver, w, h)
im = Image.frombytes('RGBA', (w, h), bytes(b[40:40 + w * h * 4]))
cell = im.crop((10, 274, 59, 323))   # 원래 칸 한 개(49px, 저사양)
d = ImageDraw.Draw(im); d.rectangle((0, 274, 510, 721), fill=(0, 0, 0, 0))   # 원래 9줄 격자 지움
c = 49; x0, y0 = (GRID_X - BX) // 2, (GRID_Y - BY) // 2
for r in range(8):
    for k in range(10): im.alpha_composite(cell, (x0 + k * c, y0 + r * c))
# 아래쪽 금화 칸·허리띠 칸 그림을 54픽셀(레이아웃 108) 위로: 패드 모드 하단 버튼 설명 줄에 가려서. 격자 맨 아래(666)와 안 겹침. inv_build.py MOVE_DY 와 같게
_row = im.crop((60, 716, 520, 790)); ImageDraw.Draw(im).rectangle((60, 716, 520, 789), fill=(0, 0, 0, 0)); im.alpha_composite(_row, (60, 716 - 54))
b[40:40 + w * h * 4] = im.tobytes()
open(OUT, 'wb').write(b)
im.save(OUT + '.png')

#!/bin/sh
# 엽굵 아이템·큐브·유니크·몬스터 묶음 다시 만들기(로컬 작업 폴더 /tmp/tb 원본 txt·bin, /tmp/ymod 모드, /tmp/ygv 결과)
set -e
Y=$(dirname "$0"); M=/tmp/ymod/x/data/global/excel; O=/tmp/ygv/files
rm -rf /tmp/tbx
YG_ITEMS_JSON=/tmp/ygv/items_base.json YG_EXTRA_TYPES=$(cat /tmp/ygv/extratypes.txt) python3 $Y/additems_build.py /tmp/tb $M /tmp/ygv/misc_num.bin /tmp/ygv/newitems.txt $O /tmp/tbx | tail -1 | cut -c1-60
python3 - <<'P'
import struct
a=open('/tmp/ygv/itemtypes_num.bin','rb').read(); b=bytearray(open('/tmp/ygv/files/itemtypes.bin','rb').read())
n=struct.unpack_from('<I',a)[0]; b[4:4+n*232]=a[4:4+n*232]; open('/tmp/ygv/files/itemtypes.bin','wb').write(b)
P
python3 $Y/tc_build.py /tmp/tbx $M/treasureclassex.txt $O/treasureclassex.bin >/dev/null 2>&1
python3 $Y/runes_build.py /tmp/tbx $M/runes.txt /tmp/tb/runes.bin $O/runes.bin | tail -1
rm -f /tmp/tbx/uniqueitems.txt; ln -s /tmp/tb/uniqueitems.txt /tmp/tbx/uniqueitems.txt
YG_UNIQ_TXT=/tmp/ygv/uniq_ext.txt python3 $Y/uniq_build.py /tmp/tbx $M/uniqueitems.txt /tmp/tb/uniqueitems.bin $O/uniqueitems.bin | tail -1
rm /tmp/tbx/uniqueitems.txt; cp /tmp/ygv/uniq_ext.txt /tmp/tbx/uniqueitems.txt
python3 $Y/cube_build.py /tmp/tbx /tmp/ygv/cubemain_plus.txt /tmp/tb/cubemain.bin $O/cubemain.bin 2>&1 | tail -1 | cut -c1-60
python3 $Y/monsters_build.py /tmp/tb $M /tmp/ygv/drop/monstats.bin $O/levels.bin /tmp/ygv/drop/superuniques.bin $O/treasureclassex.bin /tmp/ygv/mon_drop
python3 $Y/monsters_build.py /tmp/tb $M /tmp/ygv/monstats_num.bin $O/levels.bin /tmp/tb/superuniques.bin /tmp/tb/treasureclassex.bin /tmp/ygv/mon_norm
# 엽굵 모드 HD 그림을 새 아이템에 연결 (items.json 수정 + 추가 파일 목록 hdimg.tsv → 교체목록 뒤에 이어 붙임)
python3 -I $Y/hdimg_build.py /tmp/ymod/x /tmp/romfs2 /tmp/ygv/newitems.txt /tmp/ygv/files/items.json /tmp/ygv/hdimg /tmp/ygv/hdimg.tsv
python3 -I $Y/names_fix.py /tmp/ymod/x/data/local/lng/strings /tmp/ygv/files /tmp/romfs2
# 엽굵 모드 아이템 소리 (sounds.bin·소리 파일·misc/unique 소리 번호) → /tmp/ygv/snd.tsv
python3 -I $Y/sound_build.py /tmp/ymod/x /tmp/romfs2 /tmp/ygv/files /tmp/ygv/snd /tmp/ygv/snd.tsv

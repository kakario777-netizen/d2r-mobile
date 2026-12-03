#!/bin/sh
# 엽굵 아이템·큐브·유니크·몬스터 묶음 다시 만들기(로컬 작업 폴더 /tmp/tb 원본 txt·bin, /tmp/ymod 모드, /tmp/ygv 결과)
set -e
Y=$(dirname "$0"); M=/tmp/ymod/x/data/global/excel; O=/tmp/ygv/files
rm -rf /tmp/tbx
# 모드 이름·설명 문자열(빠진 키 추가, id 는 원본과 안 겹치게) — additems 가 이름 id 를 여기서 읽으므로 먼저
python3 -I $Y/names_fix.py /tmp/ymod/x/data/local/lng/strings $O /tmp/romfs2
YG_ITEMS_JSON=/tmp/ygv/items_base.json YG_EXTRA_TYPES=$(cat /tmp/ygv/extratypes.txt) python3 $Y/additems_build.py /tmp/tb $M /tmp/ygv/misc_num.bin /tmp/ygv/newitems.txt $O /tmp/tbx | tail -1 | cut -c1-60
python3 - <<'P'
import struct
a=open('/tmp/ygv/itemtypes_num.bin','rb').read(); b=bytearray(open('/tmp/ygv/files/itemtypes.bin','rb').read())
n=struct.unpack_from('<I',a)[0]; b[4:4+n*232]=a[4:4+n*232]; open('/tmp/ygv/files/itemtypes.bin','wb').write(b)
P
# 엽굵 새 무기·방어구 바탕 + 새 종류 (기타 아이템 번호가 밀리므로 보석 번호 보정, 이후 빌더는 확장 txt 로 번호 계산) → /tmp/ygv/wa.tsv
python3 -I $Y/wa_build.py /tmp/tb $M $O /tmp/tbx /tmp/ymod/x /tmp/romfs2 /tmp/ygv/waimg /tmp/ygv/wa.tsv
# 새 능력치(itemstatcost 368~510)·새 속성(properties 284~423) 덧붙임 → 확장 txt 를 /tmp/tbx 에 둬서 룬워드·유니크·큐브 빌더가 새 속성을 씀
python3 -I $Y/isc_build.py /tmp/tb $M/itemstatcost.txt /tmp/ygv/isc_new.bin $O/itemstatcost.bin $O /tmp/romfs2 /tmp/tbx/itemstatcost.txt | tail -1
python3 -I $Y/prop_build.py /tmp/tb $M/properties.txt /tmp/tbx/itemstatcost.txt /tmp/romfs2 $O/properties.bin /tmp/tbx/properties.txt | tail -1
# 마법 접두/접미사(모드 표 전체)·automagic(원본+모드 새 줄) — 새 종류·새 속성을 쓰므로 확장 txt 다음
python3 -I $Y/automagic_build.py /tmp/tb /tmp/tbx $M /tmp/romfs2 $O | grep -v '^magic.*재현'
# 세트(수치 + 새 속성) → 새 세트 추가
mkdir -p /tmp/ygv/set; python3 $Y/set_build.py /tmp/tbx $M/setitems.txt /tmp/ygv/setitems_num.bin /tmp/ygv/set/si.bin | tail -1
python3 $Y/newset_build.py /tmp/tbx $M /tmp/ygv/set/si.bin $O/item-names.json $O | tail -1
# 상인 매입 한도·수리비
python3 -I $Y/npc_build.py /tmp/romfs2 $M/npc.txt $O/npc.bin
python3 $Y/tc_build.py /tmp/tbx $M/treasureclassex.txt $O/treasureclassex.bin >/dev/null 2>&1
python3 $Y/runes_build.py /tmp/tbx $M/runes.txt /tmp/tb/runes.bin $O/runes.bin | tail -1
rm -f /tmp/tbx/uniqueitems.txt; ln -s /tmp/tb/uniqueitems.txt /tmp/tbx/uniqueitems.txt
YG_UNIQ_TXT=/tmp/ygv/uniq_ext.txt python3 $Y/uniq_build.py /tmp/tbx $M/uniqueitems.txt /tmp/tb/uniqueitems.bin $O/uniqueitems.bin | tail -1
rm /tmp/tbx/uniqueitems.txt; cp /tmp/ygv/uniq_ext.txt /tmp/tbx/uniqueitems.txt
python3 $Y/cube_build.py /tmp/tbx /tmp/ygv/cubemain_plus.txt /tmp/tb/cubemain.bin $O/cubemain.bin 2>&1 | tail -1 | cut -c1-60
python3 $Y/monsters_build.py /tmp/tb $M /tmp/ygv/drop/monstats.bin $O/levels.bin /tmp/ygv/drop/superuniques.bin $O/treasureclassex.bin /tmp/ygv/mon_drop
python3 $Y/monsters_build.py /tmp/tb $M /tmp/ygv/monstats_num.bin $O/levels.bin /tmp/tb/superuniques.bin /tmp/tb/treasureclassex.bin /tmp/ygv/mon_norm
# 엽굵 몬스터 특성(monprop) + 몬스터마다 특성 번호 연결
python3 $Y/monprop_build.py /tmp/tb /tmp/tbx $M /tmp/ygv/mon_drop/monstats.bin /tmp/ygv/mon_norm/monstats.bin -o /tmp/ygv/files | tail -1
# 엽굵 모드 HD 그림을 새 아이템에 연결 (items.json 수정 + 추가 파일 목록 hdimg.tsv → 교체목록 뒤에 이어 붙임)
python3 -I $Y/hdimg_build.py /tmp/ymod/x /tmp/romfs2 /tmp/ygv/newitems.txt /tmp/ygv/files/items.json /tmp/ygv/hdimg /tmp/ygv/hdimg.tsv
# 엽굵 새 유니크 전용 그림(uniques.json) → /tmp/ygv/uimg.tsv
python3 -I $Y/uniqimg_build.py /tmp/ymod/x /tmp/romfs2 $O /tmp/ygv/uniq_ext.txt /tmp/ygv/uimg /tmp/ygv/uimg.tsv
# 엽굵 모드 아이템 소리 (sounds.bin·소리 파일·misc/unique 소리 번호) → /tmp/ygv/snd.tsv
python3 -I $Y/sound_build.py /tmp/ymod/x /tmp/romfs2 /tmp/ygv/files /tmp/ygv/snd /tmp/ygv/snd.tsv
# 일반 엽굵 모드 드랍 표(원본 확률 + 엽굵 새 아이템) — 일반 모드도 몬스터는 mon_drop 을 씀(드랍 표 번호 같음)
mkdir -p /tmp/ygv/extra; python3 $Y/tc_norm_build.py /tmp/tb $O/treasureclassex.bin /tmp/ygv/extra/treasureclassex_norm.bin
# 인벤토리 세로 9칸 + 용병 장비칸 (inventory.bin·터치 인벤토리 화면) → /tmp/ygv/inv.tsv
python3 -I $Y/inv_build.py /tmp/romfs2 /tmp/ymod/x /tmp/ygv/inv /tmp/ygv/inv.tsv

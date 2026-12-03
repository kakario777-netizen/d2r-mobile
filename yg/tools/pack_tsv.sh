#!/bin/sh
# 데이터 묶음용 교체 목록 만들기 (rebuild_items.sh 다음). a = 엽굵 모드(원본 확률 + 새 아이템), b = 드랍율 엽굵 모드
cd /tmp/ygv
printf 'data/global/excel/npc.bin\t/tmp/ygv/files/npc.bin\ndata/global/excel/properties.bin\t/tmp/ygv/files/properties.bin\ndata/global/excel/automagic.bin\t/tmp/ygv/files/automagic.bin\ndata/global/excel/monprop.bin\t/tmp/ygv/files/monprop.bin\n' > extra.tsv
sed 's|/tmp/ygv/mon_norm/|/tmp/ygv/mon_drop/|' r13a.tsv > ra.tsv
printf 'data/global/excel/treasureclassex.bin\t/tmp/ygv/extra/treasureclassex_norm.bin\n' >> ra.tsv
cat hdimg.tsv snd.tsv extra.tsv wa.tsv uimg.tsv inv.tsv >> ra.tsv
cat r13b.tsv hdimg.tsv snd.tsv extra.tsv wa.tsv uimg.tsv inv.tsv > rb.tsv
# 같은 경로가 두 번이면 뒤의 것만(나중 단계가 덮어씀)
for f in ra.tsv rb.tsv; do grep -v '^$' $f | tac | awk -F'\t' '!seen[$1]++' | tac > t && mv t $f; done

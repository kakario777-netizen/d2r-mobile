// 엽굵 모드판: 캐릭터 선택창 레벨 표시(최대 300).
// 선택창은 세이브 머리글의 레벨 1바이트를 보여서 255를 넘으면 넘친 값(300 → 44)이 뜸. 실제 레벨은 세이브의 능력치 부분(gf, 레벨 = 능력치 12, 엽굵 표에서 11비트)에 제대로 있음.
// 선택창 목록의 각 줄(자식 'Name' + 'Level&Class' 글자 칸)에서 이름으로 <세이브>/<이름>/<이름>.d2s 를 읽어 실제 레벨을 얻고,
// 'Level&Class' 글자의 첫 숫자가 다르면 그 숫자만 바꿔 씀(언어별 문구·직업 이름은 그대로). 게임 데이터·세이브는 건드리지 않음(글자만 덮어씀).
// yg build: character-select level display up to 300. The list shows the 1-byte level from the save header, which wraps past 255;
// the real level is in the save's stat section (stat 12, 11 bits in the yg table). We read it per character name and rewrite only the number in 'Level&Class'.
#include "dm.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

const char *dm_save_workdir(void);
static uint64_t yfind(uint64_t w, const char *name, int dep) {   // 이름으로 위젯 찾기: 이름 +8, 자식 배열 +0x58, 개수 +0x60 (dm_update.c find 와 같음)
    if (!w || dep > 8) return 0; const char *nm = *(const char **)(w + 8); if (nm && !strcmp(nm, name)) return w;
    uint64_t ch = *(uint64_t *)(w + 0x58), n = *(uint64_t *)(w + 0x60); if (!ch || n > 512) return 0;
    for (uint64_t i = 0; i < n; i++) { uint64_t r = yfind(*(uint64_t *)(ch + 8 * i), name, dep + 1); if (r) return r; }
    return 0;
}
static uint64_t child(uint64_t w, const char *name) {   // 바로 아래 자식만
    uint64_t ch = *(uint64_t *)(w + 0x58), n = *(uint64_t *)(w + 0x60); if (!ch || n > 512) return 0;
    for (uint64_t i = 0; i < n; i++) { uint64_t c = *(uint64_t *)(ch + 8 * i); const char *nm = c ? *(const char **)(c + 8) : NULL; if (nm && !strcmp(nm, name)) return c; }
    return 0;
}
// 세이브 능력치 부분에서 레벨 읽기: 'gf' 다음부터 9비트 번호 + 번호별 비트 수(엽굵 itemstatcost CSvBits, 0~15번), 0x1ff 로 끝
static const int k_w[16] = { 10, 10, 10, 10, 10, 8, 21, 21, 21, 21, 21, 21, 11, 32, 25, 25 };
static int parse_level(const uint8_t *d, size_t n, size_t at) {
    size_t bit = (at + 2) * 8, end = n * 8; int lvl = -1, last = -1;
    #define RB(k) ({ uint64_t _v = 0; int _ok = bit + (k) <= end; for (int _i = 0; _ok && _i < (k); _i++, bit++) _v |= (uint64_t)((d[bit >> 3] >> (bit & 7)) & 1) << _i; _ok ? (int64_t)_v : -1; })
    for (int g = 0; g < 32; g++) {
        int64_t id = RB(9); if (id < 0) return -1; if (id == 0x1ff) return lvl;
        if (id > 15 || id <= last) return -1;   // 순서가 어긋나면 'gf' 가 아니었음
        int64_t v = RB(k_w[id]); if (v < 0) return -1; if (id == 12) lvl = (int)v; last = (int)id;
    }
    #undef RB
    return -1;
}
static int real_level(const char *name) {
    const char *dirs[2] = { dm_save_workdir(), getenv("DM_SAVE") };
    for (int k = 0; k < 2; k++) { if (!dirs[k]) continue;
        char p[1400]; snprintf(p, sizeof p, "%s/%s/%s.d2s", dirs[k], name, name); FILE *f = fopen(p, "rb"); if (!f) continue;
        uint8_t *d = malloc(1 << 20); size_t n = d ? fread(d, 1, 1 << 20, f) : 0; fclose(f); int lv = -1;
        for (size_t i = 0x2f0; d && i + 2 < n && i < 0x600 && lv < 0; i++) if (d[i] == 'g' && d[i + 1] == 'f') lv = parse_level(d, n, i);
        free(d); if (lv > 0 && lv <= 300) return lv; }
    return -1;
}
static struct { char name[64]; int lv; } g_cache[64]; static int g_nc;
static int cached_level(const char *name) {
    for (int i = 0; i < g_nc; i++) if (!strcmp(g_cache[i].name, name)) return g_cache[i].lv;
    int lv = real_level(name); if (g_nc < 64) { strlcpy(g_cache[g_nc].name, name, sizeof g_cache[0].name); g_cache[g_nc++].lv = lv; }
    if (lv > 0) LOG("선택창 레벨: %s 실제 레벨 %d", name, lv);
    return lv;
}
static void fix_item(uint8_t *b, uint64_t item) {
    uint64_t nw = child(item, "Name"), lw = child(item, "Level&Class"); if (!nw || !lw) return;
    if (*(uint64_t *)lw - (uint64_t)(uintptr_t)b != 0x20ba4c8 || *(uint64_t *)nw - (uint64_t)(uintptr_t)b != 0x20ba4c8) return;   // 글자 칸(TextBoxWidget)만
    const char *ns = *(const char **)(nw + 0x88); uint64_t nn = *(uint64_t *)(nw + 0x90); const char *ls = *(const char **)(lw + 0x88); uint64_t ln = *(uint64_t *)(lw + 0x90);
    if (!ns || !nn || nn >= 64 || !ls || !ln || ln >= 200) return;
    char name[64]; memcpy(name, ns, nn); name[nn] = 0;
    int lv = cached_level(name); if (lv <= 0) return;
    char cur[200]; memcpy(cur, ls, ln); cur[ln] = 0;
    char *p = cur; while (*p && !isdigit((unsigned char)*p)) p++; if (!*p) return;
    char *q = p; int shown = 0; while (isdigit((unsigned char)*q)) shown = shown * 10 + (*q++ - '0');
    if (shown == lv) return;
    char out[220]; snprintf(out, sizeof out, "%.*s%d%s", (int)(p - cur), cur, lv, q);
    ((void *(*)(uint64_t, const char *, uint64_t))(b + 0x136e5c))(lw + 0x88, out, strlen(out)); ((void (*)(uint64_t))(b + 0xadc434))(lw);
}
static void walk(uint8_t *b, uint64_t w, int dep) {
    if (!w || dep > 8) return;
    if (child(w, "Name") && child(w, "Level&Class")) { fix_item(b, w); return; }
    uint64_t ch = *(uint64_t *)(w + 0x58), n = *(uint64_t *)(w + 0x60); if (!ch || n > 512) return;
    for (uint64_t i = 0; i < n; i++) walk(b, *(uint64_t *)(ch + 8 * i), dep + 1);
}
void dm_yglevel_pump(uint8_t *b, uint64_t root) {   // 게임 주 스레드, 매 프레임(dm_cursor.c UI 펌프 끝)
    static int yg = -1; if (yg < 0) yg = getenv("DM_YG") != NULL && getenv("DM_YG_CSLEVEL") != NULL; if (!yg || !b || !root) return;   // 시작 튕김 조사 중: 일단 꺼 둠(DM_YG_CSLEVEL 로만 켬)
    uint64_t cs = yfind(root, "CharacterSelectPanel", 0);
    static int was; int vis = cs && *(uint8_t *)(cs + 0x50);
    if (vis && !was) g_nc = 0;   // 선택창을 새로 열 때마다 다시 읽음(레벨업 반영)
    was = vis; if (!vis) return;
    uint64_t list = yfind(cs, "CharacterList", 0); if (list) walk(b, list, 0);
}

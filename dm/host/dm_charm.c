// 엽굵 모드판「부적 소지품」(엽굵 PC판 D2RLoader charm-inv 10×8 대신).
// 인벤토리 격자를 10×16 으로 늘리고(inventory.bin, yg/tools/inv_build.py), 화면에는 위 8줄만 보인다(터치 인벤토리 격자 cellCount 10×8).
// 아래 8줄 = 부적 소지품. 두 영역 모두 원래 인벤토리라서 부적 효과는 어느 쪽에 있어도 원래 게임 그대로 붙고, 세이브도 원래 세이브에 그대로 들어간다(옆 파일 없음).
// 「부적함」버튼(터치 레이아웃 TouchCharm, ClosePanel:TouchCharm 신호) → 서버 틱에서 위 8줄 ↔ 아래 8줄을 통째로 맞바꿔 보여 준다.
//   옮기기 = 개인 창고 페이지 넘기기와 같은 원래 함수들(dm_pages.c): 비트스트림 쓰기 → 빼기 0x55e430 → 알림 0x642f70(…0x20…) → 해제 0x658be0,
//            비트스트림으로 다시 만들기(dm_item_make) → 줄만 ±8 해서 원래 배치 0x6f1940 → 알림 0x642f70(…1, 2, 0, 0, 0, x | y << 16).
//   8·9번째 줄 경계에 걸친 물건은 안내 없이 반대쪽 반의 빈 자리로 옮긴다. 새 자리에 못 놓으면 빈 자리를 찾는다.
// yupgoolg build "charm inventory" (instead of the PC D2RLoader charm-inv 10×8 panel): the inventory grid is 10×16, the touch grid shows the top 8 rows;
// the bottom 8 rows are the charm bag. Both are the real inventory, so charms work anywhere and the save is the original save. The TouchCharm button swaps the two halves.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include "dm.h"

#define HALF 8
#define VBYTES 1024
int dm_item_write(uint8_t *b, uint64_t it, uint8_t *buf);   // dm_pages.c
uint64_t dm_item_make(uint8_t *b, uint64_t G, uint64_t room, const uint8_t *buf, int len, int *socks_out);
void dm_game_notice(uint8_t *main_base, const char *text);   // dm_pouch.c
int dm_request_save(void);   // diag.c
static atomic_int g_req, g_sw, g_auto;   // 요청 / 지금 부적 소지품이 보이는 중 / 닫힐 때 자동으로 되돌리기 요청 | request / bag view shown / auto swap-back on close
// 평소엔 소지품 화면: 부적 소지품을 연 채 인벤토리를 닫으면 자동으로 되돌린다(dm_pouch.c ui_pump 가 닫힘을 알려 줌).
//   앱이 강제 종료되면 바뀐 채 저장될 수 있다 → 그땐 부적함을 한 번 더 누르면 된다. | normally the inventory view; closing the panel swaps back.
void dm_charm_inv_closed(void) { if (atomic_load(&g_sw)) { atomic_store(&g_auto, 1); atomic_store(&g_req, 1); } }

void dm_charm_on_uimsg(const char *cat, const char *act, const char *arg) {   // diag.c 화면 메시지 콜백 | UI message callback
    if (cat && act && arg && !strcmp(cat, "PanelManager") && !strcmp(act, "ClosePanel") && !strcmp(arg, "TouchCharm")) atomic_store(&g_req, 1);
}
typedef struct { uint64_t it; int x, y, w, h, len; uint8_t *bits; } citem;
static int place_at(uint8_t *b, uint64_t G, uint64_t player, const citem *c, int x, int y) {
    uint64_t nu = dm_item_make(b, G, 0, c->bits, c->len, NULL), nd = nu ? *(uint64_t *)(nu + 0x10) : 0, ip = nu ? *(uint64_t *)(nu + 0x38) : 0;
    if (nd && ip) { *(uint8_t *)(nd + 0x55) = 0; *(int32_t *)(ip + 0x10) = x; *(int32_t *)(ip + 0x14) = y; uint64_t one = nu, ox = 0; ((int (*)(uint64_t, uint64_t, uint64_t *, uint64_t *))(b + 0x6f1940))(G, player, &one, &ox); }
    if (nd && *(uint64_t *)(nd + 0xa0)) { ((void (*)(uint64_t, uint64_t, uint64_t, int, int, int, int, int, uint64_t))(b + 0x642f70))(G, player, nu, 1, 2, 0, 0, 0, (uint64_t)x | (uint64_t)y << 16); return 1; }
    if (nu) ((void (*)(uint64_t, uint64_t))(b + 0x658be0))(G, nu);
    return 0;
}
static int fits(uint8_t occ[][10], int x, int y, int w, int h) {
    if (x < 0 || y < 0 || x + w > 10 || y + h > 2 * HALF) return 0;
    for (int yy = y; yy < y + h; yy++) for (int xx = x; xx < x + w; xx++) if (occ[yy][xx]) return 0;
    return 1;
}
static void rescue(const citem *c) {   // 어디에도 못 놓은 물건(있으면 안 됨): 비트스트림을 파일에 남겨 둔다 | should never happen: keep the bitstream
    const char *wd = getenv("DM_SAVE"); char p[1200]; snprintf(p, sizeof p, "%s/yg_charm_rescue.bin", wd && *wd ? wd : ".");
    FILE *f = fopen(p, "ab"); if (f) { uint16_t n = (uint16_t)c->len; fwrite(&n, 2, 1, f); fwrite(c->bits, 1, (size_t)c->len, f); fclose(f); }
    LOG("【红】부적 소지품：(%d,%d) 물건을 어디에도 못 놓음 → %s 에 비트스트림 보관", c->x, c->y, p);
}
void dm_charm_srv_tick(uint8_t *b, uint64_t G, uint64_t player) {   // 서버 틱(diag.c hud_tick) | server tick
    static int yg = -1; if (yg < 0) yg = getenv("DM_YG") != NULL;
    if (!atomic_exchange(&g_req, 0) || !yg || !player || !b) return;
    uint64_t inv = *(uint64_t *)(player + 0x90), it = inv && *(uint32_t *)inv == 0x01020304 ? *(uint64_t *)(inv + 0x10) : 0;
    static citem L[256]; int n = 0, odd = 0;
    for (int k = 0; it && k < 2048 && n < 256; k++) { uint64_t d = *(uint64_t *)(it + 0x10), pp = *(uint64_t *)(it + 0x38); if (!d) break;
        if (*(uint32_t *)(it + 0xc) == 0 && *(uint8_t *)(d + 0x55) == 0 && pp) {
            uint8_t ver = *(uint8_t *)(it + 0x1bd); uint64_t t = ver >= 1 && ver <= 3 ? *(uint64_t *)(b + 0x2d64a18 + ver * 16) : 0;
            uint64_t ir = t ? *(uint64_t *)(t + 0x15c0) : 0; uint32_t in = t ? *(uint32_t *)(t + 0x15c8) : 0, ix = *(uint32_t *)(it + 4);
            int w = ir && ix < in ? *(uint8_t *)(ir + (uint64_t)ix * 0x1c0 + 0x11e) : 1, h = ir && ix < in ? *(uint8_t *)(ir + (uint64_t)ix * 0x1c0 + 0x11f) : 1;
            citem c = { it, *(int32_t *)(pp + 0x10), *(int32_t *)(pp + 0x14), w, h, 0, NULL };
            if (c.x < 0 || c.y < 0 || c.x + w > 10 || c.y + h > 2 * HALF) odd++;
            else L[n++] = c; }
        it = *(uint64_t *)(d + 0xb0); }
    if (odd) { LOG("【红】부적 소지품：격자 밖 좌표 물건 %d개 → 안 바꿈(격자가 10×16 이 아님?)", odd); dm_game_notice(b, "부적 소지품을 열 수 없어요 (인벤토리 크기가 맞지 않음)"); return; }
    // 8·9번째 줄 경계에 걸친 물건(세로 2칸 이상)도 안내 없이 그대로 바꾼다: 맨 나중에 반대쪽 칸의 빈 자리로 | items across the boundary go last, into a free spot of the other half
    // 먼저 자리를 전부 계산해 본다: 하나라도 못 들어가면 아무것도 안 건드림(꽉 찼을 때 밀리거나 사라지지 않게) | plan every spot first; touch nothing unless all fit
    static uint8_t occ[2 * HALF][10]; static int PX[256], PY[256]; memset(occ, 0, sizeof occ); int i, nofit = 0;
    for (int pass = 0; pass < 2; pass++) for (i = 0; i < n; i++) { citem *c = &L[i]; int cr = c->y < HALF && c->y + c->h > HALF; if (cr != pass) continue;
        int ny = c->y < HALF ? c->y + HALF : c->y - HALF, put = 0, px = c->x, py = ny;
        if (!cr && fits(occ, c->x, ny, c->w, c->h)) put = 1;
        int lo = c->y < HALF ? HALF : 0, hi = lo + HALF;   // 경계에 걸친 물건: 원래 가야 할 쪽 반의 빈 자리 → 아무 데나 | boundary items: the half they belong to, then anywhere
        for (int t = 0; t < 2 && !put; t++, lo = 0, hi = 2 * HALF)
            for (int y = lo; y + c->h <= hi && !put; y++) for (int x = 0; x + c->w <= 10 && !put; x++) if (fits(occ, x, y, c->w, c->h)) { put = 1; px = x; py = y; }
        if (!put) { nofit++; continue; }
        PX[i] = px; PY[i] = py; for (int y = py; y < py + c->h; y++) for (int x = px; x < px + c->w; x++) occ[y][x] = 1; }
    if (nofit) { atomic_store(&g_auto, 0); LOG("부적 소지품：자리 계산에서 %d개가 안 들어감 → 안 바꿈", nofit); dm_game_notice(b, "인벤토리가 꽉 차서 바꿀 수 없어요"); return; }
    static uint8_t buf[VBYTES];
    for (i = 0; i < n; i++) { int len = dm_item_write(b, L[i].it, buf); if (!len || !(L[i].bits = malloc((size_t)len))) break; memcpy(L[i].bits, buf, (size_t)len); L[i].len = len; }
    if (i < n) { for (int j = 0; j < i; j++) free(L[j].bits); LOG("【红】부적 소지품：%d번째 비트스트림 못 씀 → 안 바꿈", i + 1); return; }
    for (i = 0; i < n; i++) { uint64_t x = L[i].it;
        ((void (*)(uint64_t))(b + 0x55e430))(x); ((void (*)(uint64_t, uint64_t, uint64_t, int, int, int, int, int, int))(b + 0x642f70))(G, player, x, 0x20, 4, 0, 0, L[i].y, L[i].x); ((void (*)(uint64_t, uint64_t))(b + 0x658be0))(G, x); }
    int ok = 0, back = 0, lost = 0;
    for (i = 0; i < n; i++) { citem *c = &L[i];
        if (place_at(b, G, player, c, PX[i], PY[i])) ok++;
        else { int put = 0; for (int y = 0; y + c->h <= 2 * HALF && !put; y++) for (int x = 0; x + c->w <= 10 && !put; x++) put = place_at(b, G, player, c, x, y);
            if (put) back++; else { rescue(c); lost++; } }
        free(c->bits); c->bits = NULL; }
    ((void (*)(uint64_t, int))(b + 0x5cadb0))(player, 1);
    int now = !atomic_load(&g_sw), sv = now ? 0 : dm_request_save(), au = atomic_exchange(&g_auto, 0);   // 소지품 화면으로 돌아왔을 때만 저장 | save only in the normal view
    atomic_store(&g_sw, now);
    LOG("부적 소지품：%d개 맞바꿈, 원래/빈 자리 %d개, 못 놓음 %d개, 지금 %s%s, 저장 요청 → %d", ok, back, lost, now ? "부적 소지품" : "소지품", au ? "(닫혀서 자동)" : "", sv);
    if (lost) dm_game_notice(b, "부적 소지품 전환 중 문제가 있었어요 (로그 확인)");
    else if (now) dm_game_notice(b, "부적 소지품을 열었어요 (인벤토리를 닫으면 소지품으로 돌아와요)");
    else if (!au) dm_game_notice(b, "소지품으로 돌아왔어요");
}

// 부적 칸(아래 8줄)에 놓아도 되는 물건: 종류 사슬에 char(부적·궁참·도감·피규어상자) / dola(인형) / odol / pokm / card 가 있는 것 | charm-area items by type chain
static int charm_like(uint8_t *B, uint64_t it) {
    static const char *K[] = {"char", "dola", "odol", "pokm", "card"}; static int row[4][5], have[4];
    uint8_t ver = it ? *(uint8_t *)(it + 0x1bd) : 0; if (ver < 1 || ver > 3) return 0;
    if (!have[ver]) { uint64_t t = *(uint64_t *)(B + 0x2d64a18 + (uint64_t)ver * 16), ty = t ? *(uint64_t *)(t + 0x1368) : 0, n = t ? *(uint64_t *)(t + 0x1370) : 0;
        for (int k = 0; k < 5; k++) { row[ver][k] = -1; for (uint64_t r = 0; ty && r < n && r < 4096; r++) if (!memcmp((void *)(uintptr_t)(ty + r * 0xe8), K[k], 4)) { row[ver][k] = (int)r; break; } }
        have[ver] = 1; LOG("부적 칸 종류 줄 번호 char %d dola %d odol %d pokm %d card %d", row[ver][0], row[ver][1], row[ver][2], row[ver][3], row[ver][4]); }
    int (*is_type)(uint64_t, int) = (void *)(B + 0x574bc0);
    for (int k = 0; k < 5; k++) if (row[ver][k] >= 0 && is_type(it, row[ver][k])) return 1;
    return 0;
}
static uint8_t *main_base(void) { static uint8_t *B; if (!B) for (int i = 0; i < g_nmod; i++) if (!strcmp(g_mod[i].name, "main")) B = (uint8_t *)g_mod[i].base; return B; }
static int yg_on(void) { static int yg = -1; if (yg < 0) yg = getenv("DM_YG") != NULL; return yg; }
static int yg_grid(uint64_t g) { return g && yg_on() && *(uint8_t *)(g + 0x10) == 10 && *(uint8_t *)(g + 0x11) == 2 * HALF; }

// 놓기 판정 두 곳(0x5602a0 겹침 수 / 0x560470 범위·바꿔 들기)의 격자 얻기 bl 0x55ff70 을 대신 부른다(svc #0x91/#0x92, loader.c 실행 중 剪口).
// 엽굵 10×16 캐릭터 격자: 평소 위 8줄 = 가방(화면), 아래 8줄 = 부적 칸(「부적함」으로 맞바꿔 봄). 손에 든 물건(서버·클라이언트 커서 = 인벤토리 +0x40)을 놓을 때만:
//   ① 8·9번째 줄 경계에 걸치는 자리 → 못 놓음  ② 부적 칸에 부적류가 아닌 물건 → 못 놓음.
// 세이브 불러오기·내부 배치(손에 든 물건이 아님)는 건드리지 않는다(예전 물건이 사라지지 않게).
// y = w21, 높이 = w24(0x91, 너비 w23) / w27(0x92, 너비 w25, 물건 x23).
void svc_inv_fit(uint64_t *regs, int hreg) {
    uint8_t *B = main_base(); uint64_t inv = regs[0];
    uint64_t g = ((uint64_t (*)(uint64_t, uint64_t, uint64_t))(B + 0x55ff70))(regs[0], regs[1], regs[2]); regs[0] = g;
    if (!yg_grid(g) || !inv || *(uint32_t *)inv != 0x01020304) return;
    uint64_t hand = *(uint64_t *)(inv + 0x40); if (!hand) return;
    int y = (int)(int32_t)regs[21], h = (int)(int32_t)regs[hreg];
    if (hreg == 27) { if (regs[23] != hand) return; }
    else { uint8_t ver = *(uint8_t *)(hand + 0x1bd); uint64_t t = ver >= 1 && ver <= 3 ? *(uint64_t *)(B + 0x2d64a18 + ver * 16) : 0, ir = t ? *(uint64_t *)(t + 0x15c0) : 0; uint32_t ix = *(uint32_t *)(hand + 4);
        if (!ir || ix >= *(uint32_t *)(t + 0x15c8) || *(uint8_t *)(ir + (uint64_t)ix * 0x1c0 + 0x11e) != (uint8_t)regs[23] || *(uint8_t *)(ir + (uint64_t)ix * 0x1c0 + 0x11f) != (uint8_t)regs[24]) return; }
    if (y < HALF && y + h > HALF) { regs[0] = 0; return; }
    int in_charm = atomic_load(&g_sw) ? y + h <= HALF : y >= HALF;   // 부적함을 보는 중이면 위 8줄이 부적 칸(맞바꿔 올라와 있음)
    if (in_charm && !charm_like(B, hand)) regs[0] = 0;
}
// 빈 자리 찾기(0x55f620: 줍기·사기·큐브 결과·창고에서 옮기기)의 격자 얻기 bl 0x55ff70 → svc #0x93.
// 엽굵 10×16 격자면 줄 수만 8로 줄인 복사본을 돌려줘 위 8줄(가방)에서만 찾게 한다(가방이 차면 원래처럼 "공간 부족", 부적 칸으로 안 넘어감).
// 찾기 함수는 격자 +0x10 가로, +0x11 세로, +0x18 칸 배열만 읽는다(디스어셈블 확인) → 칸 배열은 원본 그대로 가리킨다.
void svc_inv_find(uint64_t *regs) {
    uint8_t *B = main_base(); static __thread uint8_t sh[0x20];
    uint64_t g = ((uint64_t (*)(uint64_t, uint64_t, uint64_t))(B + 0x55ff70))(regs[0], regs[1], regs[2]); regs[0] = g;
    if (!yg_grid(g)) return;
    memcpy(sh, (void *)(uintptr_t)g, sizeof sh); sh[0x11] = atomic_load(&g_sw) ? 0 : HALF; regs[0] = (uint64_t)(uintptr_t)sh;   // 부적함을 보는 중엔 가방이 아래로 내려가 있으므로 빈 자리 없음(공간 부족)
}

// 엽굵 모드판「부적 소지품」(엽굵 PC판 D2RLoader charm-inv 10×8 대신).
// 인벤토리 격자를 10×16 으로 늘리고(inventory.bin, yg/tools/inv_build.py), 화면에는 위 8줄만 보인다(터치 인벤토리 격자 cellCount 10×8).
// 아래 8줄 = 부적 소지품. 두 영역 모두 원래 인벤토리라서 부적 효과는 어느 쪽에 있어도 원래 게임 그대로 붙고, 세이브도 원래 세이브에 그대로 들어간다(옆 파일 없음).
// 「부적함」버튼(터치 레이아웃 TouchCharm, ClosePanel:TouchCharm 신호) → 서버 틱에서 위 8줄 ↔ 아래 8줄을 통째로 맞바꿔 보여 준다.
//   옮기기 = 개인 창고 페이지 넘기기와 같은 원래 함수들(dm_pages.c): 비트스트림 쓰기 → 빼기 0x55e430 → 알림 0x642f70(…0x20…) → 해제 0x658be0,
//            비트스트림으로 다시 만들기(dm_item_make) → 줄만 ±8 해서 원래 배치 0x6f1940 → 알림 0x642f70(…1, 2, 0, 0, 0, x | y << 16).
//   8번째/9번째 줄 경계에 걸친 물건(세로 2칸 이상)이 있으면 바꾸지 않고 알려 준다. 새 자리에 못 놓으면 원래 자리 → 빈 자리 순으로 되돌린다.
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
static void rescue(const citem *c) {   // 어디에도 못 놓은 물건(있으면 안 됨): 비트스트림을 파일에 남겨 둔다 | should never happen: keep the bitstream
    const char *wd = getenv("DM_SAVE"); char p[1200]; snprintf(p, sizeof p, "%s/yg_charm_rescue.bin", wd && *wd ? wd : ".");
    FILE *f = fopen(p, "ab"); if (f) { uint16_t n = (uint16_t)c->len; fwrite(&n, 2, 1, f); fwrite(c->bits, 1, (size_t)c->len, f); fclose(f); }
    LOG("【红】부적 소지품：(%d,%d) 물건을 어디에도 못 놓음 → %s 에 비트스트림 보관", c->x, c->y, p);
}
void dm_charm_srv_tick(uint8_t *b, uint64_t G, uint64_t player) {   // 서버 틱(diag.c hud_tick) | server tick
    static int yg = -1; if (yg < 0) yg = getenv("DM_YG") != NULL;
    if (!atomic_exchange(&g_req, 0) || !yg || !player || !b) return;
    uint64_t inv = *(uint64_t *)(player + 0x90), it = inv && *(uint32_t *)inv == 0x01020304 ? *(uint64_t *)(inv + 0x10) : 0;
    static citem L[256]; int n = 0, cross = 0, odd = 0;
    for (int k = 0; it && k < 2048 && n < 256; k++) { uint64_t d = *(uint64_t *)(it + 0x10), pp = *(uint64_t *)(it + 0x38); if (!d) break;
        if (*(uint32_t *)(it + 0xc) == 0 && *(uint8_t *)(d + 0x55) == 0 && pp) {
            uint8_t ver = *(uint8_t *)(it + 0x1bd); uint64_t t = ver >= 1 && ver <= 3 ? *(uint64_t *)(b + 0x2d64a18 + ver * 16) : 0;
            uint64_t ir = t ? *(uint64_t *)(t + 0x15c0) : 0; uint32_t in = t ? *(uint32_t *)(t + 0x15c8) : 0, ix = *(uint32_t *)(it + 4);
            int w = ir && ix < in ? *(uint8_t *)(ir + (uint64_t)ix * 0x1c0 + 0x11e) : 1, h = ir && ix < in ? *(uint8_t *)(ir + (uint64_t)ix * 0x1c0 + 0x11f) : 1;
            citem c = { it, *(int32_t *)(pp + 0x10), *(int32_t *)(pp + 0x14), w, h, 0, NULL };
            if (c.x < 0 || c.y < 0 || c.x + w > 10 || c.y + h > 2 * HALF) odd++;
            else { if (c.y < HALF && c.y + h > HALF) cross++; L[n++] = c; } }
        it = *(uint64_t *)(d + 0xb0); }
    if (odd) { LOG("【红】부적 소지품：격자 밖 좌표 물건 %d개 → 안 바꿈(격자가 10×16 이 아님?)", odd); dm_game_notice(b, "부적 소지품을 열 수 없어요 (인벤토리 크기가 맞지 않음)"); return; }
    if (cross) { atomic_store(&g_auto, 0); dm_game_notice(b, "8번째 줄 아래로 걸친 물건을 위로 옮긴 뒤 다시 눌러 주세요"); LOG("부적 소지품：경계에 걸친 물건 %d개 → 안 바꿈", cross); return; }
    static uint8_t buf[VBYTES]; int i;
    for (i = 0; i < n; i++) { int len = dm_item_write(b, L[i].it, buf); if (!len || !(L[i].bits = malloc((size_t)len))) break; memcpy(L[i].bits, buf, (size_t)len); L[i].len = len; }
    if (i < n) { for (int j = 0; j < i; j++) free(L[j].bits); LOG("【红】부적 소지품：%d번째 비트스트림 못 씀 → 안 바꿈", i + 1); return; }
    for (i = 0; i < n; i++) { uint64_t x = L[i].it;
        ((void (*)(uint64_t))(b + 0x55e430))(x); ((void (*)(uint64_t, uint64_t, uint64_t, int, int, int, int, int, int))(b + 0x642f70))(G, player, x, 0x20, 4, 0, 0, L[i].y, L[i].x); ((void (*)(uint64_t, uint64_t))(b + 0x658be0))(G, x); }
    int ok = 0, back = 0, lost = 0;
    for (i = 0; i < n; i++) { citem *c = &L[i]; int ny = c->y < HALF ? c->y + HALF : c->y - HALF;
        if (place_at(b, G, player, c, c->x, ny)) ok++;
        else if (place_at(b, G, player, c, c->x, c->y)) back++;
        else { int put = 0;   // 빈 자리 찾기(드묾) | find any free cell (rare)
            for (int y = 2 * HALF - c->h; y >= 0 && !put; y--) for (int x = 0; x + c->w <= 10 && !put; x++) put = place_at(b, G, player, c, x, y);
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

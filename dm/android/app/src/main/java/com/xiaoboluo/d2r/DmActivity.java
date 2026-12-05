// 安卓外壳：一个全屏横屏的 SurfaceView，原生层（libdm.so，dm/android/jni_android.c）跑宿主与游戏。
// 对应 iOS 的 main.m（启动链）与 front_ios.m（视图、触屏、生命周期）；本类只做系统对接，游戏逻辑与界面都在原生层。
// Android shell: a full-screen landscape SurfaceView; the native layer (libdm.so, dm/android/jni_android.c) runs the host and the game.
// Counterpart of iOS's main.m (startup chain) and front_ios.m (view, touch, lifecycle); this class only does system integration, game logic and UI are all in the native layer.
package com.xiaoboluo.d2r;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.net.Uri;
import android.hardware.display.DisplayManager;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;
import android.system.ErrnoException;
import android.system.Os;
import android.text.Editable;
import android.text.InputType;
import android.text.SpanWatcher;
import android.text.Spannable;
import android.text.Spanned;
import android.text.TextWatcher;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.inputmethod.BaseInputConnection;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.widget.TextView;
import android.widget.Toast;
import android.widget.EditText;
import android.widget.FrameLayout;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.lang.ref.WeakReference;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Date;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

public class DmActivity extends Activity implements SurfaceHolder.Callback, DisplayManager.DisplayListener {
    static native int nativeStart(String filesDir, String extDir, String romfsSrc, String lang);
    static native void nativeSurface(Object surface, int w, int h);
    static native void nativeRefresh(float hz);
    static native void nativeTouch(int n, int[] ids, float[] xs, float[] ys);
    static native void nativeFocus(int ev);
    static native void nativeTextResult(long id, boolean accepted, String text);
    // 越肩镜头的体感转向（CamSensor）：开哪种传感器（0 = 不开），每次转动的弧度
    // Sensor steering of the over-the-shoulder camera (CamSensor): which sensor to listen to (0 = none), each turn in radians
    static native int nativeCamSensor();
    static native void nativeCamTurn(float rad);
    // 镜头档（nativeStart 之后才准）与「此刻在局里、镜头在出图」（CamButtons）
    // The camera mode (valid only after nativeStart) and "in a game right now with the camera drawing" (CamButtons)
    static native int nativeCamMode();
    static native int nativeCamActive();
    // 越肩档的操作风格（1 = 原神式：没有左右转按钮）
    // The over-the-shoulder control style (1 = Genshin style: no turn buttons)
    static native int nativeCamStyle();
    // 拖技能键瞄准时地上那个环（CamThreats）：5 × 5 网格点，返回 25 = 正在瞄
    // The ground ring while a skill button is dragged to aim (CamThreats): a 5 x 5 grid of points, returns 25 = aiming
    static native int nativeCamAim(float[] out);
    // 画面外的怪（CamThreats）：每条 5 个数，返回条数
    // Monsters off the picture (CamThreats): 5 numbers each, returns the count
    static native int nativeCamThreats(float[] out);
    // 小地图上的朝向箭头（CamThreats）：4 个数，返回 1 = 该画
    // Heading arrow on the minimap (CamThreats): 4 numbers, returns 1 = draw it
    static native int nativeCamHeading(float[] out);
    static native void nativePad(long buttons, int lx, int ly, int rx, int ry);
    static native void nativePadMode(int pad);
    static native void nativePadGlyph(int glyph);
    static native int nativeInGame();

    private static WeakReference<DmActivity> current = new WeakReference<>(null);
    private static volatile int bootFailure;
    private AlertDialog inputDialog;

    private SurfaceView view;
    private FrameLayout gameFrame;
    private YgUpdateButton ygUpdate;
    private TouchOverlay touchOverlay;
    private boolean started;
    private boolean importing, savesTransferred;
    private boolean libraryLoaded;
    private boolean resumed;
    private DisplayManager displays;
    private CamSensor camSensor;
    private CamButtons camButtons;
    private CamThreats camThreats;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        // 调试包：am start … --ez dmArtDump true 只把触屏控件底图写到 files/dm/artdump/ 就退出（dm/android/tools/art_compare.sh 用）
        // Debug builds: am start … --ez dmArtDump true only writes the touch control art to files/dm/artdump/ and exits (used by dm/android/tools/art_compare.sh)
        if (BuildConfig.DEBUG && getIntent().getBooleanExtra("dmArtDump", false)) {
            try { new TouchOverlay(this, null, null).dumpArt(new File(getFilesDir(), "dm/artdump")); } catch (IOException e) { android.util.Log.e("dm", "art dump: " + e); }
            finish(); return;
        }
        current = new WeakReference<>(this);
        displays = getSystemService(DisplayManager.class);
        if (displays != null) displays.registerDisplayListener(this, null);
        camSensor = new CamSensor(this);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().getAttributes().layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS;
        view = new SurfaceView(this);
        view.getHolder().addCallback(this);
        gameFrame = new FrameLayout(this);
        gameFrame.addView(view, new FrameLayout.LayoutParams(-1, -1));
        setContentView(gameFrame);
        immersive();
    }

    private void immersive() {
        WindowInsetsController c = getWindow().getInsetsController();
        if (c != null) { c.hide(WindowInsets.Type.systemBars()); c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE); }
    }

    // 实体手柄：按键与摇杆在 PadInput 里合成宿主的手柄状态（nativePad → dm_pad_set），与触屏的虚拟手柄在游戏取手柄时合并。
    // 手柄事件在这里吃掉，不再往下传给视图（否则会触发触摸控件、系统返回等）。
    // Physical controller: keys and sticks are merged in PadInput into the host controller state (nativePad -> dm_pad_set), combined with
    // the touch stick when the game reads the controller. Controller events are consumed here and not passed on to the views.
    // 原生库载入之前（导入进度页、「导入包版本不对」等启动错误页）手柄事件不进 PadInput：它要调原生方法，库还没载入就是
    // UnsatisfiedLinkError，App 直接闪退（#178：装好新版、导入之前连上手柄就闪退）。这时交给系统，照普通界面处理
    // Before the native library is loaded (the import progress page, start errors such as "the import pack is for another version"), controller
    // events do not go to PadInput: it calls native methods, which throw UnsatisfiedLinkError while the library is not loaded and kill the app
    // (#178: connecting a controller after installing a new version, before the import, crashed it). The system handles them as on any other screen
    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        if (libraryLoaded && PadInput.onKey(e)) return true;
        return super.dispatchKeyEvent(e);
    }

    @Override public boolean onGenericMotionEvent(MotionEvent e) {
        if (libraryLoaded && PadInput.onMotion(e)) return true;
        return super.onGenericMotionEvent(e);
    }

    // 手柄布局下碰屏 = 切回触屏布局，这一根手指整根不执行（此刻触控控件还没露出来，落点可能正好压在看不见的按钮上；
    // iOS 的 front_ios.m 同样把这根手指吞掉）。之后的手指正常。
    // Touching the screen in the controller layout = back to the touch layout, and that finger is swallowed for its whole life (the touch
    // widgets are not shown yet and the landing point may sit on an invisible button; iOS front_ios.m swallows it the same way).
    private final Set<Integer> swallowed = new HashSet<>();

    @Override public boolean dispatchTouchEvent(MotionEvent e) {
        int action = e.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            boolean wasPad = PadInput.isPadMode();
            PadInput.onTouch();
            if (wasPad) swallowed.add(e.getPointerId(0));
        }
        boolean swallowThis = false;
        for (int i = 0; i < e.getPointerCount(); i++) if (swallowed.contains(e.getPointerId(i))) swallowThis = true;
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) swallowed.clear();
        else if (action == MotionEvent.ACTION_POINTER_UP) swallowed.remove(e.getPointerId(e.getActionIndex()));
        if (swallowThis) return true;
        return super.dispatchTouchEvent(e);
    }

    // 手柄布局隐藏触控控件（iOS 由覆盖层的 _padMode 控制） | The controller layout hides the touch widgets (iOS does it through _padMode)
    static void onPadMode(boolean pad) {
        DmActivity a = current.get();
        if (a == null) return;
        a.applyPadMode(pad);
    }

    private void applyPadMode(boolean pad) {
        if (touchOverlay == null) return;
        touchOverlay.setInputEnabled(!pad);
        touchOverlay.setVisibility(pad ? View.GONE : View.VISIBLE);
    }

    // 资源在玩家放的位置读（缺省 Download/S2X/D2R Mobile/data），要「所有文件访问」权限；没有就引导去系统设置页，回来再启动
    // Resources are read where the player put them (default Download/S2X/D2R Mobile/data), which needs "all files access"; without it, guide the player to the system settings page and start after returning
    private boolean ensureFileAccess() {
        if (Environment.isExternalStorageManager()) return true;
        TextView t = new TextView(this);
        t.setText(R.string.dmAndroidPermission);
        t.setTextSize(20); t.setPadding(64, 64, 64, 64);
        t.setOnClickListener(v -> startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + getPackageName()))));
        setContentView(t);
        return false;
    }

    // 导入包：玩家在电脑上用 dm/tools/d2rm_android.py 和自己的游戏文件做出 android 文件夹，拷到 Download/S2X/D2R Mobile/ 下；
    // 这里把它拷进内部目录 files/dm/（out、shaders、overlay、derived.tsv、pack_info.txt）。pack_info.txt 与已导入的逐字相同就不再拷。
    // 先拷到 files/dm/import.part/，齐了再逐项换上，pack_info.txt 最后放：中途被杀或空间不够，下次打开从头再导，不会用到半份。
    // 原生库加载之前做：不含游戏内容的发布包，几张表在库加载时就从 derived.tsv 读（dm/host/dm_derived_rt.h）。
    // Import pack: the player makes the android folder on a computer with dm/tools/d2rm_android.py and their own game files and copies it to
    // Download/S2X/D2R Mobile/; this copies it into the internal files/dm/ (out, shaders, overlay, derived.tsv, pack_info.txt). Nothing is copied
    // when pack_info.txt is the same as the imported one. It goes to files/dm/import.part/ first and replaces the items one by one once complete,
    // pack_info.txt last: if the app is killed or runs out of space, the next start imports again and half a copy is never used.
    // Done before the native library loads: in the release APK without game content, a few tables are read from derived.tsv at load time.
    private static final String[] IMPORT_ITEMS = {"out", "shaders", "overlay", "derived.tsv", "pack_info.txt"};
    // 可有可无的导入项：走覆盖层的自定义开关的各组合（物品注释与旧译名，#191；jni_android.c 启动时按开关挑一份）。
    // 旧导入包没有它，照常导入；新导入包没有它时，旧的那份删掉
    // Optional import items: the overlays for custom switches that go through the overlay (item notes and old names, #191; jni_android.c picks one at start).
    // Older import packs lack it and still import; when a new import pack lacks it, the old copy is removed
    private static final String[] OPTIONAL_ITEMS = {"overlay_variants"};

    private static String readText(File f) {
        try { return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8); } catch (IOException e) { return null; }
    }

    private static String packProduct(String info) {
        if (info != null) for (String line : info.split("\n")) if (line.startsWith("PRODUCT=")) return line.substring(8).trim();
        return null;
    }

    // true = 可以接着启动；false = 正在导入或已显示错误
    // true = startup can continue; false = importing, or an error is shown
    private boolean ensureImported(File source) {
        if (importing) return false;
        File runtime = new File(getFilesDir(), "dm");
        String want = readText(new File(source, "pack_info.txt")), have = readText(new File(runtime, "pack_info.txt"));
        if (want != null && !want.equals(have)) {
            String product = packProduct(want);
            if (!BuildConfig.DM_PRODUCT.equals(product)) { showStartError(getString(R.string.dmAndroidImportVersion, product)); return false; }
            importing = true;
            TextView t = new TextView(this);
            t.setTextSize(20); t.setPadding(64, 64, 64, 64); t.setText(getString(R.string.dmAndroidImporting, 0));
            setContentView(t);
            new Thread(() -> {
                String error = null;
                try { importPack(source, runtime, percent -> runOnUiThread(() -> t.setText(getString(R.string.dmAndroidImporting, percent)))); }
                catch (IOException e) { error = e.getMessage() == null ? e.toString() : e.getMessage(); }
                String failure = error;
                runOnUiThread(() -> {
                    importing = false;
                    if (failure != null) showStartError(getString(R.string.dmAndroidImportFailed, failure));
                    else startHost();
                });
            }, "dm-import").start();
            return false;
        }
        // 已导入的是给别的版本做的（App 升级了、导入包没重做）：同样要重做导入包。开发时直接推进来的没有 pack_info.txt，不核
        // The imported pack was made for another version (the app was updated, the pack was not remade): it has to be remade too.
        // Files pushed directly during development have no pack_info.txt and are not checked
        String product = packProduct(have);
        if (have != null && !BuildConfig.DM_PRODUCT.equals(product)) { showStartError(getString(R.string.dmAndroidImportVersion, product)); return false; }
        return true;
    }

    private interface Progress { void percent(int p); }

    private static void importPack(File source, File runtime, Progress progress) throws IOException {
        for (String item : IMPORT_ITEMS) if (!new File(source, item).exists()) throw new IOException("missing " + item);
        List<String> items = new ArrayList<>(Arrays.asList(IMPORT_ITEMS));
        for (String item : OPTIONAL_ITEMS) if (new File(source, item).exists()) items.add(item);
        File part = new File(runtime, "import.part");
        deleteTree(part);
        long sum = 0;
        for (String item : items) sum += treeSize(new File(source, item));
        final long total = sum;
        long[] done = {0}; int[] shown = {-1};
        byte[] buffer = new byte[1 << 20];
        for (String item : items) copyTree(new File(source, item), new File(part, item), buffer, bytes -> {
            done[0] += bytes;
            int p = (int) (done[0] * 100 / Math.max(1, total));
            if (p != shown[0]) { shown[0] = p; progress.percent(p); }
        });
        for (String item : items) {
            File from = new File(part, item), to = new File(runtime, item);
            deleteTree(to);
            if (!from.renameTo(to)) throw new IOException("rename " + item);
        }
        for (String item : OPTIONAL_ITEMS) if (!items.contains(item)) deleteTree(new File(runtime, item));
        deleteTree(part);
    }

    private interface Copied { void bytes(long n); }

    private static long treeSize(File f) {
        if (!f.isDirectory()) return f.length();
        long n = 0; File[] list = f.listFiles();
        if (list != null) for (File c : list) n += treeSize(c);
        return n;
    }

    private static void copyTree(File from, File to, byte[] buffer, Copied copied) throws IOException {
        if (from.isDirectory()) {
            if (!to.isDirectory() && !to.mkdirs()) throw new IOException("mkdir " + to.getName());
            File[] list = from.listFiles();
            if (list == null) throw new IOException("list " + from.getName());
            for (File c : list) copyTree(c, new File(to, c.getName()), buffer, copied);
            return;
        }
        File parent = to.getParentFile();
        if (parent != null && !parent.isDirectory() && !parent.mkdirs()) throw new IOException("mkdir " + parent.getName());
        try (InputStream in = new FileInputStream(from); OutputStream out = new FileOutputStream(to)) {
            for (int n; (n = in.read(buffer)) > 0; ) { out.write(buffer, 0, n); copied.bytes(n); }
        }
    }

    private static void deleteTree(File f) throws IOException {
        File[] list = f.isDirectory() ? f.listFiles() : null;
        if (list != null) for (File c : list) deleteTree(c);
        if (f.exists() && !f.delete()) throw new IOException("delete " + f.getName());
    }

    // 存档导出 / 导入（SaveTransfer）：游戏文件夹里放了 export 记号或 save-import 文件夹时，在原生库加载之前、每个进程做一次，结果用一条提示告诉玩家
    // Save export / import (SaveTransfer): with an export marker or a save-import folder in the game folder, done once per process before the native
    // library loads, and the result is told to the player in a toast
    private static final String YG_SAVE_FMT = "10";   // 10: 테스트 캐릭터 정리(실제 플레이로 시작)
    // save-import 폴더 내용 요약(이름·크기·시각). 지난번과 같으면 다시 가져오지 않는다
    private static String importStamp(File dir) {
        if (!dir.isDirectory()) return null;
        StringBuilder sb = new StringBuilder(); stampTree(dir, "", sb); return sb.toString();
    }
    private static void stampTree(File f, String rel, StringBuilder sb) {
        File[] l = f.listFiles(); if (l == null) return;
        java.util.Arrays.sort(l);
        for (File c : l) {
            String r = rel + "/" + c.getName();
            if (c.isDirectory()) stampTree(c, r, sb); else sb.append(r).append(':').append(c.length()).append(':').append(c.lastModified()).append('\n');
        }
    }
    private static String readSmall(File f) {
        try { return new String(java.nio.file.Files.readAllBytes(f.toPath()), java.nio.charset.StandardCharsets.UTF_8); } catch (IOException e) { return null; }
    }
    private static void writeSmall(File f, String s) {
        try { java.nio.file.Files.write(f.toPath(), s.getBytes(java.nio.charset.StandardCharsets.UTF_8)); } catch (IOException ignored) {}
    }

    private void transferSaves(File game) {
        String stamp = new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date());
        // 엽굵 모드판: 엽굵 세이브(save_yg)는 Download/S2X/D2R Mobile/yg/ 폴더의 export 표시·save-import 폴더로 내보내고 가져온다
        // 엽굵 세이브 저장 방식이 바뀌면(YG_SAVE_FMT) 깨진 엽굵 세이브를 지우고 다시 가져오게 함
        File sy = new File(getFilesDir(), "save_yg"), fmt = new File(getFilesDir(), "save_yg.fmt");
        if (!YG_SAVE_FMT.equals(readSmall(fmt))) {
            File[] l = sy.isDirectory() ? sy.listFiles() : null; boolean had = l != null && l.length > 0;
            try { if (l != null) for (File c : l) deleteTree(c); } catch (IOException ignored) {}
            new File(getFilesDir(), "import_seen_yg").delete(); writeSmall(fmt, YG_SAVE_FMT);
            // 테스트용으로 넣어 둔 가져오기 폴더·테스트 꾸러미도 지움(테스트 캐릭터가 다시 들어오지 않게)
            try { File imp = new File(new File(game, "yg"), SaveTransfer.IMPORT_DIR); if (imp.exists()) deleteTree(imp); } catch (IOException ignored) {}
            new File(new File(game, "yg"), "testkit").delete();
            if (had) Toast.makeText(this, "엽굵 세이브 저장 방식이 바뀌어 예전 엽굵 세이브를 지웠어요", Toast.LENGTH_LONG).show();
        }
        File main = new File(getFilesDir(), "import_seen"), seenYg = new File(getFilesDir(), "import_seen_yg");
        String st = importStamp(new File(game, SaveTransfer.IMPORT_DIR));
        java.util.List<SaveTransfer.Result> all = new java.util.ArrayList<>(SaveTransfer.run(game, new File(getFilesDir(), "save"), stamp, st == null || !st.equals(readSmall(main))));
        if (st != null) writeSmall(main, st);
        File ygGame = new File(game, "yg");
        java.util.List<SaveTransfer.Result> yg = new java.util.ArrayList<>();
        if (ygGame.isDirectory()) {
            sy.mkdirs(); String sty = importStamp(new File(ygGame, SaveTransfer.IMPORT_DIR));
            yg = SaveTransfer.run(ygGame, sy, stamp, sty == null || !sty.equals(readSmall(seenYg)));
            if (sty != null) writeSmall(seenYg, sty);
        }
        all.addAll(yg);
        int nMain = all.size() - yg.size(), idx = 0;
        for (SaveTransfer.Result r : all) {
            String where = r.path == null ? null : "Download/S2X/D2R Mobile/" + (idx++ >= nMain ? "yg/" : "") + r.path;
            String text = switch (r.kind) {
                case SaveTransfer.EXPORTED -> getString(R.string.dmAndroidSaveExported, where);
                case SaveTransfer.EXPORT_EMPTY -> getString(R.string.dmAndroidSaveExportEmpty);
                case SaveTransfer.IMPORTED -> r.path == null ? (r.skipped == null ? null : getString(R.string.dmAndroidSaveImportNothing, r.skipped))
                    : r.skipped == null ? getString(R.string.dmAndroidSaveImported, r.path) : getString(R.string.dmAndroidSaveImportedSome, r.path, r.skipped);
                case SaveTransfer.IMPORT_REJECTED -> getString(R.string.dmAndroidSaveImportRejected, r.path);
                default -> getString(R.string.dmAndroidSaveTransferFailed, r.path);
            };
            android.util.Log.i("dm", "存档导出 / 导入：结果 " + r.kind + "，" + r.path + (r.skipped == null ? "" : "，已有没导：" + r.skipped) + (r.merge == SaveTransfer.MERGE_NONE ? "" : "，共享仓库并回 " + r.merge));
            if (text != null) Toast.makeText(this, text, Toast.LENGTH_LONG).show();
            if (r.merge != SaveTransfer.MERGE_NONE)
                Toast.makeText(this, getString(r.merge == SaveTransfer.MERGE_QUEUED ? R.string.dmAndroidSaveStashMerge : r.merge == SaveTransfer.MERGE_ALREADY ? R.string.dmAndroidSaveStashMerged : R.string.dmAndroidSaveStashSamePhone), Toast.LENGTH_LONG).show();
        }
    }

    // 엽굵 모드판: 시작할 때 일반 / 엽굵 모드를 고른다. 엽굵 모드는 yupgoolg 덮어쓰기 묶음과 전용 세이브 폴더(save_yg)를 쓴다.
    private int ygMode = -1;
    private boolean ygAsking;
    // 난이도 변경하기: 저항 감소(보통,악몽,지옥). null = 게임 데이터 그대로
    private static final String[] YG_RESIST_NAMES = {"원본 (0 / -40 / -100)", "엽굵 (-30 / -200 / -400)", "쉽게 (0 / 0 / 0)", "어렵게 (-50 / -300 / -600)"};
    private static final String[] YG_RESIST = {null, "-30,-200,-400", "0,0,0", "-50,-300,-600"};
    private static final String[] YG_MODES = {"오리지널", "엽굵 모드", "드랍율 엽굵 모드"};
    // 모드 선택 화면: 디아2 느낌(어두운 바탕 + 금색 제목 + 디아 버튼). 화질은 지난 선택을 기억, 인원수는 게임 안 HUD 에서, 난이도는 캐릭터 선택 화면의 「난이도」 버튼에서
    private void askYgMode() {
        if (ygAsking) return;
        ygAsking = true;
        final android.content.SharedPreferences pref = getSharedPreferences("yg_settings", MODE_PRIVATE);
        final float d = getResources().getDisplayMetrics().density;
        FrameLayout root = new FrameLayout(this);
        root.setBackground(new android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xFF1B1511, 0xFF0B0907, 0xFF000000}));
        android.widget.LinearLayout col = new android.widget.LinearLayout(this);
        col.setOrientation(android.widget.LinearLayout.VERTICAL); col.setGravity(android.view.Gravity.CENTER_HORIZONTAL);
        android.widget.TextView t1 = new android.widget.TextView(this), t2 = new android.widget.TextView(this);
        t1.setText("DIABLO II"); t1.setTextColor(0xFFC7B377); t1.setTextSize(40); t1.setTypeface(android.graphics.Typeface.create(android.graphics.Typeface.SERIF, android.graphics.Typeface.BOLD));
        t1.setShadowLayer(8 * d, 0, 0, 0xFF8A2A10); t1.setLetterSpacing(0.12f);
        t2.setText("엽굵 모드판"); t2.setTextColor(0xFFA89A78); t2.setTextSize(16); t2.setTypeface(android.graphics.Typeface.create(android.graphics.Typeface.SERIF, android.graphics.Typeface.NORMAL));
        t2.setPadding(0, 0, 0, (int) (22 * d));
        col.addView(t1); col.addView(t2);
        for (int k = 0; k < YG_MODES.length; k++) {
            final int which = k;
            YgDiaButton b = new YgDiaButton(this, YG_MODES[k], 18, () -> startYgMode(which, pref));
            android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams((int) (300 * d), (int) (54 * d)); lp.bottomMargin = (int) (12 * d);
            col.addView(b, lp);
        }
        final String[] Q = {"화질: 기본", "화질: 저화질 (렉 줄이기)"};
        final YgDiaButton[] qb = new YgDiaButton[1];
        qb[0] = new YgDiaButton(this, Q[pref.getBoolean("lowq", false) ? 1 : 0], 14, () -> {
            boolean v = !pref.getBoolean("lowq", false); pref.edit().putBoolean("lowq", v).apply(); qb[0].setLabel(Q[v ? 1 : 0]); });
        android.widget.LinearLayout.LayoutParams qlp = new android.widget.LinearLayout.LayoutParams((int) (220 * d), (int) (40 * d)); qlp.topMargin = (int) (14 * d);
        col.addView(qb[0], qlp);
        root.addView(col, new FrameLayout.LayoutParams(-2, -2, android.view.Gravity.CENTER));
        setContentView(root);
    }
    private void startYgMode(int which, android.content.SharedPreferences pref) {
        if (!ygAsking) return;
        ygAsking = false;
        try {
            if (pref.getBoolean("lowq", false)) {
                Os.setenv("DM_ANDROID_RES", "720", true);
                Os.setenv("DM_3D_SCALE_FLOOR", "0.5", true);
            }
            Os.unsetenv("DM_PLAYERS");   // 인원수는 게임 안 HUD 에서 고름
            applyResist(pref);
            if (which >= 1) {   // 엽굵 모드 둘은 세이브(save_yg)를 같이 쓴다
                File save = new File(getFilesDir(), "save_yg");
                save.mkdirs();
                Os.setenv("DM_YG", "1", true);
                Os.setenv("DM_SAVE", save.getAbsolutePath(), true);
                if (which == 2) Os.setenv("DM_YGDROP", "1", true); else Os.unsetenv("DM_YGDROP");
                // 테스트 아이템 깔기 기능은 뺐음(실제 플레이로 테스트). 남아 있는 testkit 파일은 지움
                new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "S2X/D2R Mobile/yg/testkit").delete();
                Os.unsetenv("DM_TEST_GIVE");
            } else {
                Os.unsetenv("DM_YG");
                Os.unsetenv("DM_YGDROP");
            }
        } catch (ErrnoException e) { showStartError(getString(R.string.dmAndroidStorage)); return; }
        ygMode = which;
        startHost();
    }
    private void applyResist(android.content.SharedPreferences pref) throws ErrnoException {
        int rs = Math.max(0, Math.min(YG_RESIST.length - 1, pref.getInt("resist", 0)));
        if (YG_RESIST[rs] != null) Os.setenv("DM_YG_RESIST", YG_RESIST[rs], true); else Os.unsetenv("DM_YG_RESIST");   // 게임이 30틱마다 다시 읽음(dm_rift.c)
    }
    // 캐릭터 선택 화면의 「난이도」 버튼: 저항 감소 단계 고르기(실행 중에도 바로 적용)
    private void pickResist(YgDiaButton b) {
        final android.content.SharedPreferences pref = getSharedPreferences("yg_settings", MODE_PRIVATE);
        new AlertDialog.Builder(this).setTitle("난이도 (몬스터 저항 감소)")
            .setSingleChoiceItems(YG_RESIST_NAMES, Math.max(0, Math.min(YG_RESIST.length - 1, pref.getInt("resist", 0))), (dd, w) -> {
                pref.edit().putInt("resist", w).apply();
                try { applyResist(pref); } catch (ErrnoException ignored) { }
                b.setLabel("난이도: " + YG_RESIST_NAMES[w].replaceAll(" \\(.*", ""));
                dd.dismiss();
            }).show();
    }

    // 지난 실행의 로그(boot.log)를 Download/S2X/D2R Mobile/yg/boot_last.log 로 복사 — 튕겼을 때 원인 확인용
    private void copyLastLog(File dir) {
        try {
            File ext = getExternalFilesDir(null);
            File[] cands = { new File(new File(getFilesDir(), "dm"), "boot.log"), ext == null ? null : new File(new File(ext, "dm"), "boot.log") };
            File best = null; for (File f : cands) if (f != null && f.isFile() && (best == null || f.lastModified() > best.lastModified())) best = f;
            if (best == null) return;
            dir.mkdirs(); long n = best.length(), skip = Math.max(0, n - 2_000_000);
            try (java.io.RandomAccessFile in = new java.io.RandomAccessFile(best, "r"); java.io.FileOutputStream out = new java.io.FileOutputStream(new File(dir, "boot_last.log"))) {
                in.seek(skip); byte[] buf = new byte[65536]; int r; while ((r = in.read(buf)) > 0) out.write(buf, 0, r); }
        } catch (Throwable ignored) {}
    }

    private void startHost() {
        if (bootFailure != 0) { showBootFailure(); return; }
        if (started || importing || !resumed || !ensureFileAccess()) return;
        File downloads = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
        if (!libraryLoaded && !savesTransferred) { savesTransferred = true; copyLastLog(new File(downloads, "S2X/D2R Mobile/yg")); transferSaves(new File(downloads, "S2X/D2R Mobile")); }
        if (!libraryLoaded && !ensureImported(new File(downloads, "S2X/D2R Mobile/android"))) return;
        if (!libraryLoaded && ygMode < 0) { askYgMode(); return; }
        if (gameFrame.getParent() == null) setContentView(gameFrame);
        if (!libraryLoaded) {
            // 与 jni_android.c 选运行目录同一条规则：内部目录有主程序就用内部目录，否则用外部私有目录
            // Same rule as jni_android.c's choice of runtime directory: internal storage when it has the main module, otherwise external private storage
            File ext = getExternalFilesDir(null), internal = new File(getFilesDir(), "dm");
            File runtime = new File(internal, "out/main.patched.bin").canRead() || ext == null ? internal : new File(ext, "dm");
            try { Os.setenv("DM_DERIVED", new File(runtime, "derived.tsv").getAbsolutePath(), true); } catch (ErrnoException e) { showStartError(getString(R.string.dmAndroidStorage)); return; }
            try { System.loadLibrary("dm"); libraryLoaded = true; }
            catch (UnsatisfiedLinkError error) { showStartError(getString(R.string.dmAndroidLibrary)); return; }
        }
        if (touchOverlay == null) {
            int[] gameIds = {R.string.dmAndroidAttack, R.string.dmAndroidSkill1, R.string.dmAndroidSkill2, R.string.dmAndroidSkill3, R.string.dmAndroidSkill4,
                R.string.dmAndroidPortal, R.string.dmAndroidPotion1, R.string.dmAndroidPotion2, R.string.dmAndroidPotion3, R.string.dmAndroidPotion4,
                R.string.dmAndroidMenu, R.string.dmAndroidMap, R.string.dmAndroidMove, R.string.dmAndroidSwap, R.string.dmAndroidDifficulty};
            int[] navIds = {R.string.dmConfirm, R.string.dmAndroidBack, R.string.dmAndroidAction, R.string.dmAndroidBind, R.string.dmAndroidNext};
            String[] gameLabels = new String[gameIds.length], navLabels = new String[navIds.length];
            for (int i = 0; i < gameIds.length; i++) gameLabels[i] = getString(gameIds[i]);
            for (int i = 0; i < navIds.length; i++) navLabels[i] = getString(navIds[i]);
            touchOverlay = new TouchOverlay(this, gameLabels, navLabels);
            touchOverlay.setOnApplyWindowInsetsListener((v, insets) -> {
                android.graphics.Insets safe = insets.getInsets(WindowInsets.Type.displayCutout());
                touchOverlay.setSafeInsets(safe.left, safe.right, safe.bottom);
                return insets;
            });
            if (BuildConfig.DEBUG && getIntent().getBooleanExtra("dmNoHud", false)) touchOverlay.setDebugNoHud(true);   // 调试包：量游戏自己的 HUD 时不画自绘层 | debug builds: no overlay drawing while measuring the game's own HUD
            gameFrame.addView(touchOverlay, new FrameLayout.LayoutParams(-1, -1));
            touchOverlay.requestApplyInsets();
        }
        if (!view.getHolder().getSurface().isValid() || view.getWidth() <= 0 || view.getHeight() <= 0) return;
        File ext = getExternalFilesDir(null);
        if (ext == null) { showStartError(getString(R.string.dmAndroidStorage)); return; }
        nativeSurface(view.getHolder().getSurface(), view.getWidth(), view.getHeight());
        updateRefresh();
        // 资源目录缺省 Download/S2X/D2R Mobile/data；没有这个目录、而早先的 Download/data 在时沿用早先的位置，已装好的手机不必搬数据。
        // 按目录判断而不按 .build.config：它也可以由导入的覆盖层提供，资源目录里就没有。
        // The resource directory defaults to Download/S2X/D2R Mobile/data; when that directory does not exist but the earlier
        // Download/data does, the earlier one is kept, so existing installs need not move their data. The test is the directory,
        // not .build.config: the imported overlay can provide that file, and then the resource directory has none.
        File data = new File(downloads, "S2X/D2R Mobile/data"), earlier = new File(downloads, "data");
        if (!data.isDirectory() && earlier.isDirectory()) data = earlier;
        String src = data.getAbsolutePath();
        int result = nativeStart(getFilesDir().getAbsolutePath(), ext.getAbsolutePath(), src, Locale.getDefault().toLanguageTag());
        if (result < 0) {
            int resource = switch (result) {
                case -2 -> R.string.dmAndroidMissingData;
                case -3 -> R.string.dmAndroidMissingModules;
                case -4 -> R.string.dmAndroidMissingShaders;
                case -5 -> R.string.dmAndroidMissingConfig;
                case -9 -> R.string.dmAndroidMissingOverlay;
                case -10 -> R.string.dmAndroidInvalidOverlay;
                default -> 0;
            };
            showStartError(resource == 0 ? getString(R.string.dmAndroidStartFailed, result) : getString(resource)); return;
        }
        started = true;
        applyPadMode(PadInput.isPadMode());
        if (camSensor != null) camSensor.start(nativeCamSensor());
        // 越肩镜头的左右转按钮：盖在触屏层上面，只收按钮上的触摸。镜头可以在局中从「自定义」页打开（dm_cam.c dm_cam_mode），所以总是加上：
        // 镜头没在出图时按钮不画、触摸全部漏给下面的触屏层（nativeCamActive，每帧问一次）
        // Turn buttons of the over-the-shoulder camera: above the touch layer, taking only touches on the buttons. The camera can be turned on mid-game from
        // the Custom page (dm_cam.c dm_cam_mode), so they are always added: while the camera is not drawing the buttons are not drawn and every touch falls
        // through to the touch layer below (nativeCamActive, asked every frame)
        // 画面外的怪的箭头与地图上的朝向箭头放在按钮下面一层：只画不收触摸，镜头关着时什么都不画
        // The off-picture monster arrows and the map heading arrow go one layer below the buttons: drawing only, no touches, nothing drawn while the camera is off
        if (camButtons == null) {
            camThreats = new CamThreats(this); gameFrame.addView(camThreats, new FrameLayout.LayoutParams(-1, -1));
            camButtons = new CamButtons(this); gameFrame.addView(camButtons, new FrameLayout.LayoutParams(-1, -1)); }
        if (camButtons != null) camButtons.start();
        if (camThreats != null) camThreats.start();
        if (ygUpdate == null) {
            float d = getResources().getDisplayMetrics().density;
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams((int) (220 * d), (int) (62 * d), android.view.Gravity.TOP | android.view.Gravity.START);
            lp.leftMargin = (int) (28 * d); lp.topMargin = (int) (16 * d);
            ygUpdate = new YgUpdateButton(this); gameFrame.addView(ygUpdate, lp);
            String dataVer = "없음";
            try { for (String l : new String(java.nio.file.Files.readAllBytes(new File(getFilesDir(), "dm/pack_info.txt").toPath()), "UTF-8").split("\n"))
                    if (l.startsWith("YG=")) dataVer = l.substring(3).trim(); } catch (Exception ignored) { }
            ygUpdate.setVersion(getString(R.string.ygBuild), dataVer + " (" + YG_MODES[Math.max(0, ygMode)] + ")");
            if (ygMode >= 1) {   // 엽굵 모드: 업데이트 버튼 아래 「난이도」 버튼(캐릭터 선택 화면에서만)
                int rs = Math.max(0, Math.min(YG_RESIST.length - 1, getSharedPreferences("yg_settings", MODE_PRIVATE).getInt("resist", 0)));
                final YgDiaButton[] db = new YgDiaButton[1];
                db[0] = new YgDiaButton(this, "난이도: " + YG_RESIST_NAMES[rs].replaceAll(" \\(.*", ""), 14, () -> pickResist(db[0]));
                FrameLayout.LayoutParams dlp = new FrameLayout.LayoutParams((int) (150 * d), (int) (40 * d), android.view.Gravity.TOP | android.view.Gravity.START);
                dlp.leftMargin = (int) (28 * d); dlp.topMargin = (int) (16 * d + 80 * d);
                gameFrame.addView(db[0], dlp); db[0].outOfGameOnly(); } }
        ygUpdate.start();
        nativeFocus(3);
    }

    private void showStartError(String message) {
        TextView t = new TextView(this);
        t.setText(message); t.setTextSize(20); t.setPadding(64, 64, 64, 64);
        setContentView(t);
    }

    // 原生线程只投递主线程工作，不持有 Activity，也不直接操作视图。
    // Native threads only post UI work; they neither retain the Activity nor touch views.
    private static void showNativeFailure(int code) {
        bootFailure = code;
        DmActivity activity = current.get();
        if (activity != null) activity.runOnUiThread(() -> {
            if (!activity.isDestroyed()) activity.showBootFailure();
        });
    }

    private void showBootFailure() {
        releaseTouches();
        showStartError(getString(bootFailure == -6 ? R.string.dmAndroidGraphicsFailed : R.string.dmAndroidHostStopped));
    }

    private static void showNativeInput(long id, String title, String sub, String guide, String initial,
                                        int maxChars, int nameRule, int numericMax) {
        DmActivity activity = current.get();
        if (activity == null) { nativeTextResult(id, false, ""); return; }
        activity.runOnUiThread(() -> activity.openInput(id, title, sub, guide, initial, maxChars, nameRule != 0, numericMax));
    }

    private void openInput(long id, String title, String sub, String guide, String initial,
                           int maxChars, boolean nameRule, int numericMax) {
        if (!resumed || isFinishing() || isDestroyed() || inputDialog != null) { nativeTextResult(id, false, ""); return; }
        releaseTouches();
        EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setInputType(numericMax >= 0 ? InputType.TYPE_CLASS_NUMBER : InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        input.setHint(nameRule ? getString(R.string.dmNameBlankRandom) : guide);
        input.setText(TextInputRules.normalize(initial, maxChars, nameRule, numericMax));
        input.setSelection(input.length());
        String message = sub + (sub.isEmpty() || guide.isEmpty() ? "" : "\n") + guide;
        if (nameRule) message += (message.isEmpty() ? "" : "\n") + getString(R.string.dmNameRule);
        if (numericMax >= 0) message = getString(R.string.dmAndroidQuantityRange, numericMax);
        if (title.isEmpty()) title = getString(nameRule ? R.string.dmNameTitle : numericMax >= 0 ? R.string.dmQtyTitle : R.string.dmInputTitle);
        final boolean[] finished = {false};
        AlertDialog dialog = new AlertDialog.Builder(this).setTitle(title).setMessage(message).setView(input)
            .setPositiveButton(R.string.dmConfirm, null).setNegativeButton(R.string.dmCancel, (d, which) -> {})
            .create();
        inputDialog = dialog;
        dialog.setOnDismissListener(d -> {
            if (inputDialog == dialog) inputDialog = null;
            if (!finished[0]) { finished[0] = true; nativeTextResult(id, false, ""); }
            if (resumed) immersive();
        });
        dialog.setOnShowListener(d -> {
            Runnable check = () -> {
                boolean composing = BaseInputConnection.getComposingSpanStart(input.getText()) >= 0;
                int error = nameRule ? TextInputRules.nameError(input.getText().toString()) : 0;
                input.setError(composing ? getString(R.string.dmNamePickIme) : error == 1 ? getString(R.string.dmNameTooShort) : error == 2 ? getString(R.string.dmNameEdge) : null);
                dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(!composing && error == 0);
            };
            Runnable settle = () -> {
                Editable text = input.getText();
                if (BaseInputConnection.getComposingSpanStart(text) < 0) {
                    String normalized = TextInputRules.normalize(text.toString(), maxChars, nameRule, numericMax);
                    if (!normalized.contentEquals(text)) { input.setText(normalized); input.setSelection(input.length()); return; }
                }
                check.run();
            };
            // 输入法结束组字（点候选、按完成）时常常只去掉组字标记、文字不变：TextWatcher 收不到，「确定」一直灰、提示停在「先选完字」。
            // 组字状态一变就和文字变化一样处理（规整 + 重判）：SpanWatcher 挂在文字上，Editable.Factory 让每次 setText 换上的新文字也挂着它。
            // When the IME finishes composing (picking a candidate, Done) it often only removes the composing span and keeps the text: TextWatcher is not
            // called, so OK stays disabled with "finish choosing characters". A change of composing state is handled like a text change (normalize + check):
            // a SpanWatcher sits on the text, and an Editable.Factory attaches it to the new text after every setText.
            SpanWatcher composingWatch = new SpanWatcher() {
                boolean composing = BaseInputConnection.getComposingSpanStart(input.getText()) >= 0;
                private void changed(Spannable text) {
                    boolean now = BaseInputConnection.getComposingSpanStart(text) >= 0;
                    if (now != composing) { composing = now; input.post(settle); }
                }
                public void onSpanAdded(Spannable text, Object what, int start, int end) { changed(text); }
                public void onSpanRemoved(Spannable text, Object what, int start, int end) { changed(text); }
                public void onSpanChanged(Spannable text, Object what, int ostart, int oend, int nstart, int nend) { changed(text); }
            };
            input.setEditableFactory(new Editable.Factory() {
                @Override public Editable newEditable(CharSequence source) {
                    Editable e = super.newEditable(source);
                    e.setSpan(composingWatch, 0, e.length(), Spanned.SPAN_INCLUSIVE_INCLUSIVE);
                    return e;
                }
            });
            input.getText().setSpan(composingWatch, 0, input.length(), Spanned.SPAN_INCLUSIVE_INCLUSIVE);
            input.addTextChangedListener(new TextWatcher() {
                public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
                public void onTextChanged(CharSequence s, int start, int before, int count) {}
                public void afterTextChanged(Editable text) { settle.run(); }
            });
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
                finished[0] = true;
                nativeTextResult(id, true, input.getText().toString());
                dialog.dismiss();
            });
            check.run();
            input.requestFocus();
            if (dialog.getWindow() != null) dialog.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        });
        dialog.show();
    }

    private void releaseTouches() {
        if (touchOverlay != null) touchOverlay.cancelTouches();
        if (started) nativeTouch(0, new int[0], new float[0], new float[0]);
    }

    private void updateRefresh() {
        if (libraryLoaded) nativeRefresh(view.getDisplay() == null ? 0 : view.getDisplay().getRefreshRate());
    }
    @Override public void onDisplayAdded(int id) { updateRefresh(); }
    @Override public void onDisplayRemoved(int id) { updateRefresh(); }
    @Override public void onDisplayChanged(int id) { updateRefresh(); }
    @Override protected void onResume() { super.onResume(); resumed = true; immersive(); startHost(); updateRefresh(); if (started) { nativeFocus(3); if (touchOverlay != null && bootFailure == 0) applyPadMode(PadInput.isPadMode()); if (camSensor != null) camSensor.start(nativeCamSensor()); if (camButtons != null) camButtons.start(); if (camThreats != null) camThreats.start(); if (ygUpdate != null) ygUpdate.start(); } }
    @Override protected void onPause() { resumed = false; if (camSensor != null) camSensor.stop(); if (camButtons != null) camButtons.stop(); if (camThreats != null) camThreats.stop(); if (ygUpdate != null) ygUpdate.stop(); if (inputDialog != null) inputDialog.dismiss(); releaseTouches(); PadInput.reset(); if (touchOverlay != null) touchOverlay.setInputEnabled(false); if (started) nativeFocus(0); super.onPause(); }
    @Override protected void onStart() { super.onStart(); if (started) nativeFocus(2); }
    @Override protected void onStop() { if (started) nativeFocus(1); com.xiaoboluo.d2r.widget.HeroWidgetProvider.requestUpdate(this); super.onStop(); }
    @Override protected void onDestroy() { if (displays != null) displays.unregisterDisplayListener(this); if (inputDialog != null) inputDialog.dismiss(); if (current.get() == this) current.clear(); super.onDestroy(); }
    @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) immersive(); else releaseTouches(); }

    @Override public void surfaceCreated(SurfaceHolder h) {}
    @Override public void surfaceChanged(SurfaceHolder h, int format, int w, int ht) {
        if (libraryLoaded) nativeSurface(h.getSurface(), w, ht);
        updateRefresh();
        startHost();
    }
    @Override public void surfaceDestroyed(SurfaceHolder h) { releaseTouches(); if (libraryLoaded) nativeSurface(null, 0, 0); }

}

package com.xiaoboluo.d2r;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;

// 엽굵 모드판: 디아2 기본 버튼 모양(어두운 돌 바탕 + 금색 테두리·글자)을 코드로 그리는 버튼. 모드 선택 화면·캐릭터 선택 화면에서 씀.
// outOfGameOnly = true 면 게임 밖(캐릭터 선택 화면)에서만 보임(YgUpdateButton 과 같은 방식).
final class YgDiaButton extends View {
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), edge = new Paint(Paint.ANTI_ALIAS_FLAG),
            inner = new Paint(Paint.ANTI_ALIAS_FLAG), text = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF box = new RectF();
    private final float dp;
    private String label;
    private final Runnable click;
    private boolean pressed, outOfGameOnly;
    private final Runnable poll = new Runnable() {
        @Override public void run() { setVisibility(DmActivity.nativeInGame() == 0 ? VISIBLE : GONE); postDelayed(this, 500); }
    };

    YgDiaButton(Context c, String label, float textDp, Runnable click) {
        super(c);
        dp = c.getResources().getDisplayMetrics().density; this.label = label; this.click = click;
        edge.setStyle(Paint.Style.STROKE); edge.setStrokeWidth(2 * dp); edge.setColor(0xFF8A6D3B);
        inner.setStyle(Paint.Style.STROKE); inner.setStrokeWidth(1 * dp); inner.setColor(0xFF3A2E1E);
        text.setColor(0xFFC7B377); text.setTextAlign(Paint.Align.CENTER);
        text.setTypeface(Typeface.create(Typeface.SERIF, Typeface.BOLD)); text.setTextSize(textDp * dp);
        text.setShadowLayer(2 * dp, 1 * dp, 1 * dp, 0xFF000000);
    }

    void setLabel(String s) { label = s; invalidate(); }
    void outOfGameOnly() { outOfGameOnly = true; setVisibility(GONE); removeCallbacks(poll); post(poll); }

    @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
        fill.setShader(new LinearGradient(0, 0, 0, h, 0xFF2E2822, 0xFF14110E, Shader.TileMode.CLAMP));
    }

    @Override protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight(), r = 3 * dp;
        box.set(dp, dp, w - dp, h - dp);
        c.drawRoundRect(box, r, r, fill);
        if (pressed) { Paint p = new Paint(); p.setColor(0x40000000); c.drawRoundRect(box, r, r, p); }
        c.drawRoundRect(box, r, r, edge);
        box.inset(3 * dp, 3 * dp);
        c.drawRoundRect(box, r, r, inner);
        float y = h / 2 - (text.descent() + text.ascent()) / 2 + (pressed ? dp : 0);
        c.drawText(label, w / 2, y, text);
    }

    @Override public boolean onTouchEvent(MotionEvent e) {
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN: pressed = true; invalidate(); return true;
            case MotionEvent.ACTION_CANCEL: pressed = false; invalidate(); return true;
            case MotionEvent.ACTION_UP:
                pressed = false; invalidate();
                if (e.getX() >= 0 && e.getY() >= 0 && e.getX() <= getWidth() && e.getY() <= getHeight() && click != null) click.run();
                return true;
        }
        return true;
    }
}

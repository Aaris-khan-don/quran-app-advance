package com.aaris.quran;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.text.Layout;
import android.widget.TextView;

/** Draws a selection behind each visual line of Android-shaped text. */
final class RoundedTextHighlight {
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path selection = new Path();
    private final Path lineClip = new Path();
    private final RectF bounds = new RectF();
    private final float density;

    RoundedTextHighlight(Context context) {
        density = context.getResources().getDisplayMetrics().density;
    }

    boolean boundsForLine(Layout layout, int start, int end, int line, RectF out) {
        selection.reset();
        layout.getSelectionPath(start, end, selection);
        lineClip.reset();
        lineClip.addRect(layout.getLineLeft(line), layout.getLineTop(line),
                layout.getLineRight(line), layout.getLineBottom(line), Path.Direction.CW);
        if (!selection.op(lineClip, Path.Op.INTERSECT)) return false;
        selection.computeBounds(out, true);
        return !out.isEmpty();
    }

    void draw(Canvas canvas, TextView view, int start, int end, int color) {
        Layout layout = view.getLayout();
        if (layout == null || start < 0 || end <= start || end > layout.getText().length()) return;
        CharSequence text = layout.getText();
        int first = layout.getLineForOffset(start);
        int last = layout.getLineForOffset(end - 1);
        fill.setColor(color);
        int saved = canvas.save();
        canvas.translate(view.getTotalPaddingLeft(), view.getTotalPaddingTop());
        for (int line = first; line <= last; line++) {
            int from = Math.max(start, layout.getLineStart(line));
            int to = Math.min(end, layout.getLineVisibleEnd(line));
            while (from < to && Character.isWhitespace(text.charAt(from))) from++;
            while (from < to && Character.isWhitespace(text.charAt(to - 1))) to--;
            if (from >= to || !boundsForLine(layout, from, to, line, bounds)) continue;
            float verticalInset = Math.max(density, Math.min(6 * density, bounds.height() * .07f));
            bounds.inset(-2 * density, verticalInset);
            float radius = Math.min(18 * density, bounds.height() / 2f);
            if (radius > 0) canvas.drawRoundRect(bounds, radius, radius, fill);
        }
        canvas.restoreToCount(saved);
    }
}

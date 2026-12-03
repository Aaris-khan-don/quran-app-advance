package com.aaris.quran;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.Typeface;
import android.graphics.Rect;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.util.TypedValue;
import android.view.accessibility.AccessibilityManager;
import android.text.*;
import android.text.style.ClickableSpan;
import android.text.style.BackgroundColorSpan;
import android.text.method.LinkMovementMethod;
import android.view.*;
import com.aaris.quran.core.Ayah;
import java.util.*;

/** Android's text layout owns shaping and wrapping; spans retain exact source word ranges. */
final class QuranText extends ArabicText {
    interface Listener { void onWord(ContentStore.Word word,QuranText owner); }
    private BackgroundColorSpan selected,pressedHighlight;
    private Listener wordListener, holdListener;
    private int linkedStart = -1, linkedEnd = -1, linkedInk;
    private final Paint flipPanel = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path flipPath = new Path();
    private final RectF flipBounds = new RectF();
    private StaticLayout flipText;
    private int flipBackground, flipMask;
    private final Runnable closeFlip = this::closeMeaningFlip;
    private final String source;
    private final int touchSlop;
    private WordSpan pressedSpan;
    private float downX,downY;
    private boolean longPressTriggered;
    private final Runnable longPress=()->{
        if(pressedSpan==null||!isPressed())return;
        if(holdListener!=null){
            holdListener.onWord(pressedSpan.word,this);
            performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
            longPressTriggered=true;
        }else longPressTriggered=performLongClick();
        if(longPressTriggered)clearPress();
    };
    @SuppressLint("WrongConstant") // SDK 35 annotates this API with LineBreaker constants that are unavailable below API 29.
    QuranText(Context c,Typeface font,Ayah ayah,List<ContentStore.Word> words,float size,Listener listener) {
        super(c);wordListener=listener;source=ayah.arabic;touchSlop=ViewConfiguration.get(c).getScaledTouchSlop();setTypeface(font);setTextSize(size);
        setTextDirection(View.TEXT_DIRECTION_RTL);setLayoutDirection(View.LAYOUT_DIRECTION_RTL);
        setGravity(Gravity.START);setIncludeFontPadding(true);setLineSpacing(Glass.dp(c,10),1.08f);
        setBreakStrategy(Layout.BREAK_STRATEGY_SIMPLE);setHyphenationFrequency(Layout.HYPHENATION_FREQUENCY_NONE);
        setPadding(Glass.dp(c,3),Glass.dp(c,6),Glass.dp(c,3),Glass.dp(c,8));
        String rendered=source;
        // Tanzil keeps the unnumbered opening Bismillah on the first ayah's source line.
        // Replace only the fourth separator space at render time. This is independent of word
        // gloss alignment (notably the distinct Bismillah diacritics at 95:1 and 97:1), so source
        // bytes, hashes and all source offsets remain unchanged.
        if(ayah.number==1&&ayah.surah!=1&&ayah.surah!=9){
            int split=-1;
            for(int word=0;word<4&&split<source.length();word++)split=source.indexOf(' ',split+1);
            if(split>=0){
                StringBuilder formatted=new StringBuilder(source);formatted.setCharAt(split,'\n');rendered=formatted.toString();
            }
        }
        SpannableString value=new SpannableString(rendered);
        for(ContentStore.Word w:words) {
            // Pack stores Unicode code-point offsets; Android spans require UTF-16 offsets.
            int start=ayah.arabic.offsetByCodePoints(0,w.start),end=ayah.arabic.offsetByCodePoints(0,w.end);
            if(!ayah.arabic.substring(start,end).equals(w.arabic))throw new IllegalArgumentException("Word offset/source mismatch");
            value.setSpan(new WordSpan(w,start,end),start,end,Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        setText(value,BufferType.SPANNABLE);setMovementMethod(LinkMovementMethod.getInstance());setHighlightColor(Glass.WORD_HIGHLIGHT);
        setContentDescription(ayah.arabic+". Ayah "+ayah.surah+":"+ayah.number);
        setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
    }
    void setWordListeners(Listener tap, Listener hold) {
        wordListener = tap;
        holdListener = hold;
    }
    private final class WordSpan extends ClickableSpan {
        final ContentStore.Word word;
        final int start, end;

        WordSpan(ContentStore.Word word, int start, int end) {
            this.word = word;
            this.start = start;
            this.end = end;
        }

        @Override public void onClick(View widget) { wordListener.onWord(word, QuranText.this); }
        @Override public void updateDrawState(TextPaint paint) {
            boolean matched = start >= linkedStart && end <= linkedEnd;
            paint.setColor(matched ? linkedInk : getCurrentTextColor());
            paint.setUnderlineText(matched);
        }
    }
    private WordSpan spanAt(MotionEvent event){
        Layout layout=getLayout();CharSequence text=getText();
        if(layout==null||!(text instanceof Spanned)||text.length()==0)return null;
        float x=event.getX()-getTotalPaddingLeft()+getScrollX(),y=event.getY()-getTotalPaddingTop()+getScrollY();
        if(x<0||y<0||y>layout.getHeight())return null;
        int line=layout.getLineForVertical((int)y);
        float left=Math.min(layout.getLineLeft(line),layout.getLineRight(line));
        float right=Math.max(layout.getLineLeft(line),layout.getLineRight(line));
        if(x<left||x>right)return null;
        int offset=Math.min(text.length()-1,Math.max(0,layout.getOffsetForHorizontal(line,x)));
        WordSpan[] spans=((Spanned)text).getSpans(offset,offset+1,WordSpan.class);
        return spans.length==0?null:spans[0];
    }
    private void clearPress(){
        removeCallbacks(longPress);
        CharSequence value=getText();if(pressedHighlight!=null&&value instanceof Spannable)((Spannable)value).removeSpan(pressedHighlight);
        pressedHighlight=null;pressedSpan=null;setPressed(false);invalidate();
    }
    private void showPress(WordSpan span){
        CharSequence value=getText();if(span==null||!(value instanceof Spannable))return;
        Spannable text=(Spannable)value;int start=text.getSpanStart(span),end=text.getSpanEnd(span);
        if(start<0||end<=start)return;
        if(pressedHighlight!=null)text.removeSpan(pressedHighlight);
        pressedHighlight=new BackgroundColorSpan(Glass.WORD_HIGHLIGHT);
        text.setSpan(pressedHighlight,start,end,Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);invalidate();
    }
    @Override public boolean onTouchEvent(MotionEvent event){
        switch(event.getActionMasked()){
            case MotionEvent.ACTION_DOWN:
                removeCallbacks(longPress);longPressTriggered=false;
                pressedSpan=spanAt(event);downX=event.getX();downY=event.getY();
                if(pressedSpan==null)return false;
                setPressed(true);showPress(pressedSpan);postDelayed(longPress,ViewConfiguration.getLongPressTimeout());return true;
            case MotionEvent.ACTION_MOVE:
                if(pressedSpan==null)return longPressTriggered;
                if(Math.abs(event.getX()-downX)>touchSlop||Math.abs(event.getY()-downY)>touchSlop){
                    clearPress();
                    ViewParent parent=getParent();if(parent!=null)parent.requestDisallowInterceptTouchEvent(false);
                }
                return true;
            case MotionEvent.ACTION_UP:
                boolean held=longPressTriggered;
                WordSpan tapped=held?null:pressedSpan;
                boolean within=tapped!=null&&Math.abs(event.getX()-downX)<=touchSlop&&Math.abs(event.getY()-downY)<=touchSlop;
                WordSpan released=within?spanAt(event):null;clearPress();longPressTriggered=false;
                if(held)return true;
                if(tapped!=null&&tapped==released){performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);tapped.onClick(this);performClick();}
                return tapped!=null;
            case MotionEvent.ACTION_CANCEL:
                boolean hadPress=pressedSpan!=null||longPressTriggered;clearPress();longPressTriggered=false;return hadPress;
            default:
                return pressedSpan!=null||longPressTriggered;
        }
    }
    @Override public boolean performClick(){super.performClick();return true;}
    void select(ContentStore.Word word) {
        linkedStart=linkedEnd=-1;
        closeMeaningFlip();
        Spannable value=(Spannable)getText();if(selected!=null)value.removeSpan(selected);selected=null;
        Selection.removeSelection(value);
        setWordHighlighted(word!=null);
        if(word!=null){selected=new BackgroundColorSpan(Glass.WORD_HIGHLIGHT);value.setSpan(selected,
            source.offsetByCodePoints(0,word.start),source.offsetByCodePoints(0,word.end),Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);}
    }
    void selectAligned(int phraseStart, int phraseEnd, int wordStart, int wordEnd, int background, int ink) {
        select(null);
        linkedStart = source.offsetByCodePoints(0, wordStart);
        linkedEnd = source.offsetByCodePoints(0, wordEnd);
        linkedInk = ink;
        selected = new BackgroundColorSpan(background);
        ((Spannable) getText()).setSpan(selected, source.offsetByCodePoints(0, phraseStart),
                source.offsetByCodePoints(0, phraseEnd), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        setWordHighlighted(true);
    }

    boolean isMeaningFlipped() { return flipText != null; }

    void flipMeaning(ContentStore.Word word, String meaning, int background, int ink) {
        Layout layout = getLayout();
        if (layout == null) return;
        int start = source.offsetByCodePoints(0, word.start);
        int end = source.offsetByCodePoints(0, word.end);
        if (layout.getLineForOffset(start) != layout.getLineForOffset(end - 1)) return;
        flipPath.reset();
        layout.getSelectionPath(start, end, flipPath);
        flipPath.computeBounds(flipBounds, true);
        flipBounds.offset(getTotalPaddingLeft(), getTotalPaddingTop());
        int inset = Glass.dp(getContext(), 2);
        int width = (int) flipBounds.width() - 2 * inset;
        if (width < Glass.dp(getContext(), 22)) return;
        flipMask = background;
        flipBackground = Appearance.mix(background, ink, .15f);
        TextPaint paint = new TextPaint(Paint.ANTI_ALIAS_FLAG);
        paint.setColor(Appearance.readable(ink, flipBackground));
        paint.setTextLocale(java.util.Locale.forLanguageTag("hi-IN"));
        String[] units = meaning.split("\\s+");
        for (int size = 17; size >= 12; size--) {
            paint.setTextSize(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, size, getResources().getDisplayMetrics()));
            paint.setTextScaleX(1f);
            float widest = 1f;
            for (String unit : units) widest = Math.max(widest, paint.measureText(unit));
            float scale = Math.min(1f, (width - 1f) / widest);
            if (scale < .84f) continue;
            paint.setTextScaleX(scale);
            StaticLayout candidate = StaticLayout.Builder.obtain(meaning, 0, meaning.length(), paint, width)
                    .setAlignment(Layout.Alignment.ALIGN_CENTER)
                    .setTextDirection(TextDirectionHeuristics.LTR).setIncludePad(true).build();
            if (candidate.getLineCount() <= 2 && candidate.getHeight() <= flipBounds.height() - 2 * inset) {
                flipText = candidate;
                break;
            }
        }
        if (flipText == null) return;
        removeCallbacks(closeFlip);
        AccessibilityManager accessibility = getContext().getSystemService(AccessibilityManager.class);
        int duration = 3200;
        if (android.os.Build.VERSION.SDK_INT >= 29 && accessibility != null) {
            duration = accessibility.getRecommendedTimeoutMillis(duration, AccessibilityManager.FLAG_CONTENT_TEXT);
        }
        postDelayed(closeFlip, duration);
        announceForAccessibility(meaning);
        invalidate();
    }

    private void closeMeaningFlip() {
        removeCallbacks(closeFlip);
        if (flipText != null) {
            flipText = null;
            invalidate();
        }
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        if (flipText == null) return;
        int saved = canvas.save();
        canvas.clipRect(flipBounds);
        flipPanel.setColor(flipMask);
        canvas.drawRect(flipBounds, flipPanel);
        flipPanel.setColor(flipBackground);
        float radius = Glass.dp(getContext(), 6);
        float halfHeight = flipText.getHeight() / 2f + radius;
        canvas.drawRoundRect(flipBounds.left, flipBounds.centerY() - halfHeight,
                flipBounds.right, flipBounds.centerY() + halfHeight, radius, radius, flipPanel);
        canvas.translate(flipBounds.centerX() - flipText.getWidth() / 2f, flipBounds.centerY() - flipText.getHeight() / 2f);
        flipText.draw(canvas);
        canvas.restoreToCount(saved);
    }

    @Override protected void onDetachedFromWindow() {
        closeMeaningFlip();
        clearPress();
        super.onDetachedFromWindow();
    }

    /** Full tapped line bounds in window coordinates; no glyph layout or scroll changes. */
    Rect wordLines(ContentStore.Word word) {
        Layout layout=getLayout();if(layout==null)return null;int[] at=new int[2];getLocationInWindow(at);
        int start=source.offsetByCodePoints(0,word.start),end=source.offsetByCodePoints(0,word.end);
        return new Rect(at[0],at[1]+getTotalPaddingTop()+layout.getLineTop(layout.getLineForOffset(start))-getScrollY(),
            at[0]+getWidth(),at[1]+getTotalPaddingTop()+layout.getLineBottom(layout.getLineForOffset(Math.max(start,end-1)))-getScrollY());
    }
}

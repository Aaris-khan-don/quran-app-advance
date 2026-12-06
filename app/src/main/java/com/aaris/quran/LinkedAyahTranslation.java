package com.aaris.quran;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.text.BidiFormatter;
import android.text.Layout;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.method.LinkMovementMethod;
import android.text.style.ClickableSpan;
import android.text.style.ForegroundColorSpan;
import android.text.style.RelativeSizeSpan;
import android.text.style.StyleSpan;
import android.view.Gravity;
import android.view.GestureDetector;
import android.view.MotionEvent;
import android.view.View;
import android.view.accessibility.AccessibilityManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.HashMap;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;

/** One explanation and one selection shared by both scripts in the same ayah. */
final class LinkedAyahTranslation extends LinearLayout {
    interface Selection {
        void choose(LinkedAyahTranslation owner, ContentStore.Word word, boolean fromArabic, boolean hold);
    }

    /** The detail sheet keeps the exact selection scope, including every phrase member. */
    static final class DetailsSelection {
        final List<ContentStore.Word> words;
        final String contextMeaning, teacherNote;

        DetailsSelection(List<ContentStore.Word> words, String contextMeaning, String teacherNote) {
            this.words = Collections.unmodifiableList(new ArrayList<>(words));
            this.contextMeaning = contextMeaning;
            this.teacherNote = teacherNote;
        }

        static DetailsSelection single(ContentStore.Word word) {
            return new DetailsSelection(Collections.singletonList(word), "", "");
        }
    }

    private static final int HIGHLIGHT_MILLIS = 3200;
    private final QuranText arabic;
    private final Appearance appearance;
    private final TextView translation, gloss, note, details;
    private final LinearLayout explanation;
    private final int clauseColor, wordColor, translationColor;
    private final Map<String, Target> targets = new HashMap<>();
    private final List<Passage> passages;
    private final Selection selection;
    private final Runnable endSelection = this::clearSelection;
    private Target selected;
    private ContentStore.Word selectedWord;
    private final RoundedTextHighlight highlight;
    private boolean pinned;
    private boolean selectedFromArabic;
    private boolean hindiHeld;

    private static final class Passage {
        final ReadingAlignment.Clause clause;
        final List<ContentStore.Word> words;
        final boolean opening;
        final int first, last;

        Passage(ReadingAlignment.Clause clause, List<ContentStore.Word> words, boolean opening) {
            this.clause = clause;
            this.words = words;
            this.opening = opening;
            first = clause.links.get(0).firstWord;
            last = clause.links.get(clause.links.size() - 1).lastWord;
        }

        ContentStore.Word wordAt(int position) { return words.get(position - 1); }
    }

    private static final class Target {
        final Passage passage;
        final ReadingAlignment.Link link;

        Target(Passage passage, ReadingAlignment.Link link) {
            this.passage = passage;
            this.link = link;
        }
    }

    static LinkedAyahTranslation create(Context context, QuranText arabic, List<ContentStore.Word> words,
                                       List<ReadingAlignment.Clause> clauses, List<ReadingAlignment.Clause> opening,
                                       Appearance appearance,
                                       boolean highContrast, Selection selection, Consumer<DetailsSelection> openDetails) {
        List<ContentStore.Word> body = new ArrayList<>();
        List<ContentStore.Word> prefix = new ArrayList<>();
        for (ContentStore.Word word : words) {
            if (word.id.contains(":W:") && word.position > 0) body.add(word);
            else if (word.id.contains(":B:")) prefix.add(word);
        }
        if (clauses.isEmpty() || body.isEmpty()) return null;
        List<ReadingAlignment.Link> lastClause = clauses.get(clauses.size() - 1).links;
        if (lastClause.get(lastClause.size() - 1).lastWord != body.size()) return null;
        for (int i = 0; i < body.size(); i++) if (body.get(i).position != i + 1) return null;
        List<Passage> passages = new ArrayList<>();
        // The unnumbered opening reuses Al-Fatihah 1:1 with its own word IDs and offsets.
        if (!opening.isEmpty() && !prefix.isEmpty()) {
            List<ReadingAlignment.Link> lastOpening = opening.get(opening.size() - 1).links;
            if (lastOpening.get(lastOpening.size() - 1).lastWord == prefix.size()) {
                for (ReadingAlignment.Clause clause : opening) passages.add(new Passage(clause, prefix, true));
            }
        }
        for (ReadingAlignment.Clause clause : clauses) passages.add(new Passage(clause, body, false));
        return new LinkedAyahTranslation(context, arabic, passages, appearance, highContrast, selection, openDetails);
    }

    private LinkedAyahTranslation(Context context, QuranText arabic, List<Passage> passages, Appearance appearance,
                                  boolean highContrast, Selection selection, Consumer<DetailsSelection> openDetails) {
        super(context);
        this.arabic = arabic;
        this.passages = passages;
        this.appearance = appearance;
        this.selection = selection;
        setOrientation(VERTICAL);
        setLayoutDirection(LAYOUT_DIRECTION_LTR);
        highlight = new RoundedTextHighlight(context);
        int surface = appearance.effectiveSurface();
        clauseColor = Appearance.mix(surface, appearance.accent, highContrast ? .22f : .10f);
        wordColor = Appearance.readableAcross(appearance.accent, surface, clauseColor);
        translationColor = Appearance.readableAcross(appearance.translationInk(), surface, clauseColor);
        translation = new TextView(context) {
            @Override protected void onDraw(Canvas canvas) {
                Target active = selected;
                if (active != null && getText() instanceof Spanned) {
                    Spanned hindi = (Spanned) getText();
                    for (HindiSpan span : hindi.getSpans(0, hindi.length(), HindiSpan.class)) {
                        if (span.owners.contains(active)) {
                            highlight.draw(canvas, this, hindi.getSpanStart(span), hindi.getSpanEnd(span), clauseColor);
                        }
                    }
                }
                super.onDraw(canvas);
            }
        };
        styleText(translation, appearance.translationSize, translationColor);
        translation.setPadding(Glass.dp(context, 3), 0, Glass.dp(context, 3), 0);
        translation.setLineSpacing(Glass.dp(context, 4), 1.12f);
        translation.setHyphenationFrequency(Layout.HYPHENATION_FREQUENCY_NONE);
        translation.setHighlightColor(0x00000000);
        translation.setMovementMethod(LinkMovementMethod.getInstance());
        for (Passage passage : passages) {
            for (ReadingAlignment.Link link : passage.clause.links) {
                Target target = new Target(passage, link);
                for (int word = link.firstWord; word <= link.lastWord; word++) {
                    targets.put(passage.wordAt(word).id, target);
                }
            }
        }
        renderTranslation(false);
        if (arabic.useHindiWordTouches) installHindiWordTouches(context);
        else installHindiHold(context);
        addView(translation, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        explanation = new LinearLayout(context);
        explanation.setOrientation(VERTICAL);
        GradientDrawable background = new GradientDrawable();
        background.setCornerRadius(Glass.dp(context, Math.min(appearance.corners, 16)));
        background.setColor(clauseColor);
        background.setStroke(Glass.dp(context, 1), Appearance.mix(surface, appearance.accent, .22f));
        explanation.setBackground(background);
        LayoutParams explanationSize = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        explanationSize.topMargin = Glass.dp(context, 9);
        addView(explanation, explanationSize);

        LinearLayout summary = new LinearLayout(context);
        summary.setGravity(Gravity.CENTER_VERTICAL);
        explanation.addView(summary, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        gloss = text(Math.max(15, appearance.translationSize - 1), translationColor);
        gloss.setPadding(Glass.dp(context, 12), Glass.dp(context, 5), 0, Glass.dp(context, 5));
        gloss.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        summary.addView(gloss, new LayoutParams(0, LayoutParams.WRAP_CONTENT, 1));
        String clearLabel = "Clear word highlight";
        FrameLayout clear = new FrameLayout(context);
        clear.setContentDescription(clearLabel);
        clear.setTooltipText(clearLabel);
        clear.setFocusable(true);
        clear.setBackground(Glass.roundedTouch(context, Color.TRANSPARENT, Color.TRANSPARENT, 12));
        Glass.Icon close = new Glass.Icon(context, "close");
        close.color = wordColor;
        int glyph = Glass.dp(context, 19);
        clear.addView(close, new FrameLayout.LayoutParams(glyph, glyph, Gravity.CENTER));
        clear.setOnClickListener(view -> clearSelection());
        summary.addView(clear, new LayoutParams(Glass.dp(context, 48), Glass.dp(context, 48)));

        note = text(Math.max(14, appearance.translationSize - 2), translationColor);
        note.setPadding(Glass.dp(context, 12), 0, Glass.dp(context, 12), 0);
        note.setLineSpacing(Glass.dp(context, 2), 1.08f);
        explanation.addView(note);
        details = text(14, wordColor);
        details.setText("और समझें");
        details.setPadding(Glass.dp(context, 12), 0, Glass.dp(context, 12), 0);
        details.setMinHeight(Glass.dp(context, 48));
        details.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
        details.setFocusable(true);
        details.setOnClickListener(view -> {
            DetailsSelection value = detailsSelection();
            if (value != null) openDetails.accept(value);
        });
        explanation.addView(details);
        explanation.setVisibility(GONE);

        arabic.setWordListeners((word, view) -> {
            if (!targets.containsKey(word.id)) { clearSelection(); openDetails.accept(DetailsSelection.single(word)); }
            else selection.choose(this, word, true, false);
        }, (word, view) -> {
            if (!targets.containsKey(word.id)) { clearSelection(); openDetails.accept(DetailsSelection.single(word)); }
            else selection.choose(this, word, true, true);
        });
    }

    private TextView text(float size, int color) {
        TextView text = new TextView(getContext());
        styleText(text, size, color);
        return text;
    }
    private static void styleText(TextView text, float size, int color) {
        text.setTextSize(size);
        text.setTextColor(color);
        text.setTextLocale(Locale.forLanguageTag("hi-IN"));
        text.setTextDirection(TEXT_DIRECTION_LTR);
        text.setGravity(Gravity.START);
    }
    private void showGloss(Target target, ContentStore.Word word, boolean fromArabic) {
        ReadingAlignment.WordMeaning specific = fromArabic ? target.passage.clause.wordMeanings.get(word.position) : null;
        int first = specific == null ? target.link.firstWord : word.position;
        int last = specific == null ? target.link.lastWord : word.position;
        StringBuilder phrase = new StringBuilder();
        for (int position = first; position <= last; position++) {
            if (phrase.length() > 0) phrase.append(' ');
            phrase.append(target.passage.wordAt(position).arabic);
        }
        SpannableStringBuilder text = new SpannableStringBuilder(BidiFormatter.getInstance(false).unicodeWrap(phrase.toString()));
        int arabicEnd = text.length();
        text.setSpan(new ForegroundColorSpan(wordColor), 0, arabicEnd, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        text.setSpan(new RelativeSizeSpan(1.22f), 0, arabicEnd, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        String meaning = specific == null || specific.contextMeaning.isEmpty() ? target.link.gloss : specific.contextMeaning;
        text.append("  ·  ").append(meaning);
        gloss.setText(text);
    }
    private final class HindiSpan extends ClickableSpan {
        final Target target;
        final List<Target> owners;
        HindiSpan(Target target, List<Target> owners) {
            this.target = target;
            this.owners = owners;
        }
        @Override public void onClick(View widget) {
            selection.choose(LinkedAyahTranslation.this, target.passage.wordAt(target.link.firstWord), false, false);
        }
        @Override public void updateDrawState(TextPaint paint) {
            boolean active = owners.contains(selected);
            paint.setColor(active ? wordColor : translationColor);
            paint.setUnderlineText(active);
        }
    }

    private void renderTranslation(boolean expanded) {
        SpannableStringBuilder hindi = new SpannableStringBuilder();
        boolean afterOpening = false;
        for (Passage passage : passages) {
            if (hindi.length() > 0) hindi.append(expanded || (afterOpening && !passage.opening) ? "\n\n" : " ");
            afterOpening = passage.opening;
            int clauseStart = hindi.length();
            for (ReadingAlignment.Segment segment : passage.clause.hindi) {
                int start = hindi.length();
                hindi.append(segment.text);
                if (segment.link == null) continue;
                while (start < hindi.length() && Character.isWhitespace(hindi.charAt(start))) start++;
                if (start < hindi.length()) {
                    List<Target> owners = new ArrayList<>();
                    for (ReadingAlignment.Link owner : segment.owners) {
                        owners.add(targets.get(passage.wordAt(owner.firstWord).id));
                    }
                    // A shared Hindi fragment keeps its original reverse-tap target.
                    hindi.setSpan(new HindiSpan(targets.get(passage.wordAt(segment.link.firstWord).id), owners),
                            start, hindi.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }
            }
            String connector = passage.clause.connector;
            if (expanded && connector != null && !connector.isEmpty()
                    && hindi.subSequence(clauseStart, hindi.length()).toString().startsWith(connector)) {
                hindi.setSpan(new StyleSpan(Typeface.BOLD), clauseStart,
                        clauseStart + connector.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
        }
        translation.setText(hindi, TextView.BufferType.SPANNABLE);
    }

    private HindiSpan hindiSpanAt(MotionEvent event, RectF bounds) {
        Layout layout = translation.getLayout();
        if (layout == null || !(translation.getText() instanceof Spanned)) return null;
        Spanned text = (Spanned) translation.getText();
        float x = event.getX() - translation.getTotalPaddingLeft() + translation.getScrollX();
        float y = event.getY() - translation.getTotalPaddingTop() + translation.getScrollY();
        if (y < 0 || y >= layout.getHeight()) return null;
        int line = layout.getLineForVertical((int) y);
        int start = layout.getLineStart(line), end = layout.getLineVisibleEnd(line);
        for (HindiSpan span : text.getSpans(start, end, HindiSpan.class)) {
            int from = Math.max(start, text.getSpanStart(span));
            int to = Math.min(end, text.getSpanEnd(span));
            while (from < to && Character.isWhitespace(text.charAt(from))) from++;
            while (from < to && Character.isWhitespace(text.charAt(to - 1))) to--;
            if (from < to && highlight.boundsForLine(layout, from, to, line, bounds)
                    && bounds.contains(x, y)) return span;
        }
        return null;
    }

    @android.annotation.SuppressLint("ClickableViewAccessibility")
    private void installHindiWordTouches(Context context) {
        GestureDetector gestures = new GestureDetector(context, new GestureDetector.SimpleOnGestureListener() {
            private final RectF bounds = new RectF();
            private HindiSpan pressed;

            @Override public boolean onDown(MotionEvent event) {
                pressed = hindiSpanAt(event, bounds);
                return true;
            }
            @Override public boolean onSingleTapUp(MotionEvent event) {
                if (pressed != null && pressed == hindiSpanAt(event, bounds)) pressed.onClick(translation);
                return true;
            }
            @Override public void onLongPress(MotionEvent event) {
                if (pressed == null || pressed != hindiSpanAt(event, bounds)) return;
                translation.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS);
                Target target = pressed.target;
                selection.choose(LinkedAyahTranslation.this, target.passage.wordAt(target.link.firstWord), false, true);
            }
        });
        translation.setOnTouchListener((view, event) -> {
            gestures.onTouchEvent(event);
            return true;
        });
    }

    @android.annotation.SuppressLint("ClickableViewAccessibility")
    private void installHindiHold(Context context) {
        GestureDetector gestures = new GestureDetector(context, new GestureDetector.SimpleOnGestureListener() {
            @Override public boolean onDown(MotionEvent event) { return true; }
            @Override public void onLongPress(MotionEvent event) {
                int offset = translation.getOffsetForPosition(event.getX(), event.getY());
                if (!(translation.getText() instanceof Spanned) || offset < 0) return;
                HindiSpan[] spans = ((Spanned) translation.getText()).getSpans(offset, offset, HindiSpan.class);
                if (spans.length == 0) return;
                hindiHeld = true;
                translation.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS);
                Target target = spans[0].target;
                selection.choose(LinkedAyahTranslation.this, target.passage.wordAt(target.link.firstWord), false, true);
            }
        });
        translation.setOnTouchListener((view, event) -> {
            if (event.getActionMasked() == MotionEvent.ACTION_DOWN) hindiHeld = false;
            gestures.onTouchEvent(event);
            if (hindiHeld) {
                if (event.getActionMasked() == MotionEvent.ACTION_UP || event.getActionMasked() == MotionEvent.ACTION_CANCEL) hindiHeld = false;
                return true;
            }
            return false;
        });
    }

    boolean select(ContentStore.Word word, boolean fromArabic, boolean hold) {
        Target next = targets.get(word.id);
        if (next == null) return false;
        removeCallbacks(endSelection);
        Passage passage = next.passage;
        ReadingAlignment.WordMeaning specific = fromArabic ? passage.clause.wordMeanings.get(word.position) : null;
        ContentStore.Word first = specific == null ? passage.wordAt(next.link.firstWord) : word;
        ContentStore.Word last = specific == null ? passage.wordAt(next.link.lastWord) : word;
        String selectedMeaning = specific == null || specific.contextMeaning.isEmpty() ? next.link.gloss : specific.contextMeaning;
        boolean sameWord = selectedWord != null && selectedWord.id.equals(word.id) && selectedFromArabic == fromArabic;
        if (sameWord && !hold) {
            if (!fromArabic || arabic.isMeaningFlipped()) {
                clearSelection();
                return false;
            }
            arabic.flipAlignedMeaning(first.start, last.end, selectedMeaning, clauseColor, wordColor);
            if (!pinned) scheduleClear();
            return false;
        }
        boolean firstSelection = selected == null;
        pinned = hold || pinned;
        selected = next;
        selectedWord = word;
        selectedFromArabic = fromArabic;
        if (firstSelection) renderTranslation(true);
        translation.invalidate();
        arabic.selectAligned(passage.wordAt(passage.first).start, passage.wordAt(passage.last).end,
                first.start, last.end, clauseColor, wordColor);
        showGloss(next, word, fromArabic);
        note.setText(learningNote(next, word, fromArabic));
        note.setVisibility(VISIBLE);
        details.setVisibility(pinned ? VISIBLE : GONE);
        explanation.setVisibility(VISIBLE);
        if (firstSelection && !appearance.reducedEffects && ValueAnimator.areAnimatorsEnabled()) {
            explanation.setAlpha(0f);
            explanation.animate().alpha(1f).setDuration(145).start();
        }
        translation.announceForAccessibility(selectedMeaning);
        if (!pinned) scheduleClear();
        return !sameWord || hold;
    }

    private String learningNote(Target target, ContentStore.Word word, boolean fromArabic) {
        ReadingAlignment.Link link = target.link;
        ReadingAlignment.Clause clause = target.passage.clause;
        String result = link.teacherNote.isEmpty() ? clause.note : link.teacherNote;
        String context = link.gloss;
        String base = link.firstWord == link.lastWord ? link.baseMeaning : "";
        ReadingAlignment.WordMeaning specific = fromArabic ? clause.wordMeanings.get(word.position) : null;
        if (specific != null) {
            if (!specific.teacherNote.isEmpty() && !specific.teacherNote.equals(result)) {
                result = specific.teacherNote.contains(result)
                        ? specific.teacherNote : specific.teacherNote + "\n" + result;
            }
            if (!specific.contextMeaning.isEmpty() && !specific.contextMeaning.equals(context)) {
                context = specific.contextMeaning;
                result = "इस शब्द का संदर्भ में अर्थ है " + context + "।\n" + result;
            }
            base = specific.baseMeaning;
        }
        if (!base.isEmpty() && !base.equals(context)) result = "आम अर्थ: " + base + "\n" + result;
        return result;
    }

    private void scheduleClear() {
        AccessibilityManager accessibility = getContext().getSystemService(AccessibilityManager.class);
        int duration = HIGHLIGHT_MILLIS;
        if (android.os.Build.VERSION.SDK_INT >= 29 && accessibility != null) {
            duration = accessibility.getRecommendedTimeoutMillis(duration, AccessibilityManager.FLAG_CONTENT_TEXT);
        }
        postDelayed(endSelection, duration);
    }

    boolean hasSelection() { return selected != null; }

    DetailsSelection detailsSelection() {
        if (selected == null || selectedWord == null) return null;
        if (selectedFromArabic || selected.link.firstWord == selected.link.lastWord) {
            return DetailsSelection.single(selectedWord);
        }
        List<ContentStore.Word> members = new ArrayList<>();
        for (int position = selected.link.firstWord; position <= selected.link.lastWord; position++) {
            members.add(selected.passage.wordAt(position));
        }
        String groupNote = selected.link.teacherNote.isEmpty() ? selected.passage.clause.note : selected.link.teacherNote;
        return new DetailsSelection(members, selected.link.gloss, groupNote);
    }

    void clearSelection() {
        removeCallbacks(endSelection);
        if (selected == null) return;
        selected = null;
        selectedWord = null;
        pinned = false;
        renderTranslation(false);
        translation.invalidate();
        arabic.select(null);
        explanation.animate().cancel();
        explanation.setAlpha(1);
        explanation.setVisibility(GONE);
    }

    @Override protected void onDetachedFromWindow() {
        clearSelection();
        super.onDetachedFromWindow();
    }
}

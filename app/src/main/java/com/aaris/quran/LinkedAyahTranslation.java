package com.aaris.quran;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.text.Layout;
import android.text.Spannable;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.method.LinkMovementMethod;
import android.text.style.BackgroundColorSpan;
import android.text.style.ClickableSpan;
import android.view.Gravity;
import android.view.View;
import android.view.accessibility.AccessibilityManager;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;

/** One explanation and one selection shared by both scripts in the same ayah. */
final class LinkedAyahTranslation extends LinearLayout {
    interface Selection {
        void choose(LinkedAyahTranslation owner, ContentStore.Word word, boolean fromArabic, boolean hold);
    }

    private static final int HIGHLIGHT_MILLIS = 3200;
    private final QuranText arabic;
    private final List<ContentStore.Word> words;
    private final Appearance appearance;
    private final TextView translation, gloss, note, details;
    private final LinearLayout explanation;
    private final int clauseColor, wordColor, translationColor;
    private final Map<Integer, Target> targets = new HashMap<>();
    private final Runnable endSelection = this::clearSelection;
    private Target selected;
    private ContentStore.Word selectedWord;
    private BackgroundColorSpan hindiHighlight;
    private boolean pinned;

    private static final class Passage {
        final ReadingAlignment.Clause clause;
        final int first, last;
        int textStart, textEnd;

        Passage(ReadingAlignment.Clause clause) {
            this.clause = clause;
            first = clause.links.get(0).firstWord;
            last = clause.links.get(clause.links.size() - 1).lastWord;
        }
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
                                       List<ReadingAlignment.Clause> clauses, Appearance appearance,
                                       boolean highContrast, Selection selection, Consumer<ContentStore.Word> openDetails) {
        if (clauses.isEmpty() || words.isEmpty()) return null;
        List<ReadingAlignment.Link> lastClause = clauses.get(clauses.size() - 1).links;
        if (lastClause.get(lastClause.size() - 1).lastWord != words.size()) return null;
        for (int i = 0; i < words.size(); i++) if (words.get(i).position != i + 1) return null;
        return new LinkedAyahTranslation(context, arabic, words, clauses, appearance, highContrast, selection, openDetails);
    }

    private LinkedAyahTranslation(Context context, QuranText arabic, List<ContentStore.Word> words,
                                  List<ReadingAlignment.Clause> clauses, Appearance appearance,
                                  boolean highContrast, Selection selection, Consumer<ContentStore.Word> openDetails) {
        super(context);
        this.arabic = arabic;
        this.words = words;
        this.appearance = appearance;
        setOrientation(VERTICAL);
        setLayoutDirection(LAYOUT_DIRECTION_LTR);
        int surface = appearance.effectiveSurface();
        clauseColor = Appearance.mix(surface, appearance.accent, highContrast ? .22f : .075f);
        wordColor = Appearance.readableAcross(appearance.accent, surface, clauseColor);
        translationColor = Appearance.readableAcross(appearance.translationInk(), surface, clauseColor);
        translation = text(appearance.translationSize, translationColor);
        translation.setLineSpacing(Glass.dp(context, 4), 1.12f);
        translation.setHyphenationFrequency(Layout.HYPHENATION_FREQUENCY_NONE);
        translation.setHighlightColor(0x00000000);
        translation.setMovementMethod(LinkMovementMethod.getInstance());
        SpannableStringBuilder hindi = new SpannableStringBuilder();
        for (ReadingAlignment.Clause clause : clauses) {
            if (hindi.length() > 0) hindi.append(' ');
            Passage passage = new Passage(clause);
            passage.textStart = hindi.length();
            for (ReadingAlignment.Link link : clause.links) {
                Target target = new Target(passage, link);
                for (int word = link.firstWord; word <= link.lastWord; word++) targets.put(word, target);
            }
            for (ReadingAlignment.Segment segment : clause.hindi) {
                int start = hindi.length();
                hindi.append(segment.text);
                if (segment.link == null) continue;
                while (start < hindi.length() && Character.isWhitespace(hindi.charAt(start))) start++;
                if (start == hindi.length()) continue;
                Target target = targets.get(segment.link.firstWord);
                hindi.setSpan(new ClickableSpan() {
                    @Override public void onClick(View widget) {
                        selection.choose(LinkedAyahTranslation.this, wordAt(target.link.firstWord), false, false);
                    }
                    @Override public void updateDrawState(TextPaint paint) {
                        paint.setColor(selected == target ? wordColor : translationColor);
                        paint.setUnderlineText(selected == target);
                    }
                }, start, hindi.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            passage.textEnd = hindi.length();
        }
        translation.setText(hindi, TextView.BufferType.SPANNABLE);
        addView(translation, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        explanation = new LinearLayout(context);
        explanation.setOrientation(VERTICAL);
        explanation.setPadding(Glass.dp(context, 12), Glass.dp(context, 8), Glass.dp(context, 12), Glass.dp(context, 8));
        GradientDrawable background = new GradientDrawable();
        background.setCornerRadius(Glass.dp(context, 12));
        background.setColor(clauseColor);
        explanation.setBackground(background);
        LayoutParams explanationSize = new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        explanationSize.topMargin = Glass.dp(context, 9);
        addView(explanation, explanationSize);
        gloss = text(Math.max(15, appearance.translationSize - 1), wordColor);
        gloss.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        explanation.addView(gloss);
        note = text(Math.max(14, appearance.translationSize - 2), translationColor);
        note.setLineSpacing(Glass.dp(context, 2), 1.08f);
        explanation.addView(note);
        details = text(14, wordColor);
        details.setText("और समझें");
        details.setMinHeight(Glass.dp(context, 48));
        details.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
        details.setFocusable(true);
        details.setOnClickListener(view -> { if (selectedWord != null) openDetails.accept(selectedWord); });
        explanation.addView(details);
        explanation.setVisibility(GONE);

        arabic.setWordListeners((word, view) -> selection.choose(this, word, true, false),
                (word, view) -> selection.choose(this, word, true, true));
    }

    private TextView text(float size, int color) {
        TextView text = new TextView(getContext());
        text.setTextSize(size);
        text.setTextColor(color);
        text.setTextLocale(Locale.forLanguageTag("hi-IN"));
        text.setTextDirection(TEXT_DIRECTION_LTR);
        text.setGravity(Gravity.START);
        return text;
    }

    private ContentStore.Word wordAt(int position) { return words.get(position - 1); }

    boolean select(ContentStore.Word word, boolean fromArabic, boolean hold) {
        Target next = targets.get(word.position);
        if (next == null) return false;
        removeCallbacks(endSelection);
        boolean sameWord = selectedWord != null && selectedWord.id.equals(word.id);
        if (sameWord && !hold) {
            if (!fromArabic || arabic.isMeaningFlipped()) {
                clearSelection();
                return false;
            }
            arabic.flipMeaning(word, next.link.gloss, clauseColor, wordColor);
            if (!pinned) scheduleClear();
            return false;
        }
        boolean firstSelection = selected == null;
        pinned = hold || pinned;
        selected = next;
        selectedWord = word;
        Passage passage = next.passage;
        Spannable text = (Spannable) translation.getText();
        if (hindiHighlight != null) text.removeSpan(hindiHighlight);
        hindiHighlight = new BackgroundColorSpan(clauseColor);
        text.setSpan(hindiHighlight, passage.textStart, passage.textEnd, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        translation.invalidate();
        arabic.selectAligned(wordAt(passage.first).start, wordAt(passage.last).end,
                wordAt(next.link.firstWord).start, wordAt(next.link.lastWord).end, clauseColor, wordColor);
        gloss.setText(next.link.gloss);
        note.setText(passage.clause.note);
        note.setVisibility(pinned ? VISIBLE : GONE);
        details.setVisibility(pinned ? VISIBLE : GONE);
        explanation.setVisibility(VISIBLE);
        if (firstSelection && !appearance.reducedEffects && ValueAnimator.areAnimatorsEnabled()) {
            explanation.setAlpha(0f);
            explanation.animate().alpha(1f).setDuration(145).start();
        }
        translation.announceForAccessibility(next.link.gloss);
        if (!pinned) scheduleClear();
        return !sameWord || hold;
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

    void clearSelection() {
        removeCallbacks(endSelection);
        if (selected == null) return;
        selected = null;
        selectedWord = null;
        pinned = false;
        ((Spannable) translation.getText()).removeSpan(hindiHighlight);
        hindiHighlight = null;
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

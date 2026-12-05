package com.aaris.quran;

import static android.view.View.MeasureSpec;
import static org.junit.Assert.*;

import android.content.Context;
import android.database.MatrixCursor;
import android.graphics.Typeface;
import android.graphics.RectF;
import android.os.SystemClock;
import android.text.Layout;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.style.ClickableSpan;
import android.view.MotionEvent;
import android.view.View;
import android.widget.TextView;
import java.io.IOException;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Comparator;
import java.util.Set;
import java.util.HashSet;
import java.util.function.Consumer;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
import java.util.concurrent.atomic.AtomicReference;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.Test;
import org.json.JSONObject;
import org.json.JSONArray;
import org.json.JSONException;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;
import com.aaris.quran.core.Ayah;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35, manifest = Config.NONE)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class ReaderHitTest {
    private static final Path REPO = repositoryPath();
    private static final String SCOPE = System.getProperty("aaris.scope", "1-10");
    private static boolean isSecondBatch() {
        if (!SCOPE.equals("1-10") && !SCOPE.equals("11-20")) {
            throw new IllegalArgumentException("aaris.scope must be 1-10 or 11-20");
        }
        return SCOPE.equals("11-20");
    }
    private static Path repositoryPath() {
        String value = System.getProperty("aaris.repo");
        if (value == null || value.isBlank()) throw new IllegalStateException("Set -Daaris.repo to the absolute repository checkout path");
        return Path.of(value).toAbsolutePath().normalize();
    }
    private static final String[] WORD_COLUMNS = {"id", "ayah_id", "position", "start_cp", "end_cp",
            "arabic", "surface", "en", "hi", "ur", "transliteration", "source", "state"};

    private static Ayah ayah(int surah, int number) throws IOException {
        String reference = surah + "|" + number + "|";
        try (var lines = Files.lines(REPO.resolve("source-vault/tanzil/quran-uthmani.txt"))) {
            String text = lines.filter(line -> line.startsWith(reference)).findFirst().orElseThrow().substring(reference.length());
            return new Ayah(surah, number, text, "", 0);
        }
    }

    private static List<ContentStore.Word> words(Ayah ayah) {
        List<ContentStore.Word> words = new ArrayList<>();
        int prefix = ayah.number == 1 && ayah.surah != 1 && ayah.surah != 9 ? 4 : 0;
        Matcher parts = Pattern.compile("\\S+").matcher(ayah.arabic);
        try (MatrixCursor cursor = new MatrixCursor(WORD_COLUMNS)) {
            while (parts.find()) {
                String word = parts.group();
                if (word.chars().noneMatch(c -> (c >= 0x0621 && c <= 0x064a) || c == 0x0671)) continue;
                int index = words.size() + 1;
                int position = index - prefix;
                String tokenId = position > 0 ? ":W:" + position : ":B:" + index;
                cursor.addRow(new Object[] {ayah.id + tokenId, ayah.id, position,
                        ayah.arabic.codePointCount(0, parts.start()), ayah.arabic.codePointCount(0, parts.end()),
                        word, word, null, null, null, null, null, "UNMAPPED"});
                cursor.moveToLast();
                words.add(new ContentStore.Word(cursor));
            }
        }
        return words;
    }

    private static QuranText reader(Ayah ayah, List<ContentStore.Word> words, QuranText.Listener selection, int width) {
        Context context = RuntimeEnvironment.getApplication();
        Typeface font = Typeface.createFromFile(REPO.resolve("app/src/main/assets/fonts/AmiriQuran.ttf").toFile());
        QuranText text = new QuranText(context, font, ayah, words, 48, selection);
        int widthConstraint = MeasureSpec.makeMeasureSpec(width, MeasureSpec.EXACTLY);
        text.measure(widthConstraint, MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
        text.layout(0, 0, text.getMeasuredWidth(), text.getMeasuredHeight());
        return text;
    }

    private static boolean tap(QuranText view, int line, float textX) {
        Layout layout = view.getLayout();
        float x = textX + view.getTotalPaddingLeft();
        float y = (layout.getLineTop(line) + layout.getLineBottom(line)) / 2f + view.getTotalPaddingTop();
        long time = SystemClock.uptimeMillis();
        MotionEvent down = MotionEvent.obtain(time, time, MotionEvent.ACTION_DOWN, x, y, 0);
        MotionEvent up = MotionEvent.obtain(time, time + 35, MotionEvent.ACTION_UP, x, y, 0);
        try {
            if (!view.onTouchEvent(down)) return false;
            return view.onTouchEvent(up);
        } finally {
            down.recycle();
            up.recycle();
        }
    }

    private static int start(Ayah ayah, ContentStore.Word word) {
        return ayah.arabic.offsetByCodePoints(0, word.start);
    }

    private static int end(Ayah ayah, ContentStore.Word word) {
        return ayah.arabic.offsetByCodePoints(0, word.end);
    }

    private static float wordCenter(Ayah ayah, ContentStore.Word word, Layout layout) {
        return (layout.getPrimaryHorizontal(start(ayah, word)) + layout.getPrimaryHorizontal(end(ayah, word))) / 2f;
    }

    @Test public void finalGlyphOfFirstFatihaWordSelectsTheWordAndWhitespaceDoesNot() throws Exception {
        Ayah ayah = ayah(1, 2);
        List<ContentStore.Word> words = words(ayah);
        AtomicReference<ContentStore.Word> selected = new AtomicReference<>();
        QuranText view = reader(ayah, words, (word, owner) -> selected.set(word), 1100);
        Layout layout = view.getLayout();
        ContentStore.Word first = words.get(0);
        int end = end(ayah, first);
        float endX = layout.getPrimaryHorizontal(end);
        int finalLetter = end - 1;
        while (Character.getType(ayah.arabic.charAt(finalLetter)) == Character.NON_SPACING_MARK) finalLetter--;
        float finalLetterStartX = layout.getPrimaryHorizontal(finalLetter);
        float tapX = endX + (finalLetterStartX - endX) / 4f;
        assertTrue("An RTL glyph has visual width", finalLetterStartX > endX);
        assertEquals("Nearest caret is the following separator", end, layout.getOffsetForHorizontal(0, tapX));
        assertTrue("A touch inside the glyph must be handled", tap(view, 0, tapX));
        assertSame(first, selected.get());
        selected.set(null);
        float nextStart = layout.getPrimaryHorizontal(start(ayah, words.get(1)));
        assertNotEquals("The words are separated by visual whitespace", endX, nextStart, 0.01f);
        assertFalse("Whitespace should not select either word", tap(view, 0, (endX + nextStart) / 2f));
        assertNull(selected.get());
    }

    @Test public void openingBismillahAndAyahBodyKeepTheirExactIdentities() throws Exception {
        Ayah ayah = ayah(2, 1);
        List<ContentStore.Word> words = words(ayah);
        AtomicReference<ContentStore.Word> selected = new AtomicReference<>();
        QuranText view = reader(ayah, words, (word, owner) -> selected.set(word), 1100);
        Layout layout = view.getLayout();
        for (ContentStore.Word expected : words) {
            int line = layout.getLineForOffset(start(ayah, expected));
            selected.set(null);
            assertEquals(expected.id, expected.id.contains(":B:") ? 0 : 1, line);
            assertTrue(expected.id, tap(view, line, wordCenter(ayah, expected, layout)));
            assertSame(expected.id, expected, selected.get());
        }
    }
    private static Context contextWithAssets() throws Exception {
        Context context = RuntimeEnvironment.getApplication();
        Path assets = REPO.resolve("app/src/main/assets");
        Path cached = Files.createTempFile("aaris-easy-hindi-", ".apk");
        try (ZipOutputStream out = new ZipOutputStream(Files.newOutputStream(cached))) {
            List<String> paths = new ArrayList<>(List.of("fatiha-hindi.json", "easy-hindi/manifest.json"));
            for (int surah = 2; surah <= (isSecondBatch() ? 29 : 9); surah++) {
                paths.add(String.format("easy-hindi/%03d.json", surah));
            }
            for (String rel : paths) {
                out.putNextEntry(new ZipEntry("assets/" + rel));
                Files.copy(assets.resolve(rel), out);
                out.closeEntry();
            }
        }
        Method add = android.content.res.AssetManager.class.getDeclaredMethod("addAssetPath", String.class);
        add.setAccessible(true);
        assertTrue((Integer) add.invoke(context.getAssets(), cached.toString()) > 0);
        cached.toFile().deleteOnExit();
        return context;
    }

    private static Object privateField(Object obj, String name) throws Exception {
        Field field = obj.getClass().getDeclaredField(name);
        field.setAccessible(true);
        return field.get(obj);
    }

    private static List<String> selectedHindi(LinkedAyahTranslation linked) throws Exception {
        TextView translated = (TextView) privateField(linked, "translation");
        Spanned text = (Spanned) translated.getText();
        ClickableSpan[] spans = text.getSpans(0, text.length(), ClickableSpan.class);
        List<ClickableSpan> ordered = new ArrayList<>(List.of(spans));
        ordered.sort(Comparator.comparingInt(text::getSpanStart));
        List<String> selected = new ArrayList<>();
        for (ClickableSpan span : ordered) {
            TextPaint paint = new TextPaint();
            span.updateDrawState(paint);
            if (paint.isUnderlineText()) {
                selected.add(text.subSequence(text.getSpanStart(span), text.getSpanEnd(span)).toString());
            }
        }
        return selected;
    }

    private static ReadingAlignment.Clause expectedClause(List<ReadingAlignment.Clause> clauses, int position) {
        for (ReadingAlignment.Clause clause : clauses) {
            if (position >= clause.links.get(0).firstWord && position <= clause.links.get(clause.links.size() - 1).lastWord) {
                return clause;
            }
        }
        throw new AssertionError("No clause for word " + position);
    }

    private record ExpectedPiece(String anchor, String text) {}
    private record PhraseOracle(int surah, int ayah, int position, List<ExpectedPiece> pieces,
                                List<String> notes, String glossEquals) {}
    private static ExpectedPiece p(String text) { return new ExpectedPiece(text, text); }
    private static ExpectedPiece p(String anchor, String text) { return new ExpectedPiece(anchor, text); }
    private static PhraseOracle o(int surah, int ayah, int word, ExpectedPiece... pieces) {
        return new PhraseOracle(surah, ayah, word, List.of(pieces), List.of(), null);
    }
    private static void addMeaningCharacters(Set<Integer> result, String text, int start, int end) {
        for (int i = start; i < end; i++) {
            char value = text.charAt(i);
            int type = Character.getType(value);
            if (Character.isLetterOrDigit(value) || type == Character.NON_SPACING_MARK
                    || type == Character.COMBINING_SPACING_MARK || type == Character.ENCLOSING_MARK) result.add(i);
        }
    }
    private static Set<Integer> selectedHindiCharacters(LinkedAyahTranslation linked) throws Exception {
        TextView view = (TextView) privateField(linked, "translation");
        Spanned text = (Spanned) view.getText();
        Set<Integer> result = new HashSet<>();
        for (ClickableSpan span : text.getSpans(0, text.length(), ClickableSpan.class)) {
            TextPaint paint = new TextPaint();
            span.updateDrawState(paint);
            if (paint.isUnderlineText()) addMeaningCharacters(result, text.toString(),
                    text.getSpanStart(span), text.getSpanEnd(span));
        }
        return result;
    }

    @Test public void reviewedLiteralPhraseOraclesRetainEveryMeaningWord() throws Exception {
        // These exact original-Hindi expectations were independently selected
        // while reading Arabic + Jalandhry. They are not generated from links,
        // aliases, exports, glosses or parser output. Anchor strings disambiguate
        // repeated particles and pronouns in the same ayah. Only punctuation
        // and whitespace are ignored; each highlighted letter has an exact offset.
        List<PhraseOracle> cases = List.of(
                o(1,5,2,p("हम सिर्फ़ तेरी", "हम"),p("इबादत करते हैं")),
                o(1,5,4,p("हम सिर्फ़ तुझसे", "हम"),p("मदद माँगते हैं")),
                o(2,7,3,p("ताक़त पर", "पर")),
                o(2,7,4,p("उनके दिलों")),
                o(2,7,5,p("दिलों और सुनने", "और"),p("ताक़त पर", "पर")),
                o(2,7,6,p("उनके दिलों", "उनके"),p("सुनने की ताक़त")),
                o(6,3,8,p("तुम्हारी छिपी"),p("खुली बातें", "बातें")),
                o(6,3,9,p("तुम्हारी छिपी", "तुम्हारी"),p("और खुली बातें")),
                o(7,5,1,p("तो उनकी पुकार", "तो"),p("बस")),
                o(7,5,2,p("रह गई")),
                o(7,5,3,p("उनकी पुकार")),
                o(7,5,7,p("बस")),
                o(7,5,8,p("उनकी पुकार"),p("यही")),
                o(7,5,9,p("उनकी पुकार"),p("यही")),
                o(7,20,12,p("सिर्फ़")),
                o(7,20,13,p("तुम्हें"),p("रोका है")),
                o(7,20,14,p("तुम्हारे रब ने")),
                o(7,20,17,p("पेड़")),
                o(7,20,18,p("सिर्फ़")),
                o(7,20,19,p("इसलिए"),p("कि कहीं"),p("न बन जाओ", "न"),p("न हो जाओ", "न")),
                o(7,20,20,p("तुम दोनों"),p("बन जाओ")),
                o(7,20,23,p("तुम दोनों"),p("हो जाओ")),
                o(7,137,11,p("जिसमें")),
                o(7,155,27,p("तू जिसे", "तू"),p("भटका देता है")),
                o(7,155,30,p("तू जिसे", "तू"),p("तू जिसे चाहे", "चाहे")),
                o(7,155,31,p("तू जिसे", "तू"),p("और जिसे चाहे सही राह", "और"),p("सही राह दिखाता है")),
                o(7,155,33,p("तू जिसे", "तू"),p("और जिसे चाहे सही राह", "चाहे")),
                o(8,35,7,p("सीटियाँ"),p("बजाना")),
                o(8,35,8,p("और तालियाँ"),p("बजाना")),
                o(8,41,30,p("करने की ताक़त", "की")),
                o(8,41,33,p("करने की ताक़त रखता है")),
                o(8,44,2,p("उसने उन्हें"),p("तुम्हारी"),p("कम दिखाया और", "दिखाया")),
                o(8,44,3,p("और जब तुम", "जब")),
                o(8,44,4,p("तुम आमने-सामने हुए")),
                o(8,49,4,p("और वे लोग जिनके")),
                o(8,49,6,p("जिनके दिलों")),
                o(8,50,9,p("उनके चेहरों"),p("पीठों पर", "पर")),
                o(8,50,10,p("उनके चेहरों", "उनके"),p("और पीठों पर")),
                o(8,72,6,p("अपना माल"),p("लगाकर")),
                o(8,72,7,p("अपना माल", "अपना"),p("और जान लगाकर")),
                o(8,72,34,p("तो तुम्हें"),p("करनी है")),
                o(8,72,35,p("उनकी मदद")),
                o(9,23,6,p("अपने बापों"),p("भाइयों को", "को")),
                o(9,23,7,p("अपने बापों", "अपने"),p("और भाइयों को")),
                o(9,40,10,p("दो ही लोग")),
                o(9,40,11,p("दो ही लोग")),
                o(9,40,12,p("उस वक़्त")),
                o(9,40,15,p("गुफ़ा")),
                o(9,46,4,p("तो"),p("तैयारी करते")),
                o(9,54,1,p("बस")),
                o(9,54,2,p("रोकती है")),
                o(9,54,3,p("कबूल होने से")),
                o(9,54,4,p("कबूल होने से")),
                o(9,54,5,p("उनका खर्च", "उनका")),
                o(9,54,6,p("उनका खर्च")),
                o(9,54,7,p("बस यही बात")),
                o(9,54,13,p("वे नमाज़", "वे"),p("आते हैं")),
                o(9,54,14,p("नमाज़ के लिए")),
                o(9,54,17,p("सुस्ती से")),
                o(9,54,19,p("खर्च करते हैं")),
                o(9,60,5,p("जमा करने और बाँटने वाले लोगों"),p("उन लोगों के लिए है जिनके", "के लिए है")),
                o(9,60,6,p("ज़कात जमा करने", "ज़कात")),
                o(9,68,3,p("ईमान का दिखावा करने वाले मर्दों"),p("इनकार करने वालों से", "से")),
                o(9,68,4,p("ईमान का दिखावा करने वाले"),p("और औरतों"),p("इनकार करने वालों से", "से")),
                o(9,68,5,p("और इनकार करने वालों से")),
                o(9,71,6,p("वे भलाई", "वे"),p("हुक्म देते हैं")),
                o(9,71,8,p("वे भलाई", "वे"),p("और बुराई", "और"),p("रोकते हैं")),
                o(9,71,11,p("वे भलाई", "वे"),p("और नमाज़", "और"),p("कायम करते हैं")),
                o(9,71,13,p("वे भलाई", "वे"),p("और ज़कात", "और"),p("ज़कात देते हैं", "देते हैं")),
                o(9,71,15,p("वे भलाई", "वे"),p("और अल्लाह और उसके रसूल", "और"),p("बात मानते हैं")),
                o(9,72,1,p("बागों का वादा किया है", "का वादा किया है"),p("भी वादा किया है जहाँ", "वादा किया है")),
                o(9,72,16,p("जहाँ वे सदा बसेंगे")),
                o(9,79,9,p("थोड़ा ही दे पाते हैं", "ही")),
                o(9,79,10,p("दे पाते हैं")),
                o(9,79,11,p("थोड़ा ही दे पाते हैं", "ही")),
                o(9,79,12,p("अपनी हैसियत भर थोड़ा")),
                o(9,80,1,p("तुम उनके लिए माफी माँगो", "तुम"),p("तुम उनके लिए माफी माँगो", "माफी माँगो")),
                o(9,80,5,p("तुम उनके लिए माफी माँगो", "तुम"),p("या उनके लिए माफी न माँगो", "माफी"),p("या उनके लिए माफी न माँगो", "माँगो")),
                o(9,82,1,p("तो वे थोड़ा", "तो वे"),p("हँस लें")),
                o(9,82,3,p("तो वे थोड़ा", "वे"),p("हँस लें और", "और"),p("रोएँ")),
                o(9,83,11,p("कभी तुम नहीं", "तुम"),p("निकलोगे")),
                o(9,83,15,p("कभी तुम नहीं", "तुम"),p("लड़ोगे")),
                o(9,91,9,p("उन लोगों"),p("जिनके")),
                o(9,91,11,p("जिनके पास")),
                o(9,92,11,p("कोई सवारी"),p("जिस पर", "जिस")),
                o(9,92,13,p("जिस पर"))
        );
        checkLiteralCases(cases);
        System.out.println("Independent literal phrase oracles checked: " + cases.size());
    }

    @Test public void reviewedSecondBatchLiteralPhraseOracles() throws Exception {
        org.junit.Assume.assumeTrue("Second-batch fixtures are used with -Daaris.scope=11-20", isSecondBatch());
        String fixturePath = System.getProperty("aaris.phraseFixtures");
        assertNotNull("Set -Daaris.phraseFixtures to independently reviewed literal expectations", fixturePath);
        JSONObject fixtures = new JSONObject(Files.readString(Path.of(fixturePath)));
        assertEquals("11-20", fixtures.getString("scope"));
        JSONArray records = fixtures.getJSONArray("cases");
        assertTrue("At least one reviewed fixture is required", records.length() > 0);
        List<PhraseOracle> cases = new ArrayList<>();
        for (int i = 0; i < records.length(); i++) {
            JSONObject record = records.getJSONObject(i);
            String[] ref = record.getString("ref").split(":");
            int surah = Integer.parseInt(ref[0]), ayah = Integer.parseInt(ref[1]);
            assertTrue("Literal fixture outside reviewed batch", surah > 9 || surah == 9 && ayah >= 93);
            assertTrue("Literal fixture outside reviewed batch", surah < 29 || surah == 29 && ayah <= 45);
            List<ExpectedPiece> pieces = new ArrayList<>();
            JSONArray entries = record.getJSONArray("pieces");
            assertTrue("Literal fixture must specify an independent Hindi phrase", entries.length() > 0);
            for (int j = 0; j < entries.length(); j++) {
                JSONObject entry = entries.getJSONObject(j);
                pieces.add(p(entry.optString("anchor", entry.getString("text")), entry.getString("text")));
            }
            List<String> notes = new ArrayList<>();
            JSONArray expectedNotes = record.optJSONArray("noteContains");
            if (expectedNotes != null) {
                for (int j = 0; j < expectedNotes.length(); j++) notes.add(expectedNotes.getString(j));
            }
            String expectedGloss = record.has("glossEquals") ? record.getString("glossEquals") : null;
            if (expectedGloss != null) assertFalse("An authored popup expectation cannot be blank", expectedGloss.isBlank());
            cases.add(new PhraseOracle(surah, ayah, record.getInt("position"), pieces, notes, expectedGloss));
        }
        checkLiteralCases(cases);
        System.out.println("Independent juz 11-20 literal phrase oracles checked: " + cases.size());
        System.out.println("Independent literal Hindi popup expectations checked: "
                + cases.stream().filter(oracle -> oracle.glossEquals != null).count());
    }

    @Test public void originalContextNotesRemainVisibleOnEveryCoveredTap() throws Exception {
        org.junit.Assume.assumeTrue("Second-batch preservation fixtures are used with -Daaris.scope=11-20", isSecondBatch());
        String fixturePath = System.getProperty("aaris.noteFixtures");
        assertNotNull("Set -Daaris.noteFixtures to reviewed original-note preservation obligations", fixturePath);
        JSONObject fixtures = new JSONObject(Files.readString(Path.of(fixturePath)));
        assertEquals("11-20", fixtures.getString("scope"));
        JSONArray records = fixtures.getJSONArray("cases");
        assertTrue("At least one reviewed note-preservation fixture is required", records.length() > 0);
        List<PhraseOracle> cases = new ArrayList<>();
        for (int i = 0; i < records.length(); i++) {
            JSONObject record = records.getJSONObject(i);
            String[] ref = record.getString("ref").split(":");
            int surah = Integer.parseInt(ref[0]), ayah = Integer.parseInt(ref[1]);
            assertTrue("Note fixture outside reviewed batch", surah > 9 || surah == 9 && ayah >= 93);
            assertTrue("Note fixture outside reviewed batch", surah < 29 || surah == 29 && ayah <= 45);
            JSONArray entries = record.getJSONArray("noteContains");
            assertTrue("A preservation fixture must specify its original note", entries.length() > 0);
            List<String> notes = new ArrayList<>();
            for (int j = 0; j < entries.length(); j++) notes.add(entries.getString(j));
            // This gate checks first-tap visibility and original text at every
            // originally covered position. It makes no independent span claim.
            cases.add(new PhraseOracle(surah, ayah, record.getInt("position"), null, notes, null));
        }
        checkLiteralCases(cases);
        System.out.println("Original contextual-note preservation tap cases checked: " + cases.size());
    }

    private static void checkLiteralCases(List<PhraseOracle> cases) throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (PhraseOracle oracle : cases) {
            Ayah ayah = ayah(oracle.surah, oracle.ayah);
            List<ContentStore.Word> words = words(ayah);
            ContentStore.Word word = words.stream().filter(w -> w.position == oracle.position && w.id.contains(":W:")).findFirst().orElseThrow();
            QuranText view = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), 510);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, view, words,
                    store.clauses(oracle.surah, oracle.ayah), List.of(), theme, false,
                    (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                    w -> fail("Unexpected details " + w.id));
            assertNotNull(word.id, linked);
            Layout layout = view.getLayout();
            int first = start(ayah, word), line = layout.getLineForOffset(first);
            int last = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            RectF bounds = new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, first, last, line, bounds));
            assertTrue(word.id, tap(view, line, bounds.centerX()));
            if (oracle.pieces != null) {
                String hindi = ((TextView) privateField(linked, "translation")).getText().toString();
                Set<Integer> expected = new HashSet<>();
                for (ExpectedPiece piece : oracle.pieces) {
                    int anchor = hindi.indexOf(piece.anchor);
                    assertTrue("Missing independent oracle anchor " + word.id + ": " + piece.anchor, anchor >= 0);
                    assertEquals("Ambiguous independent oracle anchor " + word.id + ": " + piece.anchor, -1,
                            hindi.indexOf(piece.anchor, anchor + piece.anchor.length()));
                    int within = piece.anchor.indexOf(piece.text);
                    assertTrue(within >= 0);
                    addMeaningCharacters(expected, hindi, anchor + within, anchor + within + piece.text.length());
                }
                assertEquals("Exact independently reviewed Hindi characters " + word.id + "; actual=" + selectedHindi(linked),
                        expected, selectedHindiCharacters(linked));
            }
            if (oracle.glossEquals != null) {
                View explanation = (View) privateField(linked, "explanation");
                TextView gloss = (TextView) privateField(linked, "gloss");
                assertEquals("Reviewed meaning panel visible on first tap " + word.id,
                        View.VISIBLE, explanation.getVisibility());
                assertEquals("Reviewed meaning visible on first tap " + word.id,
                        View.VISIBLE, gloss.getVisibility());
                String displayed = gloss.getText().toString();
                String separator = "  ·  ";
                int marker = displayed.indexOf(separator);
                assertTrue("Actual popup separator present " + word.id, marker >= 0);
                assertEquals("Exact independently reviewed Hindi popup " + word.id,
                        oracle.glossEquals, displayed.substring(marker + separator.length()));
            }
            TextView note = (TextView) privateField(linked, "note");
            for (String expectedNote : oracle.notes) {
                assertEquals("Reviewed note visible on first tap " + word.id, TextView.VISIBLE, note.getVisibility());
                assertTrue("Preserved independently reviewed note " + word.id + ": " + expectedNote,
                        note.getText().toString().contains(expectedNote));
            }
            linked.clearSelection();
        }
    }

    private static ReadingAlignment.Clause sharedPrepositionFixture() throws Exception {
        // The unmodified main-branch first sentence of 2:7, with reviewed exact
        // ownership of its single पर and single उनके. Oracle strings below are
        // independent of the parser and production span ownership.
        JSONObject clause = new JSONObject("""
                {"links":[
                  [1,1,"मुहर लगा दी है","यह मुहर लगाने की क्रिया है।"],
                  [2,2,"अल्लाह ने","यह अल्लाह का नाम है।"],
                  [3,3,"पर","यह दिलों पर मुहर लगने का संबंध है।"],
                  [4,4,"उनके दिलों","उन लोगों के दिल बताए गए हैं।"],
                  [5,5,"और पर","यह सुनने की ताक़त पर भी मुहर का संबंध जोड़ता है।"],
                  [6,6,"उनके सुनने की ताक़त","यह उन्हीं लोगों की सुनने की ताक़त है।"]
                ],"hindi":[
                  [2,"अल्लाह ने "],[4,"उनके ",[6]],[4,"दिलों "],
                  [5,"और "],[6,"सुनने की ताक़त "],[5,"पर ",[3]],
                  [1,"मुहर लगा दी है।"]
                ],"note":"दिल और सुनने की ताक़त पर मुहर बताई गई है।","connector":null}
                """);
        Method read = ReadingAlignment.class.getDeclaredMethod("readClause", JSONObject.class);
        read.setAccessible(true);
        return (ReadingAlignment.Clause) read.invoke(null, clause);
    }

    @Test public void sharedExactFragmentsKeepArabicMeaningNotesAndHindiReverseTarget() throws Exception {
        Context context = RuntimeEnvironment.getApplication();
        Ayah ayah = ayah(2, 7);
        List<ContentStore.Word> words = new ArrayList<>(words(ayah).subList(0, 6));
        QuranText text = reader(ayah, words, (word, owner) -> fail("Unexpected fallback"), 510);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, text, words,
                List.of(sharedPrepositionFixture()), List.of(), theme, false,
                (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                word -> fail("Unexpected details fallback"));
        assertNotNull(linked);
        TextView translated = (TextView) privateField(linked, "translation");
        TextView note = (TextView) privateField(linked, "note");
        assertEquals("अल्लाह ने उनके दिलों और सुनने की ताक़त पर मुहर लगा दी है।", translated.getText().toString());
        List<List<String>> oracle = List.of(
                List.of("मुहर लगा दी है।"), List.of("अल्लाह ने"), List.of("पर"),
                List.of("उनके", "दिलों"), List.of("और", "पर"), List.of("उनके", "सुनने की ताक़त"));
        RoundedTextHighlight geometry = new RoundedTextHighlight(context);
        RectF bounds = new RectF();
        Layout layout = text.getLayout();
        for (int index = 0; index < words.size(); index++) {
            ContentStore.Word word = words.get(index);
            int start = start(ayah, word), line = layout.getLineForOffset(start);
            int end = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            assertTrue(geometry.boundsForLine(layout, start, end, line, bounds));
            assertTrue(tap(text, line, bounds.centerX()));
            assertSame(word, privateField(linked, "selectedWord"));
            assertEquals("Exact oracle for " + word.id, oracle.get(index),
                    selectedHindi(linked).stream().map(String::strip).toList());
            assertTrue(note.getText().toString().contains(sharedPrepositionFixture().links.get(index).teacherNote));
            linked.clearSelection();
        }
        Spanned hindi = (Spanned) translated.getText();
        ClickableSpan reverse = null;
        for (ClickableSpan span : hindi.getSpans(0, hindi.length(), ClickableSpan.class)) {
            if (hindi.subSequence(hindi.getSpanStart(span), hindi.getSpanEnd(span)).toString().strip().equals("पर")) {
                reverse = span;
            }
        }
        assertNotNull(reverse);
        reverse.onClick(translated);
        assertSame("Reverse tap keeps primary owner, not alias", words.get(4), privateField(linked, "selectedWord"));
        assertTrue(note.getText().toString().contains("सुनने की ताक़त पर भी"));
        assertFalse(note.getText().toString().contains("यह दिलों पर मुहर"));
        linked.clearSelection();
    }

    @Test public void malformedSharedOwnersAreRejectedByProductionParser() throws Exception {
        Method read = ReadingAlignment.class.getDeclaredMethod("readClause", JSONObject.class);
        read.setAccessible(true);
        for (String bad : List.of("[]", "[1]", "[2,2]", "[9]", "[true]", "[\"2\"]", "[2.0]")) {
            JSONObject clause = new JSONObject("{\"links\":[[1,1,\"पहला\"],[2,2,\"दूसरा\"]],"
                    + "\"hindi\":[[1,\"हिस्सा\"," + bad + "]],\"note\":\"पाठ\"}");
            java.lang.reflect.InvocationTargetException failure = assertThrows(
                    java.lang.reflect.InvocationTargetException.class, () -> read.invoke(null, clause));
            assertTrue(bad, failure.getCause() instanceof JSONException);
        }
    }

    @Test public void arabicMemberNotesSurviveHindiSelectionAndKeepTheGroupNote() throws Exception {
        JSONObject input = new JSONObject("""
                {"links":[[1,2,"अल्लाह ने मुहर लगा दी है","समूह का सही संदर्भ नोट।"],
                [3,3,"पर","दिलों पर संबंध।"],[4,4,"उनके दिलों","दिलों का नोट।"],
                [5,5,"और पर","सुनने पर संबंध।"],[6,6,"उनके सुनने की ताक़त","सुनने का नोट।"]],
                "hindi":[[1,"अल्लाह ने "],[4,"उनके ",[6]],[4,"दिलों "],[5,"और "],
                [6,"सुनने की ताक़त "],[5,"पर ",[3]],[1,"मुहर लगा दी है।"]],
                "wordMeanings":{"1":{"baseMeaning":"मुहर लगाना","contextMeaning":"मुहर लगा दी है",
                "teacherNote":"पहले अरबी सदस्य की क्रिया का सही नोट। समूह का सही संदर्भ नोट।"},
                "2":{"baseMeaning":"अल्लाह","contextMeaning":"अल्लाह ने",
                "teacherNote":"दूसरे अरबी सदस्य के नाम का सही नोट।"}},
                "note":"पूरे वाक्य का सही नोट।","connector":null}
                """);
        Method read = ReadingAlignment.class.getDeclaredMethod("readClause", JSONObject.class);
        read.setAccessible(true);
        ReadingAlignment.Clause clause = (ReadingAlignment.Clause) read.invoke(null, input);
        Context context = RuntimeEnvironment.getApplication();
        Ayah ayah = ayah(2,7);
        List<ContentStore.Word> words = words(ayah).subList(0,6);
        QuranText view = reader(ayah, words, (word, owner) -> fail("Unexpected fallback"), 510);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, view, words,
                List.of(clause), List.of(), theme, false,
                (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                word -> fail("Unexpected details fallback"));
        assertNotNull(linked);
        TextView translated = (TextView) privateField(linked, "translation");
        TextView note = (TextView) privateField(linked, "note");
        Spanned hindi = (Spanned) translated.getText();
        ClickableSpan first = hindi.getSpans(0,1,ClickableSpan.class)[0];
        first.onClick(translated);
        assertTrue(note.getText().toString().contains("समूह का सही संदर्भ नोट।"));
        assertFalse(note.getText().toString().contains("पहले अरबी सदस्य"));
        for (int index=0; index<2; index++) {
            ContentStore.Word word=words.get(index);
            Layout layout=view.getLayout();
            int start=start(ayah,word), line=layout.getLineForOffset(start);
            RectF bounds=new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout,start,
                    Math.min(end(ayah,word),layout.getLineVisibleEnd(line)),line,bounds));
            assertTrue(tap(view,line,bounds.centerX()));
            assertEquals(TextView.VISIBLE,note.getVisibility());
            String shown=note.getText().toString();
            assertTrue(shown.contains(index==0 ? "पहले अरबी सदस्य की क्रिया का सही नोट।" : "दूसरे अरबी सदस्य के नाम का सही नोट।"));
            assertTrue("Member note must not replace its valid group note",shown.contains("समूह का सही संदर्भ नोट।"));
            assertEquals("An included group note must appear once, while a distinct group note stays visible",
                    shown.indexOf("समूह का सही संदर्भ नोट।"), shown.lastIndexOf("समूह का सही संदर्भ नोट।"));
            assertFalse("Switching from Hindi to Arabic must expose the member note before any meaning flip",view.isMeaningFlipped());
        }
        linked.clearSelection();
    }

    @Test public void productionTapAndLinkedSpansForEveryScopedBodyAndOpeningWord() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue("Shipped manifest opens", store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        int ayahCount = 0, bodyCount = 0, openingCount = 0, localGroupNotes = 0;
        try (var source = Files.lines(REPO.resolve("source-vault/tanzil/quran-uthmani.txt"))) {
            for (String line : (Iterable<String>) source::iterator) {
                if (!line.matches("^\\d+\\|\\d+\\|.*")) continue;
                String[] parts = line.split("\\|", 3);
                int surah = Integer.parseInt(parts[0]), number = Integer.parseInt(parts[1]);
                if (isSecondBatch()) {
                    if (surah < 9 || surah == 9 && number < 93) continue;
                    if (surah > 29 || surah == 29 && number > 45) break;
                } else if (surah > 9 || surah == 9 && number > 92) break;
                ayahCount++;
                Ayah ayah = new Ayah(surah, number, parts[2], "", ayahCount - 1);
                List<ContentStore.Word> words = words(ayah);
                QuranText text = reader(ayah, words, (word, owner) -> fail("Unexpected source fallback " + word.id), 510);
                Layout layout = text.getLayout();
                List<ReadingAlignment.Clause> body = store.clauses(surah, number);
                List<ReadingAlignment.Clause> opening = number == 1 && surah != 1 && surah != 9 ? store.clauses(1, 1) : List.of();
                Consumer<ContentStore.Word> badFallback = word -> fail("Unexpected word sheet " + word.id);
                LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, text, words, body, opening, theme,
                        false, (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold), badFallback);
                assertNotNull(ayah.id, linked);
                TextView note = (TextView) privateField(linked, "note");
                TextView gloss = (TextView) privateField(linked, "gloss");
                RoundedTextHighlight geometry = new RoundedTextHighlight(context);
                RectF bounds = new RectF();
                for (int index = 0; index < words.size(); index++) {
                    ContentStore.Word word = words.get(index);
                    boolean pre = word.id.contains(":B:");
                    if (pre) openingCount++;
                    else bodyCount++;
                    int position = pre ? index + 1 : word.position;
                    ReadingAlignment.Clause expected = expectedClause(pre ? opening : body, position);
                    ReadingAlignment.Link expectedLink = expected.links.stream()
                            .filter(link -> link.firstWord <= position && link.lastWord >= position)
                            .findFirst().orElseThrow();
                    List<String> expectedFragments = expected.hindi.stream().filter(segment -> segment.owners.contains(expectedLink))
                            .map(segment -> segment.text.stripLeading()).toList();
                    int start = start(ayah, word);
                    int lineNo = layout.getLineForOffset(start);
                    int end = Math.min(end(ayah, word), layout.getLineVisibleEnd(lineNo));
                    assertTrue("Glyph advance " + word.id, geometry.boundsForLine(layout, start, end, lineNo, bounds));
                    assertTrue("Tap delivered " + word.id, tap(text, lineNo, bounds.centerX()));
                    assertSame("Selected exact Arabic ID " + word.id, word, privateField(linked, "selectedWord"));
                    assertEquals("Selected Hindi spans " + word.id, expectedFragments, selectedHindi(linked));
                    assertTrue("Inline meaning " + word.id, gloss.getText().toString().endsWith(expectedLink.gloss));
                    assertEquals("Note visible on tap " + word.id, TextView.VISIBLE, note.getVisibility());
                    String sharedNote = expectedLink.teacherNote.isEmpty() ? expected.note : expectedLink.teacherNote;
                    assertTrue("Local phrase or word lesson " + word.id, note.getText().toString().contains(sharedNote));
                    ReadingAlignment.WordMeaning specific = expected.wordMeanings.get(position);
                    if (specific != null) {
                        localGroupNotes++;
                        assertTrue("Word-level lesson inside a phrase " + word.id,
                                note.getText().toString().contains(specific.teacherNote));
                        if (!specific.baseMeaning.equals(expectedLink.gloss)
                                && !specific.baseMeaning.equals(specific.contextMeaning)) {
                            assertTrue("Word-level base inside a phrase " + word.id,
                                    note.getText().toString().contains(specific.baseMeaning));
                        }
                    }
                    linked.clearSelection();
                }
            }
        }
        assertEquals(isSecondBatch() ? 2058 : 1327, ayahCount);
        assertEquals(isSecondBatch() ? 26143 : 25527, bodyCount);
        assertEquals(isSecondBatch() ? 80 : 28, openingCount);
        assertTrue("Reviewed group-member meanings must reach the runtime", localGroupNotes > 0);
        System.out.printf("Native Android reader checked %,d ayahs, %,d exact Arabic body touch targets, %,d opening touch targets, and %d group member meanings%n",
                ayahCount, bodyCount, openingCount, localGroupNotes);
    }

}

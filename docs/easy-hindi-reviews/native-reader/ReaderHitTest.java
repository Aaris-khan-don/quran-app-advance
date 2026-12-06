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
            for (int surah = 2; surah <= 114; surah++) paths.add(String.format("easy-hindi/%03d.json", surah));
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
    private record PhraseOracle(int surah, int ayah, int position, List<ExpectedPiece> pieces) {}
    private static ExpectedPiece p(String text) { return new ExpectedPiece(text, text); }
    private static ExpectedPiece p(String anchor, String text) { return new ExpectedPiece(anchor, text); }
    private static PhraseOracle o(int surah, int ayah, int word, ExpectedPiece... pieces) {
        return new PhraseOracle(surah, ayah, word, List.of(pieces));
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
                o(7,5,2,p("इतनी थी", "थी")),
                o(7,5,3,p("उनकी पुकार")),
                o(7,5,7,p("बस")),
                o(7,5,8,p("इतनी"),p("थी कि", "कि")),
                o(7,5,9,p("उन्होंने कहा")),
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
                o(8,35,7,p("सीटियाँ बजाना")),
                o(8,35,8,p("और तालियाँ बजाना")),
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
        verifyLiteralPhrases(cases);
    }

    @Test public void firstTenParasFollowupPhrasesHighlightOnlyTheirMeaning() throws Exception {
        verifyLiteralPhrases(List.of(
                o(1,2,1,p("सारी तारीफ़")),
                o(2,14,12,p("बेशक हम")),
                o(2,14,13,p("तुम्हारे साथ हैं")),
                o(2,156,6,p("बेशक हम अल्लाह", "बेशक हम")),
                o(2,188,10,p("इस इरादे से"),p("कि जानते-बूझते", "कि"),p("खा जाओ")),
                o(4,142,15,p("दिखावा करते हैं और", "और"),p("बहुत थोड़ा ही", "ही")),
                o(4,142,18,p("बहुत थोड़ा ही")),
                o(4,163,17,p("और उनकी औलाद के क़बीलों")),
                o(6,90,5,p("तो उन्हीं की राह पर")),
                o(6,91,2,p("जैसी कद्र", "कद्र"),p("उन्होंने वैसी", "उन्होंने"),p("नहीं की", "की")),
                o(7,34,8,p("वे उसे"),p("टाल"),p("नहीं सकते", "सकते")),
                o(7,34,11,p("वे उसे"),p("पहले ला सकते हैं"))
        ));
    }

    @Test public void juzTenToTwentyFollowupKeepsCompletePredicatesAndSharedWords() throws Exception {
        verifyLiteralPhrases(List.of(
                o(10,21,22,p("वे सब चालें", "चालें"),p("तुम चलते हो")),
                o(9,94,16,p("तुम्हारे हाल की"),p("कुछ बातें", "बातें")),
                o(9,94,30,p("कि तुम क्या", "तुम"),p("करते रहे थे")),
                o(9,102,2,p("जिन्होंने"),p("मान लिए")),
                o(9,102,3,p("अपने गुनाह")),
                o(9,105,16,p("कि तुम क्या", "तुम"),p("करते रहे थे")),
                o(9,118,4,p("मामले का फ़ैसला टाल दिया गया था")),
                o(10,28,18,p("तुम हमारी", "तुम"),p("इबादत नहीं करते थे", "इबादत"),
                        p("इबादत नहीं करते थे", "करते थे")),
                o(10,35,20,p("या उसके पीछे, जिसे")),
                o(11,48,9,p("क़ौमों")),
                o(11,81,3,p("बेशक हम")),
                o(11,103,2,p("इसमें", "में")),
                o(11,103,3,p("इसमें", "इस")),
                o(11,120,12,p("इसमें", "में")),
                o(12,17,3,p("हम तो")),
                o(12,66,23,p("वचन हम दे रहे हैं")),
                o(12,93,8,p("वे देखने लगेंगे")),
                o(14,6,21,p("और इसमें", "और"),p("इसमें", "में")),
                o(14,6,22,p("इसमें", "इस")),
                o(15,9,1,p("यक़ीनन हमने")),
                o(16,114,13,p("तुम उसी की", "तुम"),p("इबादत करते हो")),
                o(20,128,13,p("इसमें")),
                o(21,64,5,p("असल में तुम")),
                o(21,64,6,p("तुम ही")),
                o(22,27,10,p("ये ऊँट"),p("रास्ते से आएँगे", "आएँगे")),
                o(23,15,2,p("तुम ज़रूर")),
                o(23,16,2,p("तुम ज़रूर")),
                o(23,16,5,p("तुम ज़रूर", "तुम"),p("ज़िंदा उठाए जाओगे")),
                o(24,31,66,p("इस तरह"),p("पटकें कि", "कि"),p("पता चल जाए")),
                o(26,92,6,p("पूजते")),
                o(27,90,13,p("करते")),
                o(28,63,18,p("हमारी इबादत", "इबादत"),
                        p("इबादत नहीं करते थे", "करते")),
                o(29,8,21,p("करते"))
        ));
    }

    @Test public void reviewedJuzTenToTwentyPhrasesKeepCompleteMeanings() throws Exception {
        // Literal expectations from the Arabic/Jalandhari reading, independent
        // of the implementation's link IDs, exported glosses and span arrays.
        verifyLiteralPhrases(List.of(
                o(9,120,23,p("प्यास")),
                o(9,120,25,p("थकान")),
                o(9,120,27,p("भूख")),
                o(11,5,4,p("अपने सीने")),
                o(11,5,5,p("छिपने की कोशिश करते हैं")),
                o(11,88,25,p("सुधार")),
                o(11,92,3,p("क्या तुम मेरे परिवार का", "क्या"),p("मेरे परिवार का")),
                o(11,92,5,p("क्या तुम मेरे परिवार का", "तुम")),
                o(12,10,5,p("जान मत लो", "जान"),p("जान मत लो", "लो")),
                o(12,18,12,p("अब मैं"),p("सब्र करूँगा")),
                o(12,23,17,p("मेरे मालिक ने")),
                o(12,37,8,p("उसका मतलब")),
                o(14,26,6,p("उसे ज़मीन", "उसे"),p("जड़ समेत उखाड़ दिया गया")),
                o(14,26,8,p("के ऊपर")),
                o(16,61,20,p("वे उसे"),p("टाल सकते हैं")),
                o(16,61,23,p("वे उसे"),p("पहले ला सकते हैं")),
                o(16,76,12,p("बोझ है")),
                o(17,28,8,p("इंतज़ार में")),
                o(18,12,6,p("ज़्यादा ठीक बता सकता है")),
                o(18,12,9,p("कितनी देर")),
                o(19,6,8,p("ऐसा"),p("कि तू उससे राज़ी हो")),
                o(19,82,6,p("विरोधी")),
                o(20,72,3,p("हम तुम्हें"),p("से ऊपर नहीं रखेंगे", "ऊपर"),p("से ऊपर नहीं रखेंगे", "रखेंगे"),p("से ऊपर रखेंगे", "ऊपर रखेंगे")),
                o(21,80,2,p("बनाने का हुनर")),
                o(21,80,5,p("ताकि वह कवच"),p("तुम्हें बचाए")),
                o(22,11,6,p("के साथ")),
                o(22,11,7,p("डगमगाते ईमान")),
                o(22,27,8,p("हर दुबले ऊँट", "हर")),
                o(22,27,9,p("दुबले ऊँट")),
                o(22,27,12,p("हर दूर-दराज़", "हर")),
                o(23,44,15,p("बस क़िस्से")),
                o(24,22,8,p("कुछ नहीं देंगे")),
                o(24,61,34,p("अपने ताऊ-चाचाओं के")),
                o(25,42,1,p("भटका ही देता", "ही")),
                o(25,42,2,p("लगभग")),
                o(25,55,14,p("खड़े लोगों का साथ देता")),
                o(26,13,4,p("खुलकर"),p("चलती है")),
                o(26,64,2,p("वहीं")),
                o(26,84,3,p("ज़िक्र")),
                o(26,84,4,p("सच्चाई और भलाई से")),
                o(27,15,10,p("हमें"),p("ऊँचा दर्जा दिया")),
                o(27,15,11,p("बंदों से", "से")),
                o(27,15,12,p("बहुत-से")),
                o(27,38,4,p("तुममें से कौन")),
                o(27,38,7,p("इससे पहले")),
                o(28,10,8,p("भेद"),p("खोल देतीं")),
                o(28,10,9,p("उसका")),
                o(28,10,14,p("उनके दिल")),
                o(28,19,24,p("धौंस और ज़ुल्म चलाने वाले")),
                o(28,19,26,p("इस देश")),
                o(28,73,11,p("उसके फ़ज़्ल"),p("रोज़ी")),
                o(28,84,8,p("बुराई लेकर आएगा", "आएगा")),
                o(28,84,11,p("बदला दिया जाएगा")),
                o(29,3,7,p("अल्लाह")),
                o(29,3,9,p("सच्चे")),
                o(29,3,11,p("झूठे लोगों की")),
                o(29,11,6,p("मुनाफ़िक़ों की")),
                o(29,38,2,p("और समूद को भी"),p("तबाह किया")),
                o(29,38,7,p("उनके उजड़े घरों")),
                o(29,45,15,p("और अल्लाह को याद", "और"),p("याद करना"),p("तो और भी", "तो")),
                o(9,97,4,p("और ईमान के दिखावे में")),
                o(9,97,7,p("हदें वे न जानें", "वे"),p("जानें")),
                o(11,12,9,p("तुम्हारा दिल")),
                o(11,12,10,p("उनकी इन बातों से")),
                o(11,89,3,p("तुम्हें इस पर"),p("ले जाए")),
                o(16,38,12,p("उसका")),
                o(16,38,13,p("सच्चा")),
                o(16,43,5,p("मर्दों को ही", "ही")),
                o(16,43,6,p("मर्दों को")),
                o(21,67,4,p("जिनकी तुम", "तुम"),p("इबादत करते हो")),
                o(21,67,9,p("क्या तुम समझते", "तुम समझते")),
                o(23,83,6,p("पहले भी")),
                o(29,40,10,p("ऐसे थे जिन्हें तेज़ चीख़", "ऐसे थे जिन्हें")),
                o(29,40,16,p("जिन्हें ज़मीन में", "जिन्हें"))
        ));
    }

    @Test public void juzTwentyToThirtyKeepsCompleteHindiMeanings() throws Exception {
        verifyLiteralPhrases(List.of(
                o(27,56,13,p("ये तो")),
                o(27,76,11,p("जिनमें", "में")),
                o(29,46,2,p("बहस करो")),
                o(29,46,3,p("वालों से")),
                o(29,46,5,p("केवल")),
                o(31,28,2,p("तुम सबको पैदा करना"),p("को पैदा करने")),
                o(31,28,4,p("तुम सबको"),p("दोबारा उठाना"),p("और उठाने जैसा", "उठाने")),
                o(32,20,20,p("जिसको")),
                o(32,20,21,p("तुम झुठलाते थे")),
                o(33,17,6,p("उससे तुम्हें","उससे")),
                o(35,22,3,p("ज़िंदा")),
                o(35,22,5,p("मुर्दे")),
                o(40,56,10,p("कुछ नहीं")),
                o(40,56,14,p("बड़ाई का घमंड है")),
                o(41,37,19,p("अगर तुम","तुम"),p("इबादत करते हो")),
                o(43,57,2,p("मिसाल दी गई")),
                // بِمَا supplies the reason/relative relation; تَعْمَلُونَ supplies
                // the work, while the separate كُنتُمْ alone owns the past auxiliary.
                o(43,72,5,p("उन कामों की वजह से जो", "उन"),p("उन कामों की वजह से जो", "की वजह से जो")),
                o(43,72,6,p("तुम करते थे", "तुम"),p("तुम करते थे", "थे")),
                o(43,72,7,p("उन कामों की वजह से जो", "कामों"),p("तुम करते थे", "तुम करते")),
                o(46,3,3,p("आसमानों")),
                o(46,3,7,p("ही बनाया है","ही")),
                // كَانُوا alone owns था; the passive promise shares वादा but
                // must not absorb the neighboring past auxiliary.
                o(46,16,17,p("उनसे किया जाता था","था")),
                o(46,16,18,p("सच्चा वादा","वादा"),p("उनसे किया जाता था","उनसे किया जाता")),
                // The relative and its preposition share जिसे; كُنتُم alone
                // owns थे, while the imperfect verb keeps तुम झुठलाते.
                o(52,14,6,p("तुम झुठलाते थे","तुम झुठलाते")),
                o(52,14,3,p("जिसे तुम झुठलाते","जिसे")),
                o(52,14,5,p("जिसे तुम झुठलाते","जिसे")),
                o(52,14,4,p("तुम झुठलाते थे","तुम"),p("तुम झुठलाते थे","थे")),
                o(58,22,25,p("जिनके दिलों")),
                o(58,22,34,p("जिनके नीचे")),
                // Keep the separate past auxiliary with كُنتُمْ here too.
                o(62,8,18,p("जो तुम करते थे","तुम करते")),
                o(62,8,17,p("जो तुम करते थे","तुम"),p("जो तुम करते थे","थे")),
                o(65,7,15,p("बोझ डालता है")),
                o(69,33,4,p("बेशक वह","वह"),p("ईमान नहीं रखता","ईमान"),p("ईमान नहीं रखता","रखता")),
                o(69,33,3,p("ईमान नहीं रखता","नहीं")),
                o(69,33,2,p("बेशक वह","वह"),p("रखता था","था")),
                o(74,45,2,p("और हम","हम"),p("बेबुनियाद बातों में"),p("साथ पड़ते थे","पड़ते")),
                o(74,45,1,p("और हम"),p("साथ पड़ते थे","थे")),
                o(74,45,3,p("पड़ने वालों के साथ","के साथ")),
                o(74,45,4,p("बेबुनियाद बातों में पड़ने वालों")),
                o(78,27,4,p("बेशक वे हिसाब की","वे"),p("उम्मीद नहीं रखते","उम्मीद"),p("उम्मीद नहीं रखते","रखते")),
                o(78,27,2,p("बेशक वे","वे"),p("नहीं रखते थे","थे")),
                o(78,27,3,p("उम्मीद नहीं रखते","नहीं")),
                o(78,35,6,p("झूठ")),
                o(98,1,9,p("अपना इनकार छोड़ने वाले")),
                o(98,1,1,p("छोड़ने वाले नहीं थे","नहीं")),
                o(98,1,2,p("छोड़ने वाले नहीं थे","थे")),
                o(98,1,3,p("जिन्होंने इनकार किया","जिन्होंने"),p("किया, वे अपना","वे")),
                o(101,4,4,p("उड़ने वाले छोटे कीड़ों जैसे")),
                o(104,5,4,p("चूर कर देने वाली आग")),
                o(109,2,2,p("मैं इबादत नहीं करता","मैं इबादत"),p("मैं इबादत नहीं करता","करता")),
                o(109,2,1,p("इबादत नहीं करता","नहीं")),
                o(112,3,4,p("और न वह जन्मा","वह जन्मा")),
                o(112,3,3,p("और न वह जन्मा","और न"))
        ));
    }

    private record NoteOracle(int surah, int ayah, int word, String required, String forbidden) {}

    @Test public void reviewedBaseMeaningsAndOriginalNotesStayVisible() throws Exception {
        List<NoteOracle> cases = List.of(
                new NoteOracle(4,163,17,"याक़ूब की औलाद के क़बीलों",""),
                new NoteOracle(6,91,2,"उन्होंने अल्लाह की वैसी कद्र नहीं की",""),
                new NoteOracle(12,23,17,"मालिक","आम अर्थ: मेरा रब"),
                new NoteOracle(16,76,12,"बोझ","आम अर्थ: हर या सब"),
                new NoteOracle(17,13,4,"पक्षी",""),
                new NoteOracle(17,24,3,"पंख झुकाना माँ-बाप के सामने",""),
                new NoteOracle(18,42,5,"दोनों हथेलियाँ",""),
                new NoteOracle(19,26,4,"आँख ठंडी होने का मुहावरा",""),
                new NoteOracle(20,94,2,"अपनी माँ का रिश्ता",""),
                new NoteOracle(18,32,10,"खजूर के पेड़ अंगूर के दोनों बाग़ों के चारों ओर लगाए गए थे",""),
                new NoteOracle(19,71,2,"पिछली आयतों की जहन्नम",""),
                new NoteOracle(26,64,2,"वहाँ","आम अर्थ: फिर"),
                new NoteOracle(29,11,6,"ईमान का दिखावा करते हैं और दिल से ईमान नहीं रखते",""),
                new NoteOracle(32,9,6,"रूह को अपनी कहने में उसे इज़्ज़त दी गई है",""),
                new NoteOracle(33,4,13,"ज़िहार एक रिवाज था",""),
                new NoteOracle(34,50,12,"नबी अपनी ओर भेजी जाने वाली वह्य","अल्लाह अपनी ओर लौटने"),
                new NoteOracle(34,19,3,"पड़ावों को एक-दूसरे से दूर","पहले वाली के बाद"),
                new NoteOracle(32,17,8,"दिल को सुकून मिले",""),
                new NoteOracle(42,7,7,"यहाँ इससे मक्का मुराद है",""),
                new NoteOracle(45,5,10,"आसमान से उतरने वाली रोज़ी से यहाँ बारिश मुराद है",""));
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (NoteOracle oracle : cases) {
            Ayah ayah = ayah(oracle.surah, oracle.ayah);
            List<ContentStore.Word> words = words(ayah);
            ContentStore.Word word = words.stream().filter(w -> w.position == oracle.word && w.id.contains(":W:")).findFirst().orElseThrow();
            QuranText view = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), 510);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, view, words,
                    store.clauses(oracle.surah, oracle.ayah), List.of(), theme, false,
                    (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                    w -> fail("Unexpected details " + w.words.get(0).id));
            Layout layout = view.getLayout();
            int first = start(ayah, word), line = layout.getLineForOffset(first);
            int last = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            RectF bounds = new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, first, last, line, bounds));
            assertTrue(word.id, tap(view, line, bounds.centerX()));
            TextView note = (TextView) privateField(linked, "note");
            assertEquals(word.id, android.view.View.VISIBLE, note.getVisibility());
            String visible = note.getText().toString();
            assertTrue(word.id + ": " + visible, visible.contains(oracle.required));
            if (!oracle.forbidden.isEmpty()) assertFalse(word.id + ": " + visible, visible.contains(oracle.forbidden));
            linked.clearSelection();
        }
        System.out.println("Independent contextual note/base oracles checked: " + cases.size());
    }

    @Test public void juzThreeReviewedBaseMeaningsStayVisibleOnTheirExactWords() throws Exception {
        record MeaningCase(int ayah, int position, String base, String phrase, String note) {}
        // Independently reviewed literal meanings. Do not derive these from runtime link arrays.
        List<MeaningCase> cases = List.of(
                new MeaningCase(256, 21, "उसके लिए", "जो", "यह मज़बूत सहारे की ओर इशारा है।"),
                new MeaningCase(286, 6, "उसकी ताक़त", "उस इंसान की ताक़त",
                        "इस शब्द का संदर्भ में अर्थ है उस इंसान की ताक़त।"),
                new MeaningCase(286, 40, "हमसे / हमें", "हमारी ग़लतियाँ", "عَنَّا में हमसे का भाव है।"),
                new MeaningCase(282, 70, "दोनों में से एक", "दूसरी", "यहाँ याद दिलाने वाली गवाह"),
                new MeaningCase(282, 71, "दूसरी", "उसे", "जिसे याद दिलाया जाए"));
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (MeaningCase oracle : cases) {
            Ayah ayah = ayah(2, oracle.ayah);
            List<ContentStore.Word> words = words(ayah);
            ContentStore.Word word = words.get(oracle.position - 1);
            String expectedId = "Q:2:" + oracle.ayah + ":W:" + oracle.position;
            QuranText view = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), 510);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, view, words,
                    store.clauses(2, oracle.ayah), List.of(), theme, false,
                    (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                    w -> fail("Unexpected details " + w.words.get(0).id));
            assertNotNull(expectedId, linked);
            Layout layout = view.getLayout();
            int first = start(ayah, word), line = layout.getLineForOffset(first);
            int last = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            RectF bounds = new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, first, last, line, bounds));
            assertTrue(expectedId, tap(view, line, bounds.centerX()));
            ContentStore.Word selected = (ContentStore.Word) privateField(linked, "selectedWord");
            assertNotNull(expectedId, selected);
            assertEquals("Exact tapped Arabic member", expectedId, selected.id);
            TextView note = (TextView) privateField(linked, "note");
            assertEquals(expectedId, TextView.VISIBLE, note.getVisibility());
            String visible = note.getText().toString();
            assertTrue(expectedId + " must expose the reviewed word base; actual=" + visible,
                    visible.lines().anyMatch(value -> value.equals("आम अर्थ: " + oracle.base)));
            assertTrue(expectedId + " must explain its contextual meaning; actual=" + visible,
                    visible.contains(oracle.note));
            String gloss = ((TextView) privateField(linked, "gloss")).getText().toString();
            assertTrue(expectedId + " retains its sentence/phrase meaning; actual=" + gloss,
                    gloss.endsWith(oracle.phrase));
            linked.clearSelection();
        }
        System.out.println("Independent Para 3 base and context examples checked: " + cases.size());
    }

    private void verifyLiteralPhrases(List<PhraseOracle> cases) throws Exception {
        verifyLiteralPhrases(cases, 510);
    }

    private void verifyLiteralPhrases(List<PhraseOracle> cases, int width) throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (PhraseOracle oracle : cases) {
            Ayah ayah = ayah(oracle.surah, oracle.ayah);
            List<ContentStore.Word> words = words(ayah);
            ContentStore.Word word = words.stream().filter(w -> w.position == oracle.position && w.id.contains(":W:")).findFirst().orElseThrow();
            QuranText view = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), width);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, view, words,
                    store.clauses(oracle.surah, oracle.ayah), List.of(), theme, false,
                    (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                    w -> fail("Unexpected details " + w.words.get(0).id));
            assertNotNull(word.id, linked);
            Layout layout = view.getLayout();
            int first = start(ayah, word), line = layout.getLineForOffset(first);
            int last = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            RectF bounds = new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, first, last, line, bounds));
            assertTrue(word.id, tap(view, line, bounds.centerX()));
            String hindi = ((TextView) privateField(linked, "translation")).getText().toString();
            Set<Integer> expected = new HashSet<>();
            for (ExpectedPiece piece : oracle.pieces) {
                int within = piece.anchor.indexOf(piece.text);
                assertTrue("Expected fragment belongs to its anchor", within >= 0);
                String prefix = piece.anchor.substring(0, within);
                String suffix = piece.anchor.substring(within + piece.text.length());
                Matcher match = Pattern.compile(readerLiteral(prefix) + "(" + readerLiteral(piece.text)
                        + ")" + readerLiteral(suffix)).matcher(hindi);
                assertTrue("Missing independent oracle anchor " + word.id + ": " + piece.anchor, match.find());
                addMeaningCharacters(expected, hindi, match.start(1), match.end(1));
                assertFalse("Ambiguous independent oracle anchor " + word.id + ": " + piece.anchor, match.find());
            }
            assertEquals("Exact independently reviewed Hindi characters " + word.id + "; actual=" + selectedHindi(linked),
                    expected, selectedHindiCharacters(linked));
            linked.clearSelection();
        }
        System.out.println("Independent literal phrase oracles at " + width + " px checked: " + cases.size());
    }

    private static String readerLiteral(String text) {
        // An authored space between clauses renders as two newlines when expanded.
        // Capture the fragment in the rendered string to preserve its actual offsets.
        return Pattern.quote(text).replace(" ", "\\E(?: |\\n\\n)\\Q");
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

    @Test public void reviewedJuzOneLiteralTargetsKeepCompleteContext() throws Exception {
        // Literal expectations selected while reading the Arabic and existing Aaris
        // prose. These are not produced from link IDs, exports or selected spans.
        verifyLiteralPhrases(List.of(
                o(1,2,1,p("सारी तारीफ़")),
                o(1,5,2,p("हम सिर्फ़ तेरी", "हम"),p("इबादत करते हैं")),
                o(1,5,4,p("हम सिर्फ़ तुझसे", "हम"),p("मदद माँगते हैं")),
                o(2,13,10,p("उन बेवक़ूफ़ों की तरह", "की तरह")),
                o(2,13,11,p("ईमान ले आएँ")),
                o(2,13,9,p("क्या हम भी"),p("ईमान ले आएँ")),
                o(2,16,1,p("ये वही लोग हैं")),
                o(2,16,2,p("जिन्होंने")),
                o(2,23,7,p("अपने बंदे पर", "पर")),
                o(2,23,8,p("अपने बंदे")),
                o(2,24,8,p("जिसका")),
                o(2,24,9,p("जिसका ईंधन")),
                o(2,26,10,p("मच्छर या", "या"),p("किसी चीज़")),
                o(2,26,11,p("उससे बढ़कर")),
                o(2,26,35,p("और इसके ज़रिए वह सिर्फ़", "और"),p("सिर्फ़")),
                o(2,26,38,p("सिर्फ़")),
                o(2,28,10,p("वह तुम्हें"),p("ज़िंदा करेगा")),
                o(2,32,10,p("तू ही")),
                o(2,33,15,p("आसमानों"),p("ज़मीन की", "की")),
                o(2,33,21,p("तुम सामने लाते", "तुम"),p("छिपाते रहे हो", "रहे हो")),
                o(2,33,22,p("तुम सामने लाते", "तुम"),p("छिपाते रहे हो", "छिपाते")),
                o(2,37,9,p("वही")),
                o(2,40,12,p("और सिर्फ़ मुझसे")),
                o(2,40,13,p("सिर्फ़ मुझसे डरो", "मुझसे डरो")),
                o(2,41,18,p("सिर्फ़ मुझसे डरो", "मुझसे डरो")),
                o(2,49,9,p("वे तुम्हें", "वे"),p("क़त्ल करते थे")),
                o(2,49,11,p("वे तुम्हें", "वे"),p("और तुम्हारी औरतों", "और"),p("ज़िंदा छोड़ देते थे")),
                o(2,50,5,p("जब हमने तुम्हारे", "हमने"),p("और तुम्हें बचा लिया")),
                o(2,54,24,p("वही")),
                o(2,55,5,p("हम अल्लाह को", "हम"),p("मानेंगे")),
                o(2,57,4,p("और हमने तुम पर", "हमने"),p("और तुम्हारे लिए", "और"),p("उतारीं")),
                o(2,57,18,p("नुक़सान करते थे")),
                o(2,58,18,p("तुम्हारी गलतियाँ")),
                o(2,58,19,p("हम तुम्हारी", "हम"),p("और भलाई करने", "और"),p("और देंगे")),
                o(2,60,25,p("बिगाड़ फैलाते"),p("फिरो")),
                o(2,60,28,p("बिगाड़ फैलाते")),
                o(2,61,19,p("उसकी सब्ज़ियाँ", "उसकी"),p("ककड़ी")),
                o(2,61,20,p("उसकी सब्ज़ियाँ", "उसकी"),p("गेहूँ")),
                o(2,61,21,p("उसकी सब्ज़ियाँ", "उसकी"),p("मसूर")),
                o(2,61,22,p("उसकी सब्ज़ियाँ", "उसकी"),p("और प्याज़")),
                o(2,61,24,p("क्या तुम"),p("उस चीज़ के बदले", "के बदले"),p("लेना चाहते हो")),
                o(2,61,48,p("इनकार करते"),p("मार डालते थे", "थे")),
                o(2,61,51,p("और नबियों को", "और"),p("मार डालते थे")),
                o(2,61,58,p("उनकी नाफ़रमानी", "उनकी"),p("और हद से बढ़ते रहने")),
                o(2,62,16,p("उनका इनाम")),
                o(2,63,4,p("जब हमने तुमसे", "हमने"),p("और तुम्हारे ऊपर", "और"),p("उठाया")),
                o(2,64,10,p("अल्लाह की"),p("और रहमत")),
                o(2,68,18,p("बल्कि"),p("बीच की उम्र की हो")),
                o(2,68,19,p("बीच की")),
                o(2,72,10,p("तुम छिपा रहे थे")),
                o(2,75,9,p("सुनता था")),
                o(2,78,8,p("और वे सिर्फ़", "और"),p("सिर्फ़")),
                o(2,78,10,p("सिर्फ़")),
                o(2,80,23,p("या तुम अल्लाह", "तुम"),p("नहीं जानते", "जानते")),
                o(2,87,5,p("बेशक हमने मूसा", "हमने"),p("और उनके बाद", "और"),p("एक के बाद एक भेजे")),
                o(2,87,14,p("और हमने मरयम", "हमने"),p("और पाक रूह", "और"),p("उनकी मदद की")),
                o(2,89,13,p("जीत की दुआ माँगते थे")),
                o(2,93,4,p("जब हमने तुमसे", "हमने"),p("और तुम्हारे ऊपर", "और"),p("उठाया")),
                o(2,93,14,p("हमने सुना", "हमने"),p("लेकिन नहीं माना")),
                o(2,96,16,p("इतनी उम्र मिलना भी")),
                o(2,96,20,p("इतनी उम्र मिलना")),
                o(2,96,21,p("इतनी उम्र मिलना")),
                o(2,100,2,p("वे कोई वादा", "वे"),p("कोई वादा", "वादा"),p("करते हैं")),
                o(2,100,3,p("कोई वादा")),
                o(2,106,6,p("हम जिस आयत", "हम"),p("उसे भुलवा देते हैं")),
                o(2,106,7,p("हम जिस आयत", "हम"),p("लाते हैं")),
                o(2,107,7,p("आसमानों"),p("ज़मीन की", "की")),
                o(2,108,7,p("सवाल"),p("किए गए थे")),
                o(2,108,12,p("के बदले"),p("चुनता है")),
                o(2,112,9,p("उसका इनाम")),
                o(2,113,31,p("झगड़ते थे")),
                o(2,114,7,p("नाम लेने से")),
                o(2,114,8,p("नाम लेने से")),
                o(2,114,10,p("उसका नाम")),
                o(2,117,2,p("आसमानों"),p("ज़मीन को", "को")),
                o(2,121,2,p("जिन्हें हमने", "जिन्हें"),p("जिन्हें हमने", "हमने"),p("दी है")),
                o(2,127,12,p("तू ही")),
                o(2,128,15,p("तू ही")),
                o(2,129,14,p("तू ही")),
                o(2,132,12,p("इसलिए"),p("मरते दम तक"),p("रहना")),
                o(2,132,13,p("इसलिए"),p("मरते दम तक"),p("रहना")),
                o(2,132,14,p("इसलिए"),p("मरते दम तक"),p("रहना")),
                o(2,133,17,p("आपके ख़ुदा"),p("के ख़ुदा की इबादत", "की")),
                o(2,134,15,p("वे जो करते थे", "वे"),p("करते थे")),
                o(2,136,17,p("मूसा"),p("ईसा को", "को")),
                o(2,137,4,p("जिस पर", "जिस")),
                o(2,137,6,p("जिस पर")),
                o(2,139,14,p("सिर्फ़ उसी के लिए अपना दीन रखते हैं")),
                o(2,141,15,p("वे जो करते थे", "वे"),p("करते थे"))
        ));
    }

    @Test public void reviewedParaOneAndTwoWordBoundariesAtBothWidths() throws Exception {
        List<PhraseOracle> cases = List.of(
                o(1,4,1,p("वह"),p("का मालिक है")),
                o(2,57,6,p("मन्न नाम का मीठा खाना")),
                o(2,79,21,p("और जो वे कमाते", "और"),p("कमाते हैं, उसकी वजह से उनके लिए तबाही है", "तबाही है")),
                o(2,24,12,p("वह इनकार करने वालों", "वह"),p("तैयार की गई है")),
                o(2,29,6,p("में मौजूद")), o(2,29,7,p("ज़मीन में", "ज़मीन")),
                o(2,60,18,p("पानी पीने की अपनी जगह")),
                o(2,104,2,p("ईमान वालो", "वालो")), o(2,104,3,p("ईमान वालो", "ईमान")),
                o(2,198,16,p("मशअरे")), o(2,198,17,p("मशअरे-हराम","हराम")),
                o(2,212,19,p("बेहिसाब","बे")), o(2,212,20,p("बेहिसाब","हिसाब")),
                o(2,100,4,p("उसे ठुकरा देता है")),
                o(2,102,1,p("और वे उन बातों", "और वे"),p("पीछे लग गए"),
                        p("वे उन बातों के भी", "वे"),p("पीछे लगे")),
                o(2,148,5,p("तो तुम"),p("एक-दूसरे से आगे बढ़ने की कोशिश करो")),
                o(2,167,7,p("लौटने का एक और मौक़ा")),
                o(2,220,1,p("के बारे में।", "के बारे में")),
                o(2,236,23,p("यह ज़िम्मेदारी है")), o(2,241,4,p("यह ज़िम्मेदारी है")),
                o(2,105,6,p("किताब वालों", "वालों")), o(2,105,7,p("किताब वालों", "किताब")),
                o(2,144,13,p("मस्जिदे-हराम", "मस्जिदे")), o(2,144,14,p("मस्जिदे-हराम", "हराम")),
                o(2,148,7,p("जहाँ भी", "जहाँ")), o(2,148,8,p("जहाँ भी", "भी")),
                o(2,202,4,p("के बदले")),
                o(2,213,18,p("वे अलग-अलग थे")), o(2,213,19,p("जिन बातों पर", "पर")),
                o(2,233,38,p("रज़ामंदी")), o(2,233,39,p("आपसी")),
                o(2,235,5,p("तुम इशारे में कहो")), o(2,235,6,p("जो बात", "बात")),
                o(2,235,4,p("जो बात"),p("उसमें")), o(2,235,8,p("शादी के प्रस्ताव"))
        );
        for (int width : new int[]{360, 510}) verifyLiteralPhrases(cases, width);
    }

    @Test public void productionTapAndLinkedSpansForEveryJuzOneWord() throws Exception {
        verifyTraversal(1, 1, 2, 141, 148, 2522, 4, 510);
    }

    @Test public void productionTapAndLinkedSpansForEveryJuzOneWordAtNarrowWidth() throws Exception {
        verifyTraversal(1, 1, 2, 141, 148, 2522, 4, 360);
    }

    @Test public void reviewedJuzTwoPhrasesSelectTheirHindiWords() throws Exception {
        verifyLiteralPhrases(List.of(
                o(2,151,6,p("भेजा, जो", "जो"),p("पढ़कर सुनाता है")),
                o(2,163,4,p("कोई"),p("नहीं")),
                o(2,185,6,p("क़ुरआन"),p("यह लोगों", "यह")),
                o(2,187,33,p("जब तक"),p("न लगे", "न")),
                o(2,195,6,p("ख़ुद को"),p("डालो")),
                o(2,196,7,p("रोक दिए जाओ तो", "तो"),p("जो आसानी से मिल सके", "जो"),p("पेश करो")),
                o(2,210,16,p("लौटाए जाते हैं")),
                o(2,217,47,p("बेकार हो जाते हैं")),
                o(2,218,6,p("छोड़ा और", "और"),p("संघर्ष किया")),
                o(2,222,20,p("तुम्हें हुक्म दिया है")),
                o(2,233,11,p("और बच्चे के पिता", "और"),p("पिता पर", "पर"),p("इंतज़ाम करने की ज़िम्मेदारी है")),
                o(2,234,5,p("पत्नियाँ छोड़", "पत्नियाँ"),p("वे पत्नियाँ")),
                o(2,237,11,p("तो आधा दो")),
                o(2,239,3,p("तो पैदल"),p("नमाज़ पढ़ लो")),
                o(2,239,5,p("सवारी पर ही नमाज़ पढ़ लो")),
                o(2,250,3,p("जालूत"),p("के सामने")),
                o(2,252,4,p("जो हम"),p("पढ़कर सुनाते हैं"))
        ));
    }

    @Test public void productionTapsForEveryJuzTwoWord() throws Exception {
        verifyTraversal(2, 142, 2, 252, 111, 2579, 0, 510);
        verifyTraversal(2, 142, 2, 252, 111, 2579, 0, 360);
    }

    @Test public void paraOneAndTwoReportedReverseTargetsKeepPrimaryAndSharedWords() throws Exception {
        // Literal Arabic positions and Hindi anchors are independent of the generated owner arrays.
        int[][] refs = {{9,7,5},{20,25,22},{106,19,16},{109,33,30},{128,3,2},{143,19,13},
                {148,19,16},{177,20,22},{213,23,20},{235,4,6},{196,64,62},{229,33,34}};
        String[] anchors = {"ख़ुद को ही","कर सकता है","कर सकता है","कर सकता है","हम दोनों",
                "बस इसलिए","कर सकता है","माल से मोहब्बत","किताब पाए हुए लोग ही","जो बात",
                "नहीं रहते","देकर"};
        String[] fragments = {"ही","कर","कर","कर","दोनों","बस","कर","माल","ही","बात","रहते","देकर"};
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        int checks = 0;
        for (int width : new int[] {360,510}) for (int i = 0; i < refs.length; i++) {
            int[] ref = refs[i];Ayah ayah = ayah(2,ref[0]);List<ContentStore.Word> words = words(ayah);
            QuranText arabic = reader(ayah,words,(word,owner)->{},width);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context,arabic,words,
                    store.clauses(2,ref[0]),List.of(),new Appearance(),false,
                    (owner,word,fromArabic,hold)->owner.select(word,fromArabic,hold),
                    selection->fail("Unexpected details action"));
            assertNotNull(linked);TextView hindi = (TextView)privateField(linked,"translation");
            for (boolean expanded : new boolean[] {false,true}) for (boolean hold : new boolean[] {false,true}) {
                linked.clearSelection();if(expanded)linked.select(words.get(0),true,true);
                touchHindiFragment(hindi,anchors[i],fragments[i],hold,width);
                ContentStore.Word expected = words.get(ref[1]-1);
                assertSame("Independent primary target "+expected.id+" at "+width+" hold="+hold+" expanded="+expanded,
                        expected,privateField(linked,"selectedWord"));
                assertSame(expected,linked.detailsSelection().words.get(0));
                // The old owner remains a shared highlight for its contribution to the same phrase.
                linked.select(words.get(ref[2]-1),true,true);
                int from = hindiFragmentStart(hindi,anchors[i],fragments[i]);
                Set<Integer> expectedCharacters = new HashSet<>();
                addMeaningCharacters(expectedCharacters,hindi.getText().toString(),from,from+fragments[i].length());
                assertTrue("Shared owner retained at 2:"+ref[0]+" w"+ref[2],selectedHindiCharacters(linked).containsAll(expectedCharacters));
                checks++;
            }
            linked.clearSelection();
        }
        assertEquals(96,checks);
        System.out.println("Independent Para 1/2 reverse targets: 12 literal repairs, 96 real taps/holds at both widths and layouts, with shared owners retained.");
    }

    @Test public void groupDetailsKeepFullHindiSelectionAndExactArabicMembers() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        int[][] coordinates = {{22,14,15}, {60,11,12}, {229,11,12}};
        String[] anchors = {"फल", "बारह", "वापस लेना"};
        String[] fragments = {"फल", "बारह", "वापस"};
        int checks = 0;
        for (int width : new int[] {360,510}) for (int index = 0; index < coordinates.length; index++) {
            int[] ref = coordinates[index];
            Ayah ayah = ayah(2,ref[0]);
            List<ContentStore.Word> words = words(ayah);
            QuranText arabic = reader(ayah,words,(word,owner)->{},width);
            AtomicReference<LinkedAyahTranslation.DetailsSelection> opened = new AtomicReference<>();
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context,arabic,words,
                    store.clauses(2,ref[0]),List.of(),new Appearance(),false,
                    (owner,word,fromArabic,hold)->owner.select(word,fromArabic,hold),opened::set);
            assertNotNull(linked);
            TextView hindi = (TextView) privateField(linked,"translation");
            TextView details = (TextView) privateField(linked,"details");
            for (boolean expanded : new boolean[] {false,true}) {
                linked.clearSelection();
                if (expanded) linked.select(words.get(ref[2]-1),true,true);
                touchHindiFragment(hindi,anchors[index],fragments[index],true,width);
                assertEquals("A Hindi hold exposes details",TextView.VISIBLE,details.getVisibility());
                assertTrue(details.performClick());
                LinkedAyahTranslation.DetailsSelection group = opened.get();
                assertEquals("The complete source phrase survives Understand More",2,group.words.size());
                assertEquals("Q:2:"+ref[0]+":W:"+ref[1],group.words.get(0).id);
                assertEquals("Q:2:"+ref[0]+":W:"+ref[2],group.words.get(1).id);
                assertEquals("Group keeps its authored Hindi, rather than its first member's gloss",anchors[index],group.contextMeaning);
                assertFalse(group.teacherNote.isEmpty());
                for (int position = ref[1]; position <= ref[2]; position++) {
                    ContentStore.Word member = words.get(position-1);
                    linked.select(member,true,true);
                    details.performClick();
                    assertEquals("An Arabic member must not inherit the prior Hindi group",1,opened.get().words.size());
                    assertSame("Notes and Recall actions receive the exact member ID",member,opened.get().words.get(0));
                    checks++;
                }
                // Re-opening an unrelated word after a pinned phrase must not reuse its first member.
                linked.select(words.get(0),true,true);
                details.performClick();
                assertSame(words.get(0),opened.get().words.get(0));
                linked.clearSelection();
                assertNull(linked.detailsSelection());
            }
        }
        System.out.println("Group details: 12 real Hindi holds across both widths/layouts; " + checks + " exact Arabic member actions; stale selection cleared.");
        int groups = 0, members = 0;
        for (int surah = 1; surah <= 2; surah++) for (int number = 1; number <= (surah==1?7:252); number++) {
            List<ReadingAlignment.Clause> clauses = store.clauses(surah,number);
            boolean hasGroup = clauses.stream().anyMatch(c->c.links.stream().anyMatch(l->l.firstWord<l.lastWord));
            if(!hasGroup)continue;
            Ayah ayah = ayah(surah,number);List<ContentStore.Word> body = words(ayah);
            body.removeIf(word->word.position<1);
            QuranText arabic = reader(ayah,body,(word,owner)->{},510);
            AtomicReference<LinkedAyahTranslation.DetailsSelection> opened = new AtomicReference<>();
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context,arabic,body,clauses,List.of(),new Appearance(),false,
                    (owner,word,fromArabic,hold)->owner.select(word,fromArabic,hold),opened::set);
            TextView details = (TextView)privateField(linked,"details");
            for(ReadingAlignment.Clause clause:clauses)for(ReadingAlignment.Link link:clause.links){
                if(link.firstWord==link.lastWord)continue;
                linked.select(body.get(link.firstWord-1),false,true);details.performClick();
                assertEquals(ayah.id+" full phrase width",link.lastWord-link.firstWord+1,opened.get().words.size());
                for(int position=link.firstWord;position<=link.lastWord;position++){
                    ContentStore.Word member=body.get(position-1);
                    assertSame(member,opened.get().words.get(position-link.firstWord));
                    members++;
                }
                groups++;
            }
            linked.clearSelection();
        }
        assertEquals("All previously reported tappable multiword groups are covered",144,groups);
        System.out.println("Complete Para 1/2 group-detail traversal: "+groups+" groups and "+members+" retained member identities.");
    }

    private static Context contextWithContentAssets() throws Exception {
        Context context = contextWithAssets();
        Path pack = Files.createTempFile("aaris-source-pack-", ".apk");
        try (ZipOutputStream out = new ZipOutputStream(Files.newOutputStream(pack))) {
            for (String path : List.of("quran.sqlite","content-manifest.json")) {
                out.putNextEntry(new ZipEntry("assets/"+path));
                Files.copy(REPO.resolve("app/src/main/assets/"+path),out);
                out.closeEntry();
            }
        }
        Method add = android.content.res.AssetManager.class.getDeclaredMethod("addAssetPath",String.class);
        add.setAccessible(true);
        assertTrue((Integer)add.invoke(context.getAssets(),pack.toString()) > 0);
        pack.toFile().deleteOnExit();
        return context;
    }

    @Test public void reviewedHindiDetailsAndRecallShareAuthoredMeaningsAndScopedSources() throws Exception {
        try (ContentStore content = new ContentStore(contextWithContentAssets())) {
            int count = 0;
            Set<String> spans = new HashSet<>();
            for (int surah = 1; surah <= 2; surah++) for (int ayah = 1; ayah <= (surah==1?7:252); ayah++) {
                for (ContentStore.Word word : content.words("Q:"+surah+":"+ayah)) {
                    if (word.position < 1) continue;
                    assertTrue("Every reviewed individual word is available: "+word.id,word.hasGloss("hi"));
                    assertTrue("Authored meanings retain Aaris attribution: "+word.id,word.usesAuthoredHindi("hi"));
                    assertEquals("आसान हिंदी · Aaris",word.glossAttribution("hi"));
                    assertFalse(word.id,word.gloss("hi").contains("[["));
                    assertFalse(word.id,word.gloss("hi").contains("तुम शुक्र अदा को"));
                    for (ContentStore.SourceGlossSpan span : content.sourceGlossSpans(word,"hi")) {
                        assertTrue(span.firstWord < span.lastWord);
                        assertTrue(span.firstWord <= word.position && span.lastWord >= word.position);
                        assertFalse(span.arabic.isEmpty());assertFalse(span.gloss.isEmpty());
                        spans.add(word.ayahId+":"+span.firstWord+":"+span.lastWord);
                    }
                    count++;
                }
            }
            assertEquals(5101,count);
            assertEquals("27 negations and one explicit after-what source phrase",28,spans.size());
            ContentStore.Word negative = content.word("Q:2:190:W:11");
            ContentStore.Word verb = content.word("Q:2:190:W:12");
            assertEquals("नहीं",negative.gloss("hi"));
            assertEquals("पसंद करता",verb.gloss("hi"));
            assertNull("The full negative phrase is not an isolated-verb source gloss",verb.sourceGloss("hi"));
            ContentStore.SourceGlossSpan phrase = content.sourceGlossSpans(verb,"hi").get(0);
            assertEquals(11,phrase.firstWord);assertEquals(12,phrase.lastWord);
            assertEquals("नहीं पसंद करता",phrase.gloss);
            ContentStore.Word typo = content.word("Q:2:185:W:44");
            assertEquals("Source archive stays unchanged", "तुम शुक्र अदा को",typo.hi);
            assertEquals("Primary detail and Recall use reviewed Hindi", "शुक्र करो",typo.gloss("hi"));
            for (int position : new int[] {3,4}) {
                ContentStore.Word member = content.word("Q:2:181:W:"+position);
                assertTrue(member.hasGloss("hi"));assertFalse(member.hasGloss("en"));
                assertNull(member.sourceGloss("hi"));assertNull(member.sourceGloss("en"));
                for (String lang : List.of("hi","en","ur")) {
                    List<ContentStore.SourceGlossSpan> sources = content.sourceGlossSpans(member,lang);
                    assertEquals(1,sources.size());assertEquals(3,sources.get(0).firstWord);assertEquals(4,sources.get(0).lastWord);
                }
                assertTrue("A missing individual English gloss must not crash related-context lookup",content.related(member).isEmpty());
            }
            assertEquals("उसने उसे सुना",content.word("Q:2:181:W:5").gloss("hi"));
            System.out.println("Verified 5,101 authored Hindi word meanings, 28 explicitly scoped Hindi source phrases, source typo preservation, and 2:181 details without shifted identities.");
        }
    }

    @Test public void placeholdersAndPhraseScopedSourceCannotBecomeIndividualRecallAnswers() {
        for (String value : new String[] {null,"","  ","[[MISSING]]","  [[MISSING]]  "}) {
            try (MatrixCursor cursor = new MatrixCursor(WORD_COLUMNS)) {
                cursor.addRow(new Object[] {"Q:2:22:W:14","Q:2:22",14,0,1,"مِنَ","من",value,value,value,null,"source","SOURCE_ALIGNED"});
                cursor.moveToFirst();ContentStore.Word word = new ContentStore.Word(cursor);
                for (String lang : List.of("hi","en","ur")) {
                    assertFalse(word.hasGloss(lang));assertNull(word.sourceGloss(lang));
                    assertFalse(word.gloss(lang).contains("[[MISSING]]"));
                }
                assertEquals("इस शब्द का अलग हिंदी अर्थ अभी उपलब्ध नहीं है।",word.gloss("hi"));
            }
        }
        try (MatrixCursor cursor = new MatrixCursor(WORD_COLUMNS)) {
            cursor.addRow(new Object[] {"Q:2:181:W:3","Q:2:181",3,0,1,"بَعْدَ","بعد","after what","बाद इसके","بعد اس کے",null,"source","SOURCE_ALIGNED_PHRASE_TEXT_ONLY"});
            cursor.moveToFirst();ContentStore.Word word = new ContentStore.Word(cursor);
            for (String lang : List.of("hi","en","ur")) assertFalse(word.hasGloss(lang));
        }
    }

    private static int hindiFragmentStart(TextView view, String anchor, String fragment) {
        String text = view.getText().toString();
        int first = text.indexOf(anchor);
        assertTrue("Independent focused Hindi anchor is present: " + anchor, first >= 0);
        assertEquals("Independent focused Hindi anchor is unique", -1, text.indexOf(anchor, first + 1));
        int within = anchor.indexOf(fragment);
        assertTrue("Focused fragment is in the literal anchor", within >= 0);
        return first + within;
    }

    private static void assertHindiFragment(LinkedAyahTranslation linked, TextView view,
            String anchor, String fragment) throws Exception {
        int start = hindiFragmentStart(view, anchor, fragment);
        Set<Integer> expected = new HashSet<>();
        addMeaningCharacters(expected, view.getText().toString(), start, start + fragment.length());
        assertEquals("Only " + fragment + " is selected", expected, selectedHindiCharacters(linked));
    }

    private static void touchHindiFragment(TextView view, String anchor, String fragment, boolean hold) {
        touchHindiFragment(view, anchor, fragment, hold, 510);
    }

    private static void touchHindiFragment(TextView view, String anchor, String fragment, boolean hold, int readerWidth) {
        int start = hindiFragmentStart(view, anchor, fragment), end = start + fragment.length();
        int width = MeasureSpec.makeMeasureSpec(readerWidth, MeasureSpec.EXACTLY);
        view.measure(width, MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
        view.layout(0, 0, view.getMeasuredWidth(), view.getMeasuredHeight());
        Layout layout = view.getLayout();
        int line = layout.getLineForOffset(start);
        assertEquals("The focused Hindi fragment stays on one visible line", line, layout.getLineForOffset(end - 1));
        float right = layout.getLineForOffset(end) == line ? layout.getPrimaryHorizontal(end) : layout.getLineRight(line);
        float left = layout.getPrimaryHorizontal(start);
        assertTrue("The focused Hindi fragment has visible width", right > left);
        float x = (left + right) / 2f + view.getTotalPaddingLeft();
        float y = (layout.getLineTop(line) + layout.getLineBottom(line)) / 2f + view.getTotalPaddingTop();
        long time = SystemClock.uptimeMillis();
        MotionEvent down = MotionEvent.obtain(time, time, MotionEvent.ACTION_DOWN, x, y, 0);
        view.dispatchTouchEvent(down);
        down.recycle();
        if (hold) {
            org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idleFor(
                    java.time.Duration.ofMillis(android.view.ViewConfiguration.getLongPressTimeout()
                            + android.view.ViewConfiguration.getTapTimeout() + 25L));
        }
        MotionEvent up = MotionEvent.obtain(time, hold ? SystemClock.uptimeMillis() : time + 35,
                MotionEvent.ACTION_UP, x, y, 0);
        view.dispatchTouchEvent(up);
        up.recycle();
    }

    @Test public void juzThreeAdjacentHindiPartsAndHoldKeepExactTargets() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(3, 13);
        List<ContentStore.Word> words = words(ayah);
        QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), 510);
        LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                store.clauses(3, 13), List.of(), theme, false,
                (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                word -> fail("Unexpected details " + word.words.get(0).id));
        assertNotNull(linked);
        TextView hindi = (TextView) privateField(linked, "translation");
        String anchor = "बेशक इसमें देखने";
        // The Hindi compound इसमें reverses the Arabic order: 25 = فِى, 26 = ذَٰلِكَ.
        // These expectations come from the literal sentence and Arabic, not span owner arrays.
        for (boolean expanded : new boolean[] {false, true}) {
            linked.clearSelection();
            if (expanded) linked.select(words.get(18), true, false);
            touchHindiFragment(hindi, anchor, "में", false);
            ContentStore.Word selected = (ContentStore.Word) privateField(linked, "selectedWord");
            assertNotNull("में selects a word", selected);
            assertEquals("में stays on its own Arabic word; expanded=" + expanded, "Q:3:13:W:25", selected.id);
            assertHindiFragment(linked, hindi, anchor, "में");
            touchHindiFragment(hindi, anchor, "इस", false);
            selected = (ContentStore.Word) privateField(linked, "selectedWord");
            assertNotNull("इस selects a word", selected);
            assertEquals("इस stays on its own adjacent Arabic word; expanded=" + expanded, "Q:3:13:W:26", selected.id);
            assertHindiFragment(linked, hindi, anchor, "इस");
            touchHindiFragment(hindi, "इसमें देखने", " ", false);
            assertSame("Adjacent whitespace must not select either neighbor", selected, privateField(linked, "selectedWord"));

            linked.clearSelection();
            touchHindiFragment(hindi, "इसमें देखने", " ", false);
            assertNull("Whitespace from a clear selection remains unselected", privateField(linked, "selectedWord"));
            if (expanded) linked.select(words.get(18), true, false);
            touchHindiFragment(hindi, anchor, "में", true);
            selected = (ContentStore.Word) privateField(linked, "selectedWord");
            assertNotNull("Holding में selects a word", selected);
            assertEquals("Holding में keeps the exact word; expanded=" + expanded, "Q:3:13:W:25", selected.id);
            assertEquals("Holding pins the selection", true, privateField(linked, "pinned"));
            assertEquals("Holding exposes the details action", TextView.VISIBLE,
                    ((TextView) privateField(linked, "details")).getVisibility());
            assertHindiFragment(linked, hindi, anchor, "में");
        }
        linked.clearSelection();
    }

    @Test public void reviewedJuzThreeLiteralTargetsKeepCompleteContext() throws Exception {
        // Two cross-reviewers wrote these literal expectations from Arabic and the
        // original Hindi prose, before checking the final mappings. Every changed
        // significant-character selection and retained donor controls are included.
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(List.of(
                o(2,256,21,p("जो टूट नहीं सकता","जो")),
                o(2,259,41,p("वे नहीं बदली हैं","नहीं")),
                o(2,259,42,p("वे नहीं बदली हैं","वे"),p("वे नहीं बदली हैं","बदली हैं")),
                o(2,265,23,p("तो हल्की फुहार ही काफ़ी है","तो हल्की फुहार ही काफ़ी है")),
                o(2,266,14,p("उसमें उसके लिए हर फल में से कुछ हो","उसके लिए"),p("उसमें उसके लिए हर फल में से कुछ हो","हो")),
                o(2,266,16,p("हर फल में से कुछ हो","में से"),p("हर फल में से कुछ हो","कुछ")),
                o(2,270,2,p("और जो भी ख़र्च तुम करो","ख़र्च"),p("और जो भी ख़र्च तुम करो","तुम"),p("और जो भी ख़र्च तुम करो","करो")),
                o(2,270,6,p("और जो भी ख़र्च तुम करो","तुम"),p("या कोई मन्नत मानो","मन्नत मानो")),
                o(2,270,7,p("या कोई मन्नत मानो","कोई मन्नत")),
                o(2,270,8,p("या कोई मन्नत मानो","कोई मन्नत")),
                o(2,271,7,p("और अगर उन्हें छिपाओ","उन्हें छिपाओ")),
                o(2,271,8,p("और अगर उन्हें छिपाओ","उन्हें"),p("और ज़रूरतमंदों को दो","और"),p("को दो","दो")),
                o(2,272,14,p("और तुम सिर्फ़ अल्लाह की ख़ुशी पाने के लिए ख़र्च करते हो","और"),p("और तुम सिर्फ़ अल्लाह की ख़ुशी पाने के लिए ख़र्च करते हो","सिर्फ़")),
                o(2,275,10,p("जिसे शैतान अपने छूने से पागल कर दे","जिसे"),p("जिसे शैतान अपने छूने से पागल कर दे","पागल कर दे")),
                o(2,275,26,p("तो जिसके रब की ओर से सीख","तो जिसके")),
                o(2,275,30,p("तो जिसके रब की ओर से सीख","जिसके रब")),
                o(2,282,26,p("और जिस पर क़र्ज़ है, वह बोलकर लिखवाए","जिस पर")),
                o(2,282,38,p("फिर अगर जिस पर क़र्ज़ है, वह कम समझ वाला","जिस पर")),
                o(2,282,52,p("और अपने मर्दों में से दो गवाह बना लो","और"),p("और अपने मर्दों में से दो गवाह बना लो","गवाह बना लो")),
                o(2,282,53,p("और अपने मर्दों में से दो गवाह बना लो","दो गवाह")),
                o(2,282,70,p("तो दूसरी उसे याद दिला दे","दूसरी")),
                o(2,282,71,p("तो दूसरी उसे याद दिला दे","उसे")),
                o(2,284,14,p("अपने मन में जो है उसे ज़ाहिर करो या छिपाओ","उसे"),p("अपने मन में जो है उसे ज़ाहिर करो या छिपाओ","छिपाओ")),
                o(2,286,5,p("उसकी ताक़त से बढ़कर","उसकी ताक़त से बढ़कर")),
                o(2,286,6,p("उसकी ताक़त से बढ़कर","उसकी ताक़त से बढ़कर")),
                o(2,286,38,p("जिसके लिए हममें ताक़त नहीं","जिसके लिए")),
                o(2,286,40,p("और हमारी ग़लतियाँ माफ़ कर दे","हमारी ग़लतियाँ")),
                o(3,5,2,p("अल्लाह से ज़मीन","अल्लाह")),
                o(3,5,5,p("अल्लाह से ज़मीन","अल्लाह से")),
                o(3,7,15,p("तो जिनके दिलों में टेढ़ापन","जिनके")),
                o(3,7,17,p("तो जिनके दिलों में टेढ़ापन","जिनके दिलों")),
                o(3,7,23,p("उनका मक़सद उलझन फैलाना","उनका मक़सद")),
                o(3,7,25,p("उनका मक़सद उलझन फैलाना और उनका मतलब निकालना होता है","मक़सद"),p("उनका मक़सद उलझन फैलाना और उनका मतलब निकालना होता है","और"),p("उनका मक़सद उलझन फैलाना और उनका मतलब निकालना होता है","होता है")),
                o(3,8,9,p("अपनी ओर से हमें रहमत दे","हमें")),
                o(3,8,10,p("अपनी ओर से हमें रहमत दे","से")),
                o(3,8,11,p("अपनी ओर से हमें रहमत दे","अपनी ओर")),
                o(3,13,5,p("उन दो दलों में एक निशानी थी","में")),
                o(3,13,10,p("अल्लाह की राह में लड़ रहा था","में")),
                o(3,13,25,p("बेशक इसमें देखने-समझने वालों के लिए बड़ी सीख है","में")),
                o(3,13,26,p("बेशक इसमें देखने-समझने वालों के लिए बड़ी सीख है","इस")),
                o(3,19,6,p("और जिन्हें किताब दी गई","और"),p("आ जाने के बाद ही आपस की","ही")),
                o(3,19,11,p("आ जाने के बाद ही आपस की","ही")),
                o(3,22,2,p("यही लोग हैं जिनके काम दुनिया","जिनके")),
                o(3,22,4,p("यही लोग हैं जिनके काम दुनिया","जिनके काम")),
                o(3,24,13,p("और जो झूठ वे गढ़ते रहे","जो झूठ"),p("उनके दीन के बारे में उसी ने उन्हें धोखे में डाल दिया","उसी ने")),
                o(3,24,14,p("जो झूठ वे गढ़ते रहे","रहे")),
                o(3,24,15,p("जो झूठ वे गढ़ते रहे","झूठ"),p("जो झूठ वे गढ़ते रहे","वे गढ़ते रहे")),
                o(3,29,8,p("जो है उसे छिपाओ या ज़ाहिर करो","उसे"),p("जो है उसे छिपाओ या ज़ाहिर करो","ज़ाहिर करो")),
                o(3,29,9,p("अल्लाह उसे जानता है","उसे जानता है")),
                o(3,30,15,p("वह चाहेगा कि काश उसके","काश")),
                o(3,30,16,p("वह चाहेगा कि काश उसके","कि")),
                o(3,30,17,p("उसके और उस बुराई के बीच","उसके"),p("उसके और उस बुराई के बीच","बीच")),
                o(3,30,18,p("उसके और उस बुराई के बीच","और उस बुराई के बीच")),
                o(3,30,19,p("बहुत लंबी दूरी होती","दूरी होती")),
                o(3,30,20,p("बहुत लंबी दूरी होती","बहुत लंबी")),
                o(3,38,8,p("अपनी ओर से मुझे अच्छी औलाद दे","मुझे")),
                o(3,38,9,p("अपनी ओर से मुझे अच्छी औलाद दे","से")),
                o(3,38,10,p("अपनी ओर से मुझे अच्छी औलाद दे","अपनी ओर")),
                o(3,55,27,p("तब मैं तुम्हारे बीच उन बातों का फ़ैसला करूँगा","उन बातों का"),p("जिन पर तुम अलग-अलग राय रखते थे","जिन")),
                o(3,55,29,p("जिन पर तुम अलग-अलग राय रखते थे","जिन पर")),
                o(3,56,4,p("मैं उन्हें दुनिया और आख़िरत में सख़्त सज़ा दूँगा","मैं उन्हें"),p("मैं उन्हें दुनिया और आख़िरत में सख़्त सज़ा दूँगा","सज़ा दूँगा")),
                o(3,56,5,p("सख़्त सज़ा दूँगा","सज़ा")),
                o(3,64,8,p("जो हमारे और तुम्हारे बीच बराबर है","जो हमारे"),p("जो हमारे और तुम्हारे बीच बराबर है","बीच")),
                o(3,64,9,p("जो हमारे और तुम्हारे बीच बराबर है","और तुम्हारे बीच")),
                o(3,91,15,p("भले ही उसे देकर वह अपनी रिहाई चाहे","देकर वह अपनी रिहाई चाहे")),
                o(3,91,16,p("भले ही उसे देकर वह अपनी रिहाई चाहे","उसे देकर"))
        ), width);
    }

    @Test public void productionTapsForEveryJuzThreeWord() throws Exception {
        verifyTraversal(2, 253, 3, 92, 126, 2622, 4, 510);
        verifyTraversal(2, 253, 3, 92, 126, 2622, 4, 360);
    }

    @Test public void juzFourHindiBoundaryTapsAndHoldKeepExactTargets() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(3, 101);
        List<ContentStore.Word> words = words(ayah);
        for (int width : new int[] {510, 360}) {
            QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(3, 101), List.of(), theme, false,
                    (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                    word -> fail("Unexpected details " + word.words.get(0).id));
            assertNotNull(linked);
            TextView hindi = (TextView) privateField(linked, "translation");
            String anchor = "तो उसे सचमुच";
            for (boolean expanded : new boolean[] {false, true}) {
                linked.clearSelection();
                if (expanded) linked.select(words.get(10), true, false);
                touchHindiFragment(hindi, anchor, "तो", false, width);
                ContentStore.Word selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull("तो selects its Arabic particle", selected);
                assertEquals("तो selects فَقَدْ at " + width + "; expanded=" + expanded,
                        "Q:3:101:W:13", selected.id);
                Set<Integer> expected = new HashSet<>();
                for (String fragment : new String[] {"तो", "सचमुच"}) {
                    int start = hindiFragmentStart(hindi, anchor, fragment);
                    addMeaningCharacters(expected, hindi.getText().toString(), start, start + fragment.length());
                }
                assertEquals("The emphatic particle selects both तो and सचमुच", expected, selectedHindiCharacters(linked));
                touchHindiFragment(hindi, anchor, "उसे", false, width);
                selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull(selected);
                assertEquals("The neighboring correlative keeps its primary owner", "Q:3:101:W:10", selected.id);
                touchHindiFragment(hindi, anchor, " ", false, width);
                assertSame("Whitespace keeps the previous selection", selected, privateField(linked, "selectedWord"));
                linked.clearSelection();
                touchHindiFragment(hindi, anchor, " ", false, width);
                assertNull("Whitespace alone selects nothing", privateField(linked, "selectedWord"));
                if (expanded) linked.select(words.get(10), true, false);
                touchHindiFragment(hindi, anchor, "तो", true, width);
                selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull(selected);
                assertEquals("Holding तो keeps the exact Arabic particle", "Q:3:101:W:13", selected.id);
                assertEquals("Holding pins the selection", true, privateField(linked, "pinned"));
                assertEquals(TextView.VISIBLE, ((TextView) privateField(linked, "details")).getVisibility());
                assertEquals(expected, selectedHindiCharacters(linked));
            }
            linked.clearSelection();
        }
    }

    @Test public void reviewedJuzFourLiteralTargetsKeepCompleteContext() throws Exception {
        // Independently authored from the Arabic and existing Hindi by the three
        // segment reviewers, then cross-reviewed; not derived from link arrays.
        var authored = new org.json.JSONArray(Files.readString(REPO.resolve(
                "docs/easy-hindi-reviews/juz-04-focused-audit-2026-12-05/literal-cases.json")));
        List<PhraseOracle> cases = new ArrayList<>();
        for (int i = 0; i < authored.length(); i++) {
            JSONObject value = authored.getJSONObject(i);
            var pieces = value.getJSONArray("pieces");
            List<ExpectedPiece> expected = new ArrayList<>();
            for (int j = 0; j < pieces.length(); j++) {
                JSONObject piece = pieces.getJSONObject(j);
                expected.add(p(piece.getString("anchor"), piece.getString("text")));
            }
            cases.add(new PhraseOracle(value.getInt("surah"), value.getInt("ayah"),
                    value.getInt("word"), expected));
        }
        assertEquals("Recorded independent Para 4 examples", 85, cases.size());
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(cases, width);
    }

    @Test public void juzFourReviewedBaseMeaningsStayVisibleOnTheirExactWords() throws Exception {
        record MeaningCase(int surah, int ayah, int position, String base, String phrase, String note) {}
        // Literal reviewed expectations distinguish individual meanings from valid
        // Hindi idioms and shared phrase renderings.
        List<MeaningCase> cases = List.of(
                new MeaningCase(3,101,3,"जबकि तुम","जबकि तुम्हें","एक ही तुम्हें में दोनों का व्यक्ति-संबंध"),
                new MeaningCase(3,151,8,"उन्होंने साझी ठहराया","उन्होंने पूजा","इस शब्द का अर्थ साझी ठहराना है"),
                new MeaningCase(3,159,1,"तो … के कारण","तो … से","अल्लाह की रहमत के कारण नरमी मिली"),
                new MeaningCase(3,180,24,"विरासत","सब कुछ आख़िर","इस शब्द का मूल अर्थ विरासत है"),
                new MeaningCase(3,195,2,"उनके लिए / उन्हें","उनकी","لَهُمْ का अर्थ उनके लिए या उन्हें है"),
                new MeaningCase(4,4,11,"अपने मन से / अपनी रज़ामंदी से","अपनी ख़ुशी से","मन की अपनी रज़ामंदी"),
                new MeaningCase(4,5,2,"तुम दो / हवाले करो","हवाले करो","मत अलग अरबी शब्द से आता है"),
                new MeaningCase(4,12,53,"जिसका माल विरासत में मिले","विरासत हो","मरने वाले का माल विरासत में मिले"),
                new MeaningCase(4,16,9,"उन दोनों से","उनका","यह दोनों की ओर इशारा करता है"),
                new MeaningCase(4,23,31,"तुम हो","तुमने पति-पत्नी का संबंध बनाया था","होना का सहायक क्रियारूप"),
                new MeaningCase(4,23,32,"तुमने प्रवेश किया","तुमने पति-पत्नी का संबंध बनाया","बीवी के साथ पति-पत्नी का संबंध"));
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (MeaningCase oracle : cases) {
            Ayah ayah = ayah(oracle.surah, oracle.ayah);
            List<ContentStore.Word> words = words(ayah);
            ContentStore.Word word = words.stream().filter(w -> w.position == oracle.position && w.id.contains(":W:")).findFirst().orElseThrow();
            QuranText view = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), 510);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, view, words,
                    store.clauses(oracle.surah, oracle.ayah), List.of(), theme, false,
                    (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                    w -> fail("Unexpected details " + w.words.get(0).id));
            assertNotNull(word.id, linked);
            Layout layout = view.getLayout();
            int first = start(ayah, word), line = layout.getLineForOffset(first);
            int last = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            RectF bounds = new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, first, last, line, bounds));
            assertTrue(word.id, tap(view, line, bounds.centerX()));
            assertEquals("Exact tapped Arabic member", word.id,
                    ((ContentStore.Word) privateField(linked, "selectedWord")).id);
            TextView note = (TextView) privateField(linked, "note");
            assertEquals(word.id, TextView.VISIBLE, note.getVisibility());
            String visible = note.getText().toString();
            assertTrue(word.id + " must show its reviewed base; actual=" + visible,
                    visible.lines().anyMatch(value -> value.equals("आम अर्थ: " + oracle.base)));
            assertTrue(word.id + " must explain the reviewed context; actual=" + visible, visible.contains(oracle.note));
            String gloss = ((TextView) privateField(linked, "gloss")).getText().toString();
            assertTrue(word.id + " must show its reviewed context/sentence meaning; actual=" + gloss, gloss.endsWith(oracle.phrase));
            linked.clearSelection();
        }
        System.out.println("Independent Para 4 base and context examples checked: " + cases.size());
    }

    @Test public void productionTapsForEveryJuzFourWord() throws Exception {
        verifyTraversal(3, 93, 4, 23, 131, 2506, 4, 510);
        verifyTraversal(3, 93, 4, 23, 131, 2506, 4, 360);
    }

    @Test public void juzFiveAdjacentHindiPartsAndHoldKeepExactTargets() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(4, 24);
        List<ContentStore.Word> words = words(ayah);
        // Independent Arabic/Hindi reading: فَمَا (22) = फिर जिस; بِهِۦ (24) = से.
        // In the Hindi compound जिससे, nearest-caret routing can confuse these neighbors.
        for (int width : new int[] {360, 510}) {
            QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(4, 24), List.of(), theme, false,
                    (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                    word -> fail("Unexpected details " + word.words.get(0).id));
            assertNotNull(linked);
            TextView hindi = (TextView) privateField(linked, "translation");
            TextView gloss = (TextView) privateField(linked, "gloss");
            for (boolean expanded : new boolean[] {false, true}) {
                linked.clearSelection();
                if (expanded) linked.select(words.get(22), true, false);
                touchHindiFragment(hindi, "जिससे तुम शादी", "से", false, width);
                ContentStore.Word selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull("से selects a word", selected);
                assertEquals("से keeps its independently identified Arabic word at " + width
                        + " px; expanded=" + expanded, "Q:4:24:W:24", selected.id);
                assertHindiFragment(linked, hindi, "जिससे तुम शादी", "से");
                assertTrue("The visible popup for بِهِۦ is से", gloss.getText().toString().endsWith("से"));
                assertEquals("The word's teaching note opens on tap", TextView.VISIBLE,
                        ((TextView) privateField(linked, "note")).getVisibility());

                touchHindiFragment(hindi, "जिससे तुम शादी", "जिस", false, width);
                selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull("जिस selects a word", selected);
                assertEquals("जिस keeps the adjacent Arabic word", "Q:4:24:W:22", selected.id);
                Set<Integer> expected = new HashSet<>();
                int first = hindiFragmentStart(hindi, "फिर उनमें से", "फिर");
                int second = hindiFragmentStart(hindi, "जिससे तुम शादी", "जिस");
                addMeaningCharacters(expected, hindi.getText().toString(), first, first + "फिर".length());
                addMeaningCharacters(expected, hindi.getText().toString(), second, second + "जिस".length());
                assertEquals("فَمَا highlights both फिर and जिस, without से", expected, selectedHindiCharacters(linked));
                assertTrue("The neighboring popup stays फिर जिस", gloss.getText().toString().endsWith("फिर जिस"));
                touchHindiFragment(hindi, "जिससे तुम", " ", false, width);
                assertSame("Adjacent whitespace keeps the existing selection", selected, privateField(linked, "selectedWord"));

                linked.clearSelection();
                touchHindiFragment(hindi, "जिससे तुम", " ", false, width);
                assertNull("Whitespace from no selection stays unselected", privateField(linked, "selectedWord"));
                if (expanded) linked.select(words.get(22), true, false);
                touchHindiFragment(hindi, "जिससे तुम शादी", "से", true, width);
                selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull("Holding से selects a word", selected);
                assertEquals("Holding से keeps its exact Arabic word", "Q:4:24:W:24", selected.id);
                assertEquals("Holding pins the selection", true, privateField(linked, "pinned"));
                assertEquals("Holding exposes the details action", TextView.VISIBLE,
                        ((TextView) privateField(linked, "details")).getVisibility());
                assertHindiFragment(linked, hindi, "जिससे तुम शादी", "से");
                assertTrue("Holding keeps the visible popup से", gloss.getText().toString().endsWith("से"));
            }
            linked.clearSelection();
        }
    }

    @Test public void juzFiveRoutingKeepsNeighboringRangesUnchanged() throws Exception {
        // Keep the earlier reviewed boundaries and the first unreviewed ayah on their intended routes.
        for (int[] ref : new int[][] {{4, 23, 1}, {4, 24, 1}, {4, 147, 1}, {4, 148, 1}, {4, 176, 1}, {5, 1, 1}, {5, 81, 1}, {5, 82, 1}, {6, 110, 1}, {6, 111, 1}, {6, 165, 1}, {7, 1, 1}, {7, 87, 1}, {7, 88, 1}, {7, 206, 1}, {8, 1, 1}, {8, 40, 1}, {8, 41, 1}, {8, 75, 1}, {9, 1, 1}, {9, 92, 1}, {9, 93, 1}, {10, 1, 1}, {11, 5, 1}, {11, 6, 1}, {12, 52, 1}, {12, 53, 1}, {14, 52, 1}, {15, 1, 1}, {16, 128, 1}, {17, 1, 1}, {18, 74, 1}, {18, 75, 1}, {20, 135, 1}, {21, 1, 1}, {29, 45, 1}, {29, 46, 1}, {3, 92, 1}, {3, 93, 1}}) {
            Ayah ayah = ayah(ref[0], ref[1]);
            QuranText view = reader(ayah, words(ayah), (word, owner) -> {}, 510);
            assertEquals("Reviewed touch scope at " + ayah.id, ref[2] == 1, view.useHindiWordTouches);
        }
    }

    private static JSONArray reviewedJuzFiveCases(String name) throws Exception {
        Path path = REPO.resolve("docs/easy-hindi-reviews/juz-05-focused-audit-2026-12-05/" + name);
        JSONArray cases = new JSONArray(Files.readString(path));
        assertTrue("Independent Para 5 cases must not be empty: " + name, cases.length() > 0);
        for (int i = 0; i < cases.length(); i++) {
            JSONObject value = cases.getJSONObject(i);
            assertEquals("Independent case stays in An-Nisa", 4, value.getInt("surah"));
            assertTrue("Independent case stays in Para 5",
                    value.getInt("ayah") >= 24 && value.getInt("ayah") <= 147);
            assertTrue("Independent case has a body-word position", value.getInt("word") > 0);
        }
        return cases;
    }

    @Test public void reviewedJuzFiveLiteralTargetsKeepCompleteContext() throws Exception {
        // The source reviewers author these exact Hindi expectations from Arabic
        // and the sentence. They are never generated from production link arrays.
        JSONArray inputs = reviewedJuzFiveCases("literal-cases.json");
        List<PhraseOracle> cases = new ArrayList<>();
        for (int i = 0; i < inputs.length(); i++) {
            JSONObject value = inputs.getJSONObject(i);
            JSONArray pieces = value.getJSONArray("pieces");
            assertTrue("Every literal case has a significant Hindi selection", pieces.length() > 0);
            List<ExpectedPiece> expected = new ArrayList<>();
            for (int j = 0; j < pieces.length(); j++) {
                JSONObject piece = pieces.getJSONObject(j);
                expected.add(p(piece.getString("anchor"), piece.getString("text")));
            }
            cases.add(new PhraseOracle(value.getInt("surah"), value.getInt("ayah"),
                    value.getInt("word"), expected));
        }
        verifyLiteralPhrases(cases);
    }

    @Test public void juzFiveReviewedMeaningsStayVisibleOnTheirExactWords() throws Exception {
        // Independently reviewed popup/note expectations, separate from mappings.
        JSONArray cases = reviewedJuzFiveCases("meaning-cases.json");
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (int i = 0; i < cases.length(); i++) {
            JSONObject oracle = cases.getJSONObject(i);
            Ayah ayah = ayah(oracle.getInt("surah"), oracle.getInt("ayah"));
            List<ContentStore.Word> words = words(ayah);
            ContentStore.Word word = words.get(oracle.getInt("word") - 1);
            QuranText arabic = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), 510);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(ayah.surah, ayah.number), List.of(), theme, false,
                    (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                    w -> fail("Unexpected details " + w.words.get(0).id));
            assertNotNull(word.id, linked);
            Layout layout = arabic.getLayout();
            int first = start(ayah, word), line = layout.getLineForOffset(first);
            int last = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            RectF bounds = new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, first, last, line, bounds));
            assertTrue(word.id, tap(arabic, line, bounds.centerX()));
            assertSame("The exact reviewed Arabic word is selected " + word.id,
                    word, privateField(linked, "selectedWord"));
            String gloss = ((TextView) privateField(linked, "gloss")).getText().toString();
            String separator = "  ·  ";
            assertTrue("Visible popup separates Arabic and Hindi", gloss.contains(separator));
            assertEquals("The reviewed Hindi popup for " + word.id, oracle.getString("gloss"),
                    gloss.substring(gloss.lastIndexOf(separator) + separator.length()));
            TextView note = (TextView) privateField(linked, "note");
            assertEquals("The reviewed lesson is visible " + word.id, TextView.VISIBLE, note.getVisibility());
            String visible = note.getText().toString();
            String base = oracle.optString("base", "");
            if (!base.isEmpty()) assertTrue(word.id + " exposes its reviewed base; actual=" + visible,
                    visible.lines().anyMatch(value -> value.equals("आम अर्थ: " + base)));
            JSONArray required = oracle.optJSONArray("noteContains");
            if (required != null) for (int j = 0; j < required.length(); j++) {
                String text = required.getString(j);
                assertFalse("Required note text must not be empty", text.isEmpty());
                assertTrue(word.id + " required note: " + text + "; actual=" + visible, visible.contains(text));
            }
            JSONArray forbidden = oracle.optJSONArray("noteNotContains");
            if (forbidden != null) for (int j = 0; j < forbidden.length(); j++) {
                String text = forbidden.getString(j);
                assertFalse("Forbidden note text must not be empty", text.isEmpty());
                assertFalse(word.id + " must not expose another word's meaning: " + text, visible.contains(text));
            }
            linked.clearSelection();
        }
        System.out.println("Independent Para 5 visible meaning/note examples checked: " + cases.length());
    }

    @Test public void productionTapsForEveryJuzFiveWord() throws Exception {
        verifyTraversal(4, 24, 4, 147, 124, 2579, 0, 510);
        verifyTraversal(4, 24, 4, 147, 124, 2579, 0, 360);
    }

    @Test public void paraFiveFinalLiteralSelectionsStayExactAtBothWidths() throws Exception {
        verifyReviewedLiteralTargets("juz-05-final-audit-2026-12-06", 5, 5);
    }

    @Test public void paraFiveFinalIndependentReverseTargetsAtBothWidths() throws Exception {
        verifyReviewedReverseTargets("juz-05-final-audit-2026-12-06", 5, 5);
    }

    @Test public void paraFiveFinalLexicalBasesStayVisibleAtBothWidths() throws Exception {
        verifyReviewedWordMeanings("juz-05-final-audit-2026-12-06", 5, 5, "base-cases.json");
    }

    @Test public void paraFiveFinalContextNotesExplainMorphologyAndPronouns() throws Exception {
        verifyReviewedWordMeanings("juz-05-final-audit-2026-12-06", 5, 5);
    }

    @Test public void paraFiveConditionalParticleKeepsIndependentReverseOwnerAndSharedVerb() throws Exception {
        // وَإِذَا owns the Hindi conditional pair; أَنْ introduces the second
        // judging action. These Arabic positions are independent of the arrays.
        verifyParaThreeFourReverseCase(4, 58, 9, "तो इंसाफ़ से", "तो");
        verifyParaThreeFourReverseCase(4, 58, 14, "इंसाफ़ से फैसला करो", "फैसला करो");
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(List.of(
                o(4,58,9,p("और जब लोगों", "और जब"),p("तो इंसाफ़ से", "तो")),
                o(4,58,13,p("इंसाफ़ से फैसला करो", "फैसला करो")),
                o(4,58,14,p("इंसाफ़ से फैसला करो", "फैसला करो"))
        ), width);
    }

    @Test public void paraFiveInsertedConjunctionsRemainNeutral() throws Exception {
        JSONArray rows = new JSONArray(Files.readString(REPO.resolve(
                "docs/easy-hindi-reviews/juz-05-final-audit-2026-12-06/neutral-cases.json")));
        assertEquals("All eight independently identified added conjunctions are retained", 8, rows.length());
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        for (int i = 0; i < rows.length(); i++) {
            JSONObject row = rows.getJSONObject(i);
            String[] ref = row.getString("ref").split(":");
            int surah = Integer.parseInt(ref[0]), number = Integer.parseInt(ref[1]);
            assertTrue("Neutral fixture belongs to Para 5", inTanzilJuzRange(5, 5, surah, number));
            int word = row.getInt("word");
            verifyParaThreeFourNeutralFragment(surah, number, row.getString("anchor"), row.getString("text"));
            ReadingAlignment.Clause clause = expectedClause(store.clauses(surah, number), word);
            ReadingAlignment.Link link = clause.links.stream()
                    .filter(value -> value.firstWord <= word && value.lastWord >= word).findFirst().orElseThrow();
            ReadingAlignment.WordMeaning member = clause.wordMeanings.get(word);
            String base = member == null ? link.baseMeaning : member.baseMeaning;
            String meaning = member == null ? link.gloss : member.contextMeaning;
            assertFalse("Added conjunction is excluded from the Arabic card's base " + row.getString("ref"), base.startsWith("और "));
            assertFalse("Added conjunction is excluded from the Arabic card's context " + row.getString("ref"), meaning.startsWith("और "));
        }
        System.out.println("Para 5 added conjunctions: 64 neutral tap/hold actions at both widths and layouts; all eight cards exclude the added connective.");
    }

    @Test public void paraFiveHijrahWordingKeepsItsOwnArabicVerbs() throws Exception {
        // Both reviewed passages refer to migration, not merely a destination.
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(List.of(
                o(4,97,21,p("कि तुम उसमें", "कि तुम"),p("हिजरत कर जाते")),
                o(4,97,22,p("कि तुम उसमें", "उसमें")),
                o(4,100,16,p("हिजरत करने के लिए निकले", "हिजरत करने के लिए"))
        ), width);
        verifyParaThreeFourReverseCase(4, 97, 21, "हिजरत कर जाते", "हिजरत कर जाते");
        verifyParaThreeFourReverseCase(4, 100, 16, "हिजरत करने के लिए निकले", "हिजरत करने के लिए");
    }

    @Test public void paraFiveAdditiveParticleKeepsItsOwnArabicConjunction() throws Exception {
        // The additive भी comes from وَكَفَىٰ (7), not the noun نَصِيرًا (9).
        verifyParaThreeFourReverseCase(4, 45, 7, "मदद करने के लिए भी", "भी");
        verifyParaThreeFourReverseCase(4, 54, 16, "हुकूमत भी दी थी", "भी");
        verifyParaThreeFourReverseCase(4, 59, 27, "अंजाम में भी सबसे अच्छा", "भी");
        verifyParaThreeFourReverseCase(4, 64, 17, "रसूल भी उनके लिए", "भी");
        verifyParaThreeFourReverseCase(4, 84, 21, "सज़ा देने में भी", "भी");
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(List.of(
                o(4,45,7,p("भी अल्लाह काफी है", "भी"),p("भी अल्लाह काफी है", "काफी है")),
                o(4,45,9,p("मदद करने के लिए भी", "मदद करने के लिए"))
        ), width);
    }

    private static void assertArabicUnderlinedWord(QuranText view, String expected) {
        Spanned text = (Spanned) view.getText();
        List<String> marked = new ArrayList<>();
        for (ClickableSpan span : text.getSpans(0, text.length(), ClickableSpan.class)) {
            TextPaint paint = new TextPaint();
            span.updateDrawState(paint);
            if (paint.isUnderlineText()) marked.add(text.subSequence(text.getSpanStart(span), text.getSpanEnd(span)).toString());
        }
        assertEquals("Exactly the intended Arabic word is visibly marked", List.of(expected), marked);
    }

    private static void assertArabicUnderlinedWords(QuranText view, List<ContentStore.Word> expectedWords) {
        Spanned text = (Spanned) view.getText();
        String rendered = text.toString();
        Set<Integer> expected = new HashSet<>(), actual = new HashSet<>();
        // Canonical word offsets distinguish repeated identical words and exclude
        // standalone pause marks between members of a legitimate phrase group.
        for (ContentStore.Word word : expectedWords) {
            addMeaningCharacters(expected, rendered, rendered.offsetByCodePoints(0, word.start),
                    rendered.offsetByCodePoints(0, word.end));
        }
        for (ClickableSpan span : text.getSpans(0, text.length(), ClickableSpan.class)) {
            TextPaint paint = new TextPaint();
            span.updateDrawState(paint);
            if (paint.isUnderlineText()) {
                addMeaningCharacters(actual, rendered, text.getSpanStart(span), text.getSpanEnd(span));
            }
        }
        assertFalse("The expected Arabic selection contains visible characters", expected.isEmpty());
        assertEquals("Exactly the intended Arabic character positions are visibly marked", expected, actual);
    }

    @Test public void juzSixShortHindiWordTapAndHoldKeepExactTargets() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(4, 148);
        List<ContentStore.Word> words = words(ayah);
        for (int width : new int[] {510, 360}) {
            QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(4, 148), List.of(), theme, false,
                    (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                    word -> fail("Unexpected details " + word.words.get(0).id));
            assertNotNull(linked);
            TextView hindi = (TextView) privateField(linked, "translation");
            // Independent literal source association: مِنَ / الْقَوْلِ = को / बात.
            // The native caret route can give the short को touch to the preceding बात.
            for (boolean expanded : new boolean[] {false, true}) {
                linked.clearSelection();
                if (expanded) linked.select(words.get(10), true, false);
                touchHindiFragment(hindi, "बात को खुलेआम", "को", false, width);
                ContentStore.Word selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull("को selects a word", selected);
                assertEquals("को retains its exact word; width=" + width + "; expanded=" + expanded,
                        "Q:4:148:W:6", selected.id);
                assertHindiFragment(linked, hindi, "बात को खुलेआम", "को");
                assertArabicUnderlinedWord(arabic, "مِنَ");
                touchHindiFragment(hindi, "बात को खुलेआम", "बात", false, width);
                selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull("बात selects its own word", selected);
                assertEquals("The adjacent word remains independent", "Q:4:148:W:7", selected.id);
                assertHindiFragment(linked, hindi, "बात को खुलेआम", "बात");
                assertArabicUnderlinedWord(arabic, "ٱلْقَوْلِ");
                touchHindiFragment(hindi, "को खुलेआम", " ", false, width);
                assertSame("Whitespace must not change the selected word", selected, privateField(linked, "selectedWord"));
                linked.clearSelection();
                touchHindiFragment(hindi, "को खुलेआम", " ", false, width);
                assertNull("Whitespace from a clear selection remains unselected", privateField(linked, "selectedWord"));
                if (expanded) linked.select(words.get(10), true, false);
                touchHindiFragment(hindi, "बात को खुलेआम", "को", true, width);
                selected = (ContentStore.Word) privateField(linked, "selectedWord");
                assertNotNull("Holding को selects a word", selected);
                assertEquals("Holding keeps the same exact word", "Q:4:148:W:6", selected.id);
                assertEquals("Holding pins the selection", true, privateField(linked, "pinned"));
                assertEquals("Holding exposes details", TextView.VISIBLE,
                        ((TextView) privateField(linked, "details")).getVisibility());
                assertHindiFragment(linked, hindi, "बात को खुलेआम", "को");
                assertArabicUnderlinedWord(arabic, "مِنَ");
            }
            linked.clearSelection();
        }
    }

    @Test public void reviewedJuzSixLiteralTargetsKeepCompleteContext() throws Exception {
        // Static expectations authored and cross-reviewed from Arabic and Hindi prose;
        // never derive them from the runtime links under test.
        JSONArray rows = new JSONArray(Files.readString(REPO.resolve(
                "docs/easy-hindi-reviews/juz-06-focused-audit-2026-12-05/literal-cases.json")));
        assertEquals("All independent Para 6 literal cases are present", 118, rows.length());
        List<PhraseOracle> cases = new ArrayList<>();
        for (int index = 0; index < rows.length(); index++) {
            JSONObject row = rows.getJSONObject(index);
            JSONArray fragments = row.getJSONArray("pieces");
            assertTrue("Literal case has meaningful fragments", fragments.length() > 0);
            List<ExpectedPiece> pieces = new ArrayList<>();
            for (int part = 0; part < fragments.length(); part++) {
                JSONObject piece = fragments.getJSONObject(part);
                pieces.add(p(piece.getString("anchor"), piece.getString("text")));
            }
            cases.add(new PhraseOracle(row.getInt("surah"), row.getInt("ayah"), row.getInt("word"), pieces));
        }
        verifyLiteralPhrases(cases);
    }

    @Test public void juzSixReviewedBaseMeaningsAndNotesStayVisible() throws Exception {
        JSONArray cases = new JSONArray(Files.readString(REPO.resolve(
                "docs/easy-hindi-reviews/juz-06-focused-audit-2026-12-05/note-cases.json")));
        assertEquals("All independent Para 6 meaning/note cases are present", 6, cases.length());
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (int index = 0; index < cases.length(); index++) {
            JSONObject oracle = cases.getJSONObject(index);
            String[] ref = oracle.getString("ref").split(":");
            int surah = Integer.parseInt(ref[0]), number = Integer.parseInt(ref[1]);
            int position = oracle.getInt("word");
            String base = oracle.getString("base");
            Ayah ayah = ayah(surah, number);
            List<ContentStore.Word> words = words(ayah);
            ContentStore.Word word = words.stream().filter(w -> w.position == position && w.id.contains(":W:")).findFirst().orElseThrow();
            List<ReadingAlignment.Clause> body = store.clauses(surah, number);
            List<ReadingAlignment.Clause> opening = number == 1 && surah != 1 && surah != 9 ? store.clauses(1, 1) : List.of();
            QuranText view = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), 510);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, view, words, body, opening, theme, false,
                    (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                    w -> fail("Unexpected details " + w.words.get(0).id));
            assertNotNull(word.id, linked);
            Layout layout = view.getLayout();
            int first = start(ayah, word), line = layout.getLineForOffset(first);
            int last = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
            RectF bounds = new RectF();
            assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, first, last, line, bounds));
            assertTrue(word.id, tap(view, line, bounds.centerX()));
            assertSame("The exact Arabic member was selected", word, privateField(linked, "selectedWord"));
            ReadingAlignment.Clause clause = expectedClause(body, position);
            ReadingAlignment.Link link = clause.links.stream()
                    .filter(value -> value.firstWord <= position && value.lastWord >= position).findFirst().orElseThrow();
            ReadingAlignment.WordMeaning specific = clause.wordMeanings.get(position);
            assertEquals("Independently reviewed base for " + word.id, base,
                    specific == null ? link.baseMeaning : specific.baseMeaning);
            TextView note = (TextView) privateField(linked, "note");
            assertEquals(word.id, TextView.VISIBLE, note.getVisibility());
            String visible = note.getText().toString();
            String gloss = ((TextView) privateField(linked, "gloss")).getText().toString();
            assertTrue(word.id + " exposes the reviewed base; note=" + visible + "; gloss=" + gloss,
                    visible.lines().anyMatch(value -> value.equals("आम अर्थ: " + base)) || gloss.endsWith(base));
            assertTrue(word.id + " exposes the reviewed note; actual=" + visible,
                    visible.contains(oracle.getString("required")));
            if (oracle.has("context")) assertTrue(word.id + " keeps the reviewed contextual gloss; actual=" + gloss,
                    gloss.endsWith(oracle.getString("context")));
            if (oracle.has("forbidden")) assertFalse(word.id + " must not expose the old misleading note; actual=" + visible,
                    visible.contains(oracle.getString("forbidden")));
            linked.clearSelection();
        }
        System.out.println("Independent Para 6 base and context examples checked: " + cases.length());
    }

    @Test public void productionTapsForEveryJuzSixWord() throws Exception {
        verifyTraversal(4, 148, 5, 81, 110, 2503, 4, 510);
        verifyTraversal(4, 148, 5, 81, 110, 2503, 4, 360);
    }

    @Test public void juzSevenSelectsPreciseHindiPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
                o(5, 82, 17, p("बेशक हम")),
                o(5, 99, 1, p("सिर्फ़")), o(5, 99, 2, p("के ज़िम्मे")),
                o(5, 99, 3, p("रसूल")), o(5, 99, 4, p("सिर्फ़")),
                o(5, 99, 5, p("पैगाम पहुँचा देना है")),
                o(5, 110, 14, p("रूह"), p("पाक रूह के ज़रिए", "के ज़रिए")),
                o(5, 110, 15, p("पाक रूह", "पाक")),
                o(5, 117, 2, p("मैंने"), p("वही कहा", "कहा")), o(5, 117, 3, p("उनसे")),
                o(6, 32, 2, p("की ज़िंदगी")), o(6, 32, 3, p("दुनिया")),
                o(6, 48, 2, p("हम रसूलों", "हम"), p("भेजते हैं")), o(6, 48, 3, p("रसूलों को")),
                o(6, 57, 15, p("फैसला सिर्फ़", "फैसला")),
                o(6, 59, 30, p("सब एक", "एक"), p("किताब")), o(6, 59, 31, p("साफ़")),
                o(6, 109, 1, p("और वे"), p("कसमें खाते हैं")), o(6, 109, 3, p("पक्की-पक्की")),
                o(6, 109, 4, p("कसमें"))));
    }

    @Test public void productionTapsForEveryJuzSevenWord() throws Exception {
        verifyTraversal(5, 82, 6, 110, 149, 2774, 4, 360);
        verifyTraversal(5, 82, 6, 110, 149, 2774, 4, 510);
    }

    @Test public void juzEightSelectsPreciseHindiPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
                o(6, 111, 13, p(" न लाते", "न")),
                o(6, 112, 3, p("हर"), p("नबी के लिए", "के लिए")), o(6, 112, 4, p("नबी")),
                o(6, 116, 11, p("वे सिर्फ़ अंदाज़ों", "सिर्फ़")),
                o(6, 116, 12, p("वे सिर्फ़ अंदाज़ों", "वे"), p("के पीछे चलते हैं")),
                o(6, 116, 13, p("वे सिर्फ़ अंदाज़ों", "सिर्फ़")),
                o(6, 125, 24, p("सज़ा")), o(6, 126, 4, p("सीधा")),
                o(6, 143, 17, p("के पेट")), o(6, 144, 13, p("पल रहे हैं")),
                o(6, 151, 39, p("सीख उसने तुम्हें दी है")),
                o(6, 157, 5, p("उतरती")), o(6, 157, 6, p("हम पर")),
                o(6, 164, 11, p("जो कमाता है")), o(6, 164, 12, p("हर इंसान", "हर")),
                o(6, 164, 13, p("हर इंसान", "इंसान")), o(6, 164, 14, p("उसी")),
                o(7, 5, 3, p("उनकी पुकार")), o(7, 5, 9, p("उन्होंने कहा")),
                o(7, 12, 2, p("किस बात ने")), o(7, 43, 33, p("तुम्हें इसका वारिस बनाया गया है")),
                o(7, 43, 36, p("काम करते")), o(7, 52, 9, p("लोगों के लिए")),
                o(7, 52, 10, p("ईमान वाले")), o(7, 85, 12, p("इबादत के लायक"))));
    }

    @Test public void productionTapsForEveryJuzEightWord() throws Exception {
        verifyTraversal(6, 111, 7, 87, 142, 2566, 4, 360);
        verifyTraversal(6, 111, 7, 87, 142, 2566, 4, 510);
    }

    @Test public void juzNineSelectsPreciseHindiPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
                o(7, 88, 3, p("घमंड करने वाले", "वाले")), o(7, 88, 4, p("घमंड करने")),
                o(7, 88, 5, p("क़ौम के", "के")), o(7, 88, 10, p("ईमान लाने")),
                o(7, 89, 15, p("और हमारे लिए", "और"), p("मुमकिन नहीं", "नहीं")),
                o(7, 89, 16, p("मुमकिन")), o(7, 89, 17, p("हमारे लिए")),
                o(7, 89, 26, p("समाई हुई है")), o(7, 89, 30, p("की जानकारी में")),
                o(7, 96, 18, p("वे जो करते रहे", "करते")),
                o(7, 100, 4, p("के वारिस बने हैं")),
                o(7, 105, 17, p("की औलाद को")), o(7, 105, 18, p("इस्राईल")),
                o(7, 117, 9, p("निगलने लगी")), o(7, 117, 10, p("जो कुछ"), p("उसे")),
                o(7, 123, 6, p("इससे पहले कि", "कि")), o(7, 123, 8, p("मैं तुम्हें इजाज़त", "तुम्हें")),
                o(7, 147, 13, p("काम करते")), o(7, 150, 24, p("के बेटे")), o(7, 150, 25, p("मेरी माँ")),
                o(7, 158, 8, p("सभी")), o(7, 158, 16, p("सिवा")), o(7, 158, 17, p("उसके सिवा", "उसके")),
                o(7, 163, 27, p("हुक्म तोड़ते")), o(7, 166, 5, p("उन्हें रोका गया था")),
                o(7, 184, 5, p("कोई पागलपन", "कोई")), o(7, 184, 6, p("पागलपन")),
                o(7, 205, 8, p("ऊँची आवाज़")), o(7, 205, 10, p("बोले")),
                o(8, 7, 12, p("हथियार")), o(8, 15, 3, p("ईमान वालो", "ईमान")),
                o(8, 27, 11, p("जानते-बूझते")), o(8, 35, 7, p("सीटियाँ बजाना")),
                o(8, 35, 8, p("और तालियाँ बजाना")), o(8, 39, 15, p("वे जो करते", "वे"), p("करते हैं"))));
    }

    @Test public void productionTapsForEveryJuzNineWord() throws Exception {
        verifyTraversal(7, 88, 8, 40, 159, 2487, 4, 360);
        verifyTraversal(7, 88, 8, 40, 159, 2487, 4, 510);
    }

    @Test public void juzTenSelectsPreciseHindiPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
                o(8, 41, 4, p("जो भी माल", "भी")), o(8, 41, 5, p("जो भी माल", "माल")),
                o(8, 43, 19, p("बातें")), o(8, 43, 20, p("दिलों की")),
                o(8, 45, 2, p("वालो")), o(8, 45, 3, p("ऐ ईमान वालो", "ईमान")),
                o(8, 51, 3, p("किए हैं")), o(8, 51, 4, p("तुमने ख़ुद")),
                o(8, 56, 7, p("मौके पर", "पर")), o(8, 56, 8, p("हर मौके", "हर")), o(8, 56, 9, p("मौके")),
                o(9, 7, 19, p("उनके साथ अपना", "उनके साथ")),
                o(9, 17, 9, p("ख़िलाफ़")), o(9, 17, 10, p("अपने ही")), o(9, 17, 11, p("अपने इनकार की")),
                o(9, 29, 8, p("आखिरी")), o(9, 29, 26, p("अपने हाथ से", "से")), o(9, 29, 27, p("अपने हाथ")),
                o(9, 43, 10, p("कौन")), o(9, 43, 11, p("सच बोल रहा है")),
                o(9, 66, 9, p("एक टोली को", "को")), o(9, 66, 10, p("एक टोली")),
                o(9, 83, 21, p("पहली")), o(9, 83, 22, p("पहली बार", "बार")),
                o(9, 86, 11, p("मालदार लोग", "लोग")), o(9, 86, 12, p("मालदार"))));
    }

    @Test public void productionTapsForEveryJuzTenWord() throws Exception {
        verifyTraversal(8, 41, 9, 92, 127, 2389, 0, 360);
        verifyTraversal(8, 41, 9, 92, 127, 2389, 0, 510);
    }

    @Test public void productionTapsForEveryJuzFifteenAndSixteenWord() throws Exception {
        for (int width : new int[] {360, 510}) {
            verifyTraversal(17, 1, 18, 74, 185, 2684, 8, width);
            verifyTraversal(18, 75, 20, 135, 269, 2747, 8, width);
        }
    }

    @Test public void juzFifteenAndSixteenSelectPreciseHindiPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
                o(17, 24, 3, p("पंख")), o(17, 24, 4, p("विनम्रता का")),
                o(17, 24, 5, p("रहमत से", "से")), o(17, 24, 6, p("रहमत")),
                o(17, 17, 4, p("पीढ़ियाँ")),
                o(18, 18, 7, p("दाईं")), o(18, 18, 9, p("बाईं")),
                o(17, 51, 13, p("पहली")), o(17, 51, 14, p("बार")),
                o(18, 25, 4, p("तीन")), o(18, 25, 5, p("सौ")),
                o(18, 76, 11, p("मेरी ओर से", "से")), o(18, 76, 12, p("मेरी ओर")),
                o(19, 29, 8, p("पालने में", "में")), o(19, 29, 9, p("पालने")),
                o(20, 54, 5, p("इसमें", "में")), o(20, 54, 6, p("इसमें", "इस")),
                o(20, 94, 2, p("मेरी माँ के बेटे"))));
    }

    @Test public void productionTapsForEveryJuzSeventeenWord() throws Exception {
        verifyTanzilJuz(17, 190, 2443, 8);
    }

    @Test public void productionTapsForEveryJuzEighteenWord() throws Exception {
        verifyTanzilJuz(18, 202, 2641, 12);
    }

    @Test public void productionTapsForEveryJuzNineteenWord() throws Exception {
        verifyTanzilJuz(19, 339, 2611, 8);
    }

    @Test public void productionTapsForEveryJuzTwentyWord() throws Exception {
        verifyTanzilJuz(20, 171, 2554, 8);
    }

    private void verifyTanzilJuz(int juz, int ayahs, int bodyWords, int openingWords) throws Exception {
        // Use the app's own boundary table, then stream just this para's canonical rows.
        String metadata = Files.readString(REPO.resolve("source-vault/tanzil/quran-data.js"));
        Matcher table = Pattern.compile("QuranData\\.Juz\\s*=\\s*\\[(.*?)\\];", Pattern.DOTALL).matcher(metadata);
        assertTrue("Tanzil Juz table is present", table.find());
        Matcher start = Pattern.compile("\\[(\\d+),\\s*(\\d+)\\]").matcher(table.group(1));
        List<int[]> starts = new ArrayList<>();
        while (start.find()) starts.add(new int[] {Integer.parseInt(start.group(1)), Integer.parseInt(start.group(2))});
        assertEquals("Thirty para starts and the end sentinel", 31, starts.size());
        int[] first = starts.get(juz - 1), after = starts.get(juz);
        int lastSurah = 0, lastAyah = 0, actualAyahs = 0, actualBody = 0, actualOpening = 0;
        try (var source = Files.lines(REPO.resolve("source-vault/tanzil/quran-uthmani.txt"))) {
            for (String line : (Iterable<String>) source::iterator) {
                if (!line.matches("^\\d+\\|\\d+\\|.*")) continue;
                String[] parts = line.split("\\|", 3);
                int surah = Integer.parseInt(parts[0]), number = Integer.parseInt(parts[1]);
                if (surah < first[0] || surah == first[0] && number < first[1]) continue;
                if (surah > after[0] || surah == after[0] && number >= after[1]) break;
                if (actualAyahs == 0) {
                    assertEquals("First surah in para " + juz, first[0], surah);
                    assertEquals("First ayah in para " + juz, first[1], number);
                }
                actualAyahs++;
                for (ContentStore.Word word : words(new Ayah(surah, number, parts[2], "", actualAyahs - 1))) {
                    if (word.id.contains(":B:")) actualOpening++; else actualBody++;
                }
                lastSurah = surah;
                lastAyah = number;
            }
        }
        assertEquals("Canonical ayahs in para " + juz, ayahs, actualAyahs);
        assertEquals("Canonical body words in para " + juz, bodyWords, actualBody);
        assertEquals("Prefatory Bismillah words in para " + juz, openingWords, actualOpening);
        for (int width : new int[] {360, 510}) {
            System.out.printf("Starting para %d at %d px: %d:%d through %d:%d%n", juz, width,
                    first[0], first[1], lastSurah, lastAyah);
            verifyTraversal(first[0], first[1], lastSurah, lastAyah, ayahs, bodyWords, openingWords, width, true);
        }
    }

    @Test public void juzSeventeenToTwentyTouchScopePreservesReviewedNeighboringParas() throws Exception {
        for (int width : new int[] {360, 510}) {
            for (int[] ref : new int[][] {{20, 135, 1}, {21, 1, 1}, {22, 78, 1}, {23, 1, 1},
                    {25, 20, 1}, {25, 21, 1}, {27, 55, 1}, {27, 56, 1}, {29, 45, 1},
                    {29, 46, 1}, {29, 69, 1}, {30, 1, 1}, {31, 1, 1}, {32, 30, 1}, {33, 1, 1},
                    {36, 27, 1}, {36, 28, 1}}) {
                Ayah ayah = ayah(ref[0], ref[1]);
                QuranText view = reader(ayah, words(ayah), (word, owner) -> {}, width);
                assertEquals("Reviewed Hindi touch scope " + ayah.id + " at " + width,
                        ref[2] == 1, view.useHindiWordTouches);
            }
        }
    }

    private static String meaningCharacters(String text) {
        StringBuilder result = new StringBuilder();
        for (int offset = 0; offset < text.length();) {
            int point = text.codePointAt(offset);
            int type = Character.getType(point);
            if (Character.isLetterOrDigit(point) || type == Character.NON_SPACING_MARK
                    || type == Character.COMBINING_SPACING_MARK || type == Character.ENCLOSING_MARK)
                result.appendCodePoint(point);
            offset += Character.charCount(point);
        }
        return result.toString();
    }

    private static final class HindiSelectionProbe implements LinkedAyahTranslation.Selection {
        int callbacks;
        ContentStore.Word lastWord;
        boolean lastHold;

        @Override public void choose(LinkedAyahTranslation owner, ContentStore.Word word,
                boolean fromArabic, boolean hold) {
            if (!fromArabic) {
                callbacks++;
                lastWord = word;
                lastHold = hold;
            }
            owner.select(word, fromArabic, hold);
        }

        void assertGesture(int before, ContentStore.Word expected, boolean hold, String context) {
            assertEquals(context + ": one fresh Hindi selection callback", before + 1, callbacks);
            assertSame(context + ": expected " + expected.id + ", selected "
                    + (lastWord == null ? "nothing" : lastWord.id), expected, lastWord);
            assertEquals(context + ": callback preserved tap/hold identity", hold, lastHold);
        }
    }

    @Test public void juzSeventeenToTwentyIndependentMeaningsAndHindiHolds() throws Exception {
        // These literal expectations are authored by the Arabic/Hindi reviewer, never
        // exported from the link arrays whose correctness this test must establish.
        Path casesPath = REPO.resolve("docs/easy-hindi-reviews/juz-17-20-literal-cases.json");
        JSONArray cases = new JSONArray(Files.readString(casesPath));
        assertTrue("Independent para 17–20 examples are present", cases.length() > 0);
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        int[] perJuz = new int[4];
        for (int width : new int[] {360, 510}) {
            int reverseChecks = 0, explicitReverseChecks = 0;
            for (int index = 0; index < cases.length(); index++) {
                JSONObject oracle = cases.getJSONObject(index);
                String[] reference = oracle.getString("ref").split(":");
                assertEquals("Independent case has a surah:ayah reference", 2, reference.length);
                int surah = Integer.parseInt(reference[0]), number = Integer.parseInt(reference[1]);
                assertTrue("Independent case is in the reviewed paras", surah >= 21
                        && (surah < 29 || surah == 29 && number <= 45));
                int juz = surah < 23 ? 17 : surah < 25 || surah == 25 && number < 21 ? 18
                        : surah < 27 || surah == 27 && number < 56 ? 19 : 20;
                if (width == 360) perJuz[juz - 17]++;
                Ayah ayah = ayah(surah, number);
                List<ContentStore.Word> words = words(ayah);
                int position = oracle.getInt("word");
                ContentStore.Word word = words.stream().filter(w -> w.position == position
                        && w.id.contains(":W:")).findFirst().orElseThrow();
                List<ReadingAlignment.Clause> clauses = store.clauses(surah, number);
                ReadingAlignment.Clause clause = expectedClause(clauses, position);
                ReadingAlignment.Link link = clause.links.stream().filter(value -> value.firstWord <= position
                        && value.lastWord >= position).findFirst().orElseThrow();
                QuranText arabic = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), width);
                HindiSelectionProbe hindiSelection = new HindiSelectionProbe();
                LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words, clauses,
                        List.of(), theme, false, hindiSelection,
                        w -> fail("Unexpected details " + w.words.get(0).id));
                assertNotNull(word.id, linked);
                Layout layout = arabic.getLayout();
                int from = start(ayah, word), line = layout.getLineForOffset(from);
                int to = Math.min(end(ayah, word), layout.getLineVisibleEnd(line));
                RectF bounds = new RectF();
                assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, from, to, line, bounds));
                assertTrue("Independent Arabic touch " + word.id, tap(arabic, line, bounds.centerX()));
                assertSame(word.id, word, privateField(linked, "selectedWord"));
                String expectedHindi = meaningCharacters(oracle.getString("hindi"));
                assertFalse("Independent Hindi expectation is nonempty " + word.id, expectedHindi.isEmpty());
                assertEquals("Independent Hindi selection " + word.id + " at " + width + " px",
                        expectedHindi, meaningCharacters(String.join(" ", selectedHindi(linked))));
                TextView note = (TextView) privateField(linked, "note");
                assertEquals(word.id, TextView.VISIBLE, note.getVisibility());
                if (oracle.has("base")) {
                    ReadingAlignment.WordMeaning specific = clause.wordMeanings.get(position);
                    String actualBase = specific == null ? link.baseMeaning : specific.baseMeaning;
                    assertEquals("Independent base meaning " + word.id, oracle.getString("base"), actualBase);
                    TextView gloss = (TextView) privateField(linked, "gloss");
                    assertTrue("Independent base is visible " + word.id,
                            note.getText().toString().contains(actualBase) || gloss.getText().toString().contains(actualBase));
                }
                JSONArray requiredNotes = oracle.optJSONArray("noteContains");
                if (requiredNotes != null) for (int n = 0; n < requiredNotes.length(); n++) {
                    String expected = requiredNotes.getString(n);
                    assertFalse("Independent note expectation is nonempty", expected.isBlank());
                    assertTrue("Independent note " + word.id + ": " + expected,
                            note.getText().toString().contains(expected));
                }
                linked.clearSelection();
                for (boolean expanded : new boolean[] {false, true}) {
                    for (boolean hold : new boolean[] {false, true}) {
                        reverseChecks += verifyOracleReverseTouches(linked, clauses, words, link,
                                width, expanded, hold, hindiSelection);
                    }
                }
                JSONArray reverse = oracle.optJSONArray("reverse");
                if (reverse != null) {
                    assertTrue("Explicit reverse examples must not be empty", reverse.length() > 0);
                    for (int r = 0; r < reverse.length(); r++) {
                        for (boolean expanded : new boolean[] {false, true}) {
                            for (boolean hold : new boolean[] {false, true}) {
                                explicitReverseChecks += verifyExplicitReverseTouches(linked, words,
                                        reverse.getJSONObject(r), width, expanded, hold, hindiSelection);
                            }
                        }
                    }
                }
            }
            System.out.printf("Independent para 17–20 literals at %d px: %d Arabic selections, %d Hindi tap/hold checks in both layouts%n",
                    width, cases.length(), reverseChecks);
            System.out.printf("Independently specified Hindi-to-Arabic targets at %d px: %d tap/hold checks in both layouts%n",
                    width, explicitReverseChecks);
        }
        for (int index = 0; index < perJuz.length; index++)
            assertTrue("Independent semantic cases cover para " + (index + 17), perJuz[index] > 0);
    }

    private static int verifyExplicitReverseTouches(LinkedAyahTranslation linked, List<ContentStore.Word> words,
            JSONObject oracle, int width, boolean expanded, boolean hold,
            HindiSelectionProbe hindiSelection) throws Exception {
        // Expected identity is authored in the fixture. Do not infer it from the
        // rendered span, its primary owner, a phrase group or the forward oracle.
        int expectedPosition = oracle.getInt("word");
        ContentStore.Word expected = words.stream().filter(word -> word.position == expectedPosition
                && word.id.contains(":W:")).findFirst().orElseThrow();
        String anchor = oracle.getString("anchor"), fragment = oracle.getString("text");
        assertFalse("Explicit Hindi anchor is nonempty", anchor.isBlank());
        assertFalse("Explicit Hindi fragment is nonempty", fragment.isBlank());
        int within = anchor.indexOf(fragment);
        assertTrue("Explicit Hindi fragment belongs to its anchor", within >= 0);
        assertEquals("Explicit Hindi fragment occurs only once in its anchor", -1,
                anchor.indexOf(fragment, within + 1));
        TextView view = (TextView) privateField(linked, "translation");
        Matcher tokens = Pattern.compile("[\\p{L}\\p{M}\\p{N}]+").matcher(fragment);
        int count = 0;
        while (tokens.find()) {
            linked.clearSelection();
            if (expanded) assertTrue("Open the reading clauses", linked.select(expected, true, false));
            int fragmentStart = hindiFragmentStart(view, anchor, fragment);
            int start = fragmentStart + tokens.start();
            int widthSpec = MeasureSpec.makeMeasureSpec(width, MeasureSpec.EXACTLY);
            view.measure(widthSpec, MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
            view.layout(0, 0, view.getMeasuredWidth(), view.getMeasuredHeight());
            Layout layout = view.getLayout();
            int line = layout.getLineForOffset(start);
            int end = Math.min(fragmentStart + tokens.end(), layout.getLineVisibleEnd(line));
            float right = layout.getLineForOffset(end) == line ? layout.getPrimaryHorizontal(end) : layout.getLineRight(line);
            float x = (layout.getPrimaryHorizontal(start) + right) / 2f + view.getTotalPaddingLeft();
            float y = (layout.getLineTop(line) + layout.getLineBottom(line)) / 2f + view.getTotalPaddingTop();
            long time = SystemClock.uptimeMillis();
            int before = hindiSelection.callbacks;
            MotionEvent down = MotionEvent.obtain(time, time, MotionEvent.ACTION_DOWN, x, y, 0);
            view.dispatchTouchEvent(down);
            down.recycle();
            if (hold) org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idleFor(
                    java.time.Duration.ofMillis(android.view.ViewConfiguration.getLongPressTimeout()
                            + android.view.ViewConfiguration.getTapTimeout() + 25L));
            MotionEvent up = MotionEvent.obtain(time, hold ? SystemClock.uptimeMillis() : time + 35,
                    MotionEvent.ACTION_UP, x, y, 0);
            view.dispatchTouchEvent(up);
            up.recycle();
            hindiSelection.assertGesture(before, expected, hold,
                    "Explicit reverse " + expected.id + " at " + width + " expanded=" + expanded);
            assertSame("Explicit independent reverse target " + expected.id + " for " + tokens.group()
                    + " in " + anchor + " at " + width + " expanded=" + expanded + " hold=" + hold,
                    expected, privateField(linked, "selectedWord"));
            assertEquals("Independent long press pins its expected word", hold, privateField(linked, "pinned"));
            TextView note = (TextView) privateField(linked, "note");
            assertEquals("Independent reverse tap opens the note", TextView.VISIBLE, note.getVisibility());
            count++;
        }
        linked.clearSelection();
        assertTrue("Explicit reverse fragment contains a Hindi token", count > 0);
        return count;
    }

    private static int verifyOracleReverseTouches(LinkedAyahTranslation linked, List<ReadingAlignment.Clause> clauses,
            List<ContentStore.Word> words, ReadingAlignment.Link selected, int width, boolean expanded, boolean hold,
            HindiSelectionProbe hindiSelection) throws Exception {
        TextView view = (TextView) privateField(linked, "translation");
        int offset = 0, count = 0;
        Pattern token = Pattern.compile("[\\p{L}\\p{M}\\p{N}]+");
        for (int clauseIndex = 0; clauseIndex < clauses.size(); clauseIndex++) {
            if (clauseIndex > 0) offset += expanded ? 2 : 1;
            for (ReadingAlignment.Segment segment : clauses.get(clauseIndex).hindi) {
                int segmentStart = offset;
                offset += segment.text.length();
                if (!segment.owners.contains(selected)) continue;
                assertNotNull(segment.link);
                ContentStore.Word expected = words.stream().filter(w -> w.position == segment.link.firstWord
                        && w.id.contains(":W:")).findFirst().orElseThrow();
                Matcher tokens = token.matcher(segment.text);
                while (tokens.find()) {
                    linked.clearSelection();
                    if (expanded) assertTrue("Open the reading clauses", linked.select(expected, true, false));
                    int from = segmentStart + tokens.start();
                    int widthSpec = MeasureSpec.makeMeasureSpec(width, MeasureSpec.EXACTLY);
                    view.measure(widthSpec, MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
                    view.layout(0, 0, view.getMeasuredWidth(), view.getMeasuredHeight());
                    assertEquals(segment.text, view.getText().subSequence(segmentStart, offset).toString());
                    Layout layout = view.getLayout();
                    int line = layout.getLineForOffset(from);
                    int to = Math.min(segmentStart + tokens.end(), layout.getLineVisibleEnd(line));
                    float right = layout.getLineForOffset(to) == line ? layout.getPrimaryHorizontal(to) : layout.getLineRight(line);
                    float x = (layout.getPrimaryHorizontal(from) + right) / 2f + view.getTotalPaddingLeft();
                    float y = (layout.getLineTop(line) + layout.getLineBottom(line)) / 2f + view.getTotalPaddingTop();
                    long time = SystemClock.uptimeMillis();
                    int before = hindiSelection.callbacks;
                    MotionEvent down = MotionEvent.obtain(time, time, MotionEvent.ACTION_DOWN, x, y, 0);
                    view.dispatchTouchEvent(down);
                    down.recycle();
                    if (hold) org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idleFor(
                            java.time.Duration.ofMillis(android.view.ViewConfiguration.getLongPressTimeout()
                                    + android.view.ViewConfiguration.getTapTimeout() + 25L));
                    MotionEvent up = MotionEvent.obtain(time, hold ? SystemClock.uptimeMillis() : time + 35,
                            MotionEvent.ACTION_UP, x, y, 0);
                    view.dispatchTouchEvent(up);
                    up.recycle();
                    hindiSelection.assertGesture(before, expected, hold,
                            "Phrase reverse " + expected.id + " at " + width + " expanded=" + expanded);
                    assertSame("Independent phrase reverse target for " + tokens.group() + " at " + width
                            + " expanded=" + expanded + " hold=" + hold, expected, privateField(linked, "selectedWord"));
                    assertEquals("Long press pins the precise word", hold, privateField(linked, "pinned"));
                    TextView note = (TextView) privateField(linked, "note");
                    assertEquals(expected.id, TextView.VISIBLE, note.getVisibility());
                    count++;
                }
            }
        }
        linked.clearSelection();
        assertTrue("Independent phrase has reverse tap targets", count > 0);
        return count;
    }

    @Test public void juzThirteenAndFourteenSelectPreciseHindiPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
                o(1, 1, 1, p("नाम से")), o(1, 1, 2, p("अल्लाह के")),
                o(1, 1, 3, p("जो बहुत मेहरबान"), p("बेहद रहम करने वाला है", "है")),
                o(1, 1, 4, p("जो बहुत मेहरबान", "जो"), p("बेहद रहम करने वाला है")),
                o(12, 106, 6, p("तो वे")), o(12, 106, 5, p("भी हैं")),
                o(12, 53, 8, p("मगर")), o(12, 53, 9, p("जिस पर"), p("उसकी बात अलग है")),
                o(12, 66, 13, p("सिवा इसके कि", "कि")),
                o(12, 89, 8, p("जब तुम", "जब"), p("तब यूसुफ़", "तब")),
                o(12, 109, 3, p("तुमसे", "से")), o(12, 109, 21, p("इनसे", "से")),
                o(13, 3, 14, p("क़िस्में")), o(13, 3, 15, p("दो-दो")),
                o(13, 3, 20, p("इसमें", "में")), o(13, 3, 21, p("इसमें", "इस")),
                o(14, 43, 4, p("भी न")), o(14, 43, 7, p("उनकी नज़र"), p("पलक")),
                o(15, 2, 3, p("वाले")), o(15, 2, 4, p("इनकार करने")),
                o(15, 2, 5, p("कि काश")), o(15, 15, 7, p("ऐसे लोग हैं")),
                o(15, 38, 3, p("जिसका समय")), o(15, 75, 2, p("इसमें", "में")),
                o(15, 88, 14, p("नर्मी से पेश आओ")),
                o(16, 26, 4, p("इनसे", "से")), o(16, 66, 10, p("बीच से", "से")),
                o(16, 66, 11, p("बीच")), o(16, 84, 14, p("अपनी गलती सुधारने का मौक़ा मिलेगा")),
                o(16, 92, 16, p("एक समुदाय")), o(16, 92, 18, p("ज़्यादा बड़ा")),
                o(16, 92, 19, p("समुदाय से", "से")), o(16, 92, 20, p("दूसरे समुदाय")),
                o(16, 121, 5, p("राह पर", "पर")), o(16, 121, 6, p("राह")),
                o(16, 121, 7, p("सीधी")), o(16, 125, 7, p("अच्छी सीख", "अच्छी")),
                o(16, 125, 11, p("सबसे अच्छे")), o(16, 128, 7, p("उन लोगों"))));
    }

    @Test public void productionTapsForEveryJuzThirteenAndFourteenWord() throws Exception {
        for (int width : new int[] {360, 510}) {
            verifyTraversal(12, 53, 14, 52, 154, 2614, 8, width);
            verifyTraversal(15, 1, 16, 128, 227, 2499, 8, width);
        }
    }

    @Test public void productionTapsForEveryJuzElevenAndTwelveWord() throws Exception {
        for (int width : new int[] {360, 510}) {
            verifyTraversal(9, 93, 11, 5, 151, 2657, 8, width);
            verifyTraversal(11, 6, 12, 52, 170, 2693, 4, width);
        }
    }

    @Test public void juzTwentyOneAndTwentyTwoUsePreciseHindiTouchesWithinTanzilBoundaries() throws Exception {
        for (int[] ref : new int[][] {{29, 45, 1}, {29, 46, 1}, {31, 1, 1}, {32, 30, 1}, {33, 30, 1}, {33, 31, 1}, {36, 27, 1}, {36, 28, 1}, {39, 32, 1}, {41, 46, 1}, {41, 47, 1}, {51, 30, 1}, {51, 31, 1}}) {
            Ayah ayah = ayah(ref[0], ref[1]);
            QuranText view = reader(ayah, words(ayah), (word, owner) -> {}, 510);
            assertEquals("Juz 21/22 touch scope at " + ayah.id, ref[2] == 1, view.useHindiWordTouches);
        }
    }

    @Test public void surahLuqmanKeepsNaturalIsmeinWithSeparateReverseTapTargets() throws Exception {
        verifyLiteralPhrases(List.of(
                o(31, 31, 14, p("इसमें", "में")),
                o(31, 31, 15, p("इसमें", "इस"))));
    }

    @Test public void surahLuqmanGroupedArabicMemberShowsOnlyItsOwnMeaningAndUnderline() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(31, 6);
        List<ContentStore.Word> words = words(ayah);
        QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), 510);
        LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                store.clauses(31, 6), List.of(), theme, false,
                (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                word -> fail("Unexpected details " + word.words.get(0).id));
        assertNotNull(linked);
        ContentStore.Word amusement = words.stream().filter(word -> word.position == 5).findFirst().orElseThrow();
        assertTrue(linked.select(amusement, true, false));
        TextView gloss = (TextView) privateField(linked, "gloss");
        assertTrue(gloss.getText().toString().endsWith("बहलाने वाली"));
        assertArabicUnderlinedWord(arabic, "لَهْوَ");
        TextView note = (TextView) privateField(linked, "note");
        assertTrue(note.getText().toString().contains("मन बहलाने वाली चीज़"));
        assertTrue(note.getText().toString().contains("बहलाने वाली बातें"));
    }

    @Test public void surahSajdahKeepsNaturalIsmeinWithSeparateReverseTapTargets() throws Exception {
        verifyLiteralPhrases(List.of(
                o(32, 26, 14, p("इसमें", "में")),
                o(32, 26, 15, p("इसमें", "इस"))));
    }

    @Test public void surahSajdahGroupedArabicMemberShowsOnlyItsOwnMeaningAndUnderline() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(32, 7);
        List<ContentStore.Word> words = words(ayah);
        QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), 510);
        LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                store.clauses(32, 7), List.of(), theme, false,
                (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                word -> fail("Unexpected details " + word.words.get(0).id));
        assertNotNull(linked);
        ContentStore.Word thing = words.stream().filter(word -> word.position == 4).findFirst().orElseThrow();
        assertTrue(linked.select(thing, true, false));
        TextView gloss = (TextView) privateField(linked, "gloss");
        assertTrue(gloss.getText().toString().endsWith("चीज़"));
        assertArabicUnderlinedWord(arabic, "شَىْءٍ");
        TextView note = (TextView) privateField(linked, "note");
        assertTrue(note.getText().toString().contains("चीज़"));
        assertTrue(note.getText().toString().contains("अपनी पैदा की हुई हर चीज़"));
    }

    @Test public void juzElevenAndTwelveSelectPreciseHindiPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
                o(9, 119, 2, p("वालो")), o(9, 119, 3, p("ईमान")),
                o(10, 2, 17, p("दर्जा है")), o(10, 2, 18, p("इज़्ज़त का")),
                o(10, 22, 37, p("इससे बचा लिया", "से")), o(10, 22, 38, p("इससे बचा लिया", "इस")),
                o(10, 67, 11, p("इसमें", "में")), o(10, 67, 12, p("इसमें", "इस")),
                o(11, 47, 11, p("जिसकी", "की")), o(11, 120, 13, p("इसमें", "इस")),
                o(12, 18, 13, p("अच्छे ढंग से")), o(12, 25, 5, p("पीछे से", "से")),
                o(12, 25, 6, p("पीछे")), o(12, 26, 14, p("आगे से", "से")),
                o(12, 26, 15, p("आगे")), o(12, 27, 6, p("पीछे")), o(12, 28, 6, p("पीछे"))));
    }

    private static int verifyHindiTouches(LinkedAyahTranslation linked, List<ReadingAlignment.Clause> body,
            List<ReadingAlignment.Clause> opening, List<ContentStore.Word> words, int width,
            boolean requireAllWordsLinked, HindiSelectionProbe hindiSelection) throws Exception {
        return verifyHindiTouches(linked, body, opening, words, width, requireAllWordsLinked, false, hindiSelection);
    }

    private static int verifyHindiTouches(LinkedAyahTranslation linked, List<ReadingAlignment.Clause> body,
            List<ReadingAlignment.Clause> opening, List<ContentStore.Word> words, int width,
            boolean requireAllWordsLinked, boolean expanded, HindiSelectionProbe hindiSelection) throws Exception {
        TextView view = (TextView) privateField(linked, "translation");
        if (expanded) linked.select(words.get(0), true, false);
        int widthSpec = MeasureSpec.makeMeasureSpec(width, MeasureSpec.EXACTLY);
        int heightSpec = MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED);
        List<ReadingAlignment.Clause> clauses = new ArrayList<>(opening);
        clauses.addAll(body);
        int offset = 0, count = 0;
        Pattern hindiWord = Pattern.compile("[\\p{L}\\p{M}\\p{N}]+");
        for (int index = 0; index < clauses.size(); index++) {
            boolean afterOpening = !opening.isEmpty() && index == opening.size();
            if (index > 0) offset += expanded || afterOpening ? 2 : 1;
            for (ReadingAlignment.Segment segment : clauses.get(index).hindi) {
                int segmentStart = offset;
                offset += segment.text.length();
                assertEquals(segment.text, view.getText().subSequence(segmentStart, offset).toString());
                if (segment.link == null) {
                    if (requireAllWordsLinked) {
                        assertFalse("Unlinked Hindi text: " + segment.text, hindiWord.matcher(segment.text).find());
                    }
                    continue;
                }
                int prefix = !opening.isEmpty() && index >= opening.size() ? 4 : 0;
                ContentStore.Word expected = words.get(prefix + segment.link.firstWord - 1);
                List<ContentStore.Word> expectedArabic = words.subList(prefix + segment.link.firstWord - 1,
                        prefix + segment.link.lastWord);
                List<String> expectedHindi = clauses.get(index).hindi.stream()
                        .filter(piece -> piece.owners.contains(segment.link))
                        .map(piece -> piece.text.stripLeading()).toList();
                Matcher tokens = hindiWord.matcher(segment.text);
                while (tokens.find()) {
                    view.measure(widthSpec, heightSpec);
                    view.layout(0, 0, view.getMeasuredWidth(), view.getMeasuredHeight());
                    Layout layout = view.getLayout();
                    int start = segmentStart + tokens.start();
                    int line = layout.getLineForOffset(start);
                    int end = Math.min(segmentStart + tokens.end(), layout.getLineVisibleEnd(line));
                    // A soft wrap gives its end caret to the next line. Tap the visible Hindi word on this line.
                    float right = layout.getLineForOffset(end) == line ? layout.getPrimaryHorizontal(end) : layout.getLineRight(line);
                    float x = (layout.getPrimaryHorizontal(start) + right) / 2f
                            + view.getTotalPaddingLeft();
                    float y = (layout.getLineTop(line) + layout.getLineBottom(line)) / 2f + view.getTotalPaddingTop();
                    long time = SystemClock.uptimeMillis();
                    int before = hindiSelection.callbacks;
                    MotionEvent down = MotionEvent.obtain(time, time, MotionEvent.ACTION_DOWN, x, y, 0);
                    MotionEvent up = MotionEvent.obtain(time, time + 35, MotionEvent.ACTION_UP, x, y, 0);
                    try {
                        view.dispatchTouchEvent(down);
                        view.dispatchTouchEvent(up);
                    } finally {
                        down.recycle();
                        up.recycle();
                    }
                    hindiSelection.assertGesture(before, expected, false,
                            "Complete reverse " + expected.id + " at " + width + " expanded=" + expanded);
                    assertSame(expected.id + " Hindi touch on " + tokens.group(), expected, privateField(linked, "selectedWord"));
                    assertEquals("Hindi tap does not pin " + expected.id, false, privateField(linked, "pinned"));
                    assertArabicUnderlinedWords((QuranText) privateField(linked, "arabic"), expectedArabic);
                    assertEquals("Reverse Hindi tap paints only its owner's Hindi spans " + expected.id,
                            expectedHindi, selectedHindi(linked));
                    TextView gloss = (TextView) privateField(linked, "gloss");
                    assertTrue("Reverse Hindi tap exposes its owner's meaning " + expected.id,
                            gloss.getText().toString().endsWith("  ·  " + segment.link.gloss));
                    TextView note = (TextView) privateField(linked, "note");
                    assertEquals("Reverse Hindi tap opens the teaching note " + expected.id,
                            TextView.VISIBLE, note.getVisibility());
                    String lesson = segment.link.teacherNote.isEmpty()
                            ? clauses.get(index).note : segment.link.teacherNote;
                    assertTrue("Reverse Hindi tap keeps the owner's lesson " + expected.id,
                            note.getText().toString().contains(lesson));
                    linked.clearSelection();
                    if (expanded) linked.select(words.get(0), true, false);
                    count++;
                }
            }
        }
        linked.clearSelection();
        return count;
    }

    @Test public void regressionTapsForJuzSeventeenThroughTwenty() throws Exception {
        for (int width : new int[] {360, 510}) {
            verifyTraversal(21, 1, 29, 45, 902, 10249, 36, width);
        }
    }

    @Test public void productionTapsForEveryJuzTwentyOneAndTwentyTwoWord() throws Exception {
        for (int width : new int[] {360, 510}) {
            verifyTraversal(29, 46, 33, 30, 178, 2582, 16, width);
            verifyTraversal(33, 31, 36, 27, 169, 2638, 12, width);
        }
    }

    @Test public void productionTapsForEveryJuzTwentyThreeWord() throws Exception {
        verifyTanzilJuz(23, 357, 2628, 12);
    }

    @Test public void juzTwentyThreeShortHindiTapAndHoldKeepExactTarget() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(36, 28);
        List<ContentStore.Word> words = words(ayah);
        for (int width : new int[] {360, 510}) {
            QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(36, 28), List.of(), theme, false,
                    (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                    word -> fail("Unexpected details " + word.words.get(0).id));
            assertNotNull(linked);
            TextView hindi = (TextView) privateField(linked, "translation");
            for (boolean expanded : new boolean[] {false, true}) {
                for (boolean hold : new boolean[] {false, true}) {
                    linked.clearSelection();
                    if (expanded) linked.select(words.get(9), true, false);
                    touchHindiFragment(hindi, "आसमान से", "से", hold, width);
                    ContentStore.Word selected = (ContentStore.Word) privateField(linked, "selectedWord");
                    assertNotNull("The short Hindi postposition is selected", selected);
                    assertEquals("से selects مِنَ, not the neighboring sky noun", "Q:36:28:W:9", selected.id);
                    assertHindiFragment(linked, hindi, "आसमान से", "से");
                    assertArabicUnderlinedWord(arabic, "مِّنَ");
                    assertEquals("Only a hold pins the selection", hold, privateField(linked, "pinned"));
                }
            }
            linked.clearSelection();
        }
    }

    @Test public void productionTapsForEveryJuzTwentyFourWord() throws Exception {
        verifyTanzilJuz(24, 175, 2520, 8);
    }

    @Test public void productionTapsForEveryJuzTwentyFiveWord() throws Exception {
        verifyTanzilJuz(25, 246, 2668, 16);
    }

    @Test public void productionTapsForEveryJuzTwentySixWord() throws Exception {
        verifyTanzilJuz(26, 195, 2612, 24);
    }

    @Test public void juzTwentyFiveShortHindiTapAndHoldKeepExactTarget() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        Ayah ayah = ayah(41, 47);
        List<ContentStore.Word> words = words(ayah);
        ContentStore.Word expected = words.get(8); // مِنْ, separate from its following noun.
        assertEquals("Q:41:47:W:9", expected.id);
        for (int width : new int[] {360, 510}) {
            QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
            HindiSelectionProbe selection = new HindiSelectionProbe();
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(41, 47), List.of(), theme, false, selection,
                    word -> fail("Unexpected details " + word.words.get(0).id));
            assertNotNull(linked);
            TextView hindi = (TextView) privateField(linked, "translation");
            for (boolean expanded : new boolean[] {false, true}) {
                for (boolean hold : new boolean[] {false, true}) {
                    linked.clearSelection();
                    if (expanded) linked.select(words.get(9), true, false);
                    int before = selection.callbacks;
                    touchHindiFragment(hindi, "अपने खोलों से", "से", hold, width);
                    selection.assertGesture(before, expected, hold,
                            "41:47 से at " + width + " expanded=" + expanded);
                    assertSame("The postposition selects its own Arabic word", expected,
                            privateField(linked, "selectedWord"));
                    assertHindiFragment(linked, hindi, "अपने खोलों से", "से");
                    assertArabicUnderlinedWord(arabic, expected.arabic);
                    assertEquals("Only a hold pins the selection", hold, privateField(linked, "pinned"));
                }
            }
            linked.clearSelection();
        }
    }

    @Test public void productionTapsForEveryJuzTwentyNineWord() throws Exception {
        verifyTanzilJuz(29, 431, 2661, 44);
    }

    @Test public void productionTapsForEveryJuzThirtyWord() throws Exception {
        verifyTanzilJuz(30, 564, 2308, 148);
    }

    @Test public void lastTwoParasOpeningBismillahAtBothWidths() throws Exception {
        verifyOpeningBismillah(67, 114);
    }

    @Test public void lastTwoParasLiteralTargetsAtBothWidths() throws Exception {
        verifyReviewedLiteralTargets("juz-29-30-review", 29, 30);
    }

    @Test public void lastTwoParasReverseOwnersAtBothWidths() throws Exception {
        verifyReviewedReverseTargets("juz-29-30-review", 29, 30);
    }

    @Test public void lastTwoParasIndividualWordMeaningsAtBothWidths() throws Exception {
        verifyReviewedWordMeanings("juz-29-30-review", 29, 30);
    }

    @Test public void juzTwentyFiveAndSixHindiTouchScopeKeepsBothBoundaries() throws Exception {
        for (int width : new int[] {360, 510}) {
            for (int[] ref : new int[][] {{41,46,1}, {41,47,1}, {45,37,1}, {46,1,1},
                    {50,45,1}, {51,1,1}, {51,30,1}, {51,31,1}, {51,60,1}, {52,1,1}}) {
                Ayah ayah = ayah(ref[0], ref[1]);
                QuranText view = reader(ayah, words(ayah), (word, owner) -> {}, width);
                assertEquals("Reviewed Hindi touch scope " + ayah.id + " at " + width,
                        ref[2] == 1, view.useHindiWordTouches);
            }
        }
    }

    @Test public void reviewedOpeningBismillahKeepsFourExactWordMeaningsAtBothWidths() throws Exception {
        verifyOpeningBismillah(37, 41);
    }

    @Test public void juzTwentyFiveAndSixOpeningBismillahKeepsFourExactWordMeanings() throws Exception {
        verifyOpeningBismillah(42, 51);
    }

    private void verifyOpeningBismillah(int firstSurah, int lastSurah) throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        String openingText = "अल्लाह के नाम से, जो बहुत मेहरबान, बेहद रहम करने वाला है।";
        // Shared forward membership is independent of the primary reverse owner:
        // jo selects B3, hai selects B4, while both belong to both mercy descriptions.
        List<List<ExpectedPiece>> forwardPieces = List.of(
                List.of(p(openingText, "नाम से")),
                List.of(p(openingText, "अल्लाह के")),
                List.of(p(openingText, "जो बहुत मेहरबान"), p(openingText, "है")),
                List.of(p(openingText, "जो"), p(openingText, "बेहद रहम करने वाला है")));
        String[] reverseFragments = {"नाम से", "अल्लाह के", "जो बहुत मेहरबान", "बेहद रहम करने वाला है"};
        String[] meanings = {"नाम से", "अल्लाह", "बहुत मेहरबान", "बेहद रहम करने वाला"};
        String[] lessons = {
                "यहाँ अल्लाह का नाम लेकर शुरुआत करने की बात है।",
                "अल्लाह ही का नाम लेकर शुरू किया जा रहा है।",
                "यह अल्लाह की बहुत बड़ी मेहरबानी बताता है।",
                "यह अल्लाह के बेहद रहम करने की बात है।"};
        int openings = 0, arabicChecks = 0, hindiChecks = 0, sharedHindiChecks = 0;
        for (int width : new int[] {360, 510}) {
            for (int surah = firstSurah; surah <= lastSurah; surah++) {
                Ayah ayah = ayah(surah, 1);
                List<ContentStore.Word> words = words(ayah);
                QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
                HindiSelectionProbe selection = new HindiSelectionProbe();
                LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                        store.clauses(surah, 1), store.clauses(1, 1), theme, false,
                        selection,
                        word -> fail("Unexpected details " + word.words.get(0).id));
                assertNotNull(ayah.id, linked);
                TextView hindi = (TextView) privateField(linked, "translation");
                assertTrue("Opening Hindi text is complete " + ayah.id, hindi.getText().toString().startsWith(openingText));
                for (boolean expanded : new boolean[] {false, true}) {
                    for (int index = 0; index < 4; index++) {
                        ContentStore.Word word = words.get(index);
                        ContentStore.Word other = words.get((index + 1) % 4);
                        assertEquals("Opening word identity", ayah.id + ":B:" + (index + 1), word.id);
                        Set<Integer> expected = new HashSet<>();
                        for (ExpectedPiece piece : forwardPieces.get(index)) {
                            int from = hindiFragmentStart(hindi, piece.anchor, piece.text);
                            addMeaningCharacters(expected, hindi.getText().toString(), from, from + piece.text.length());
                        }
                        linked.clearSelection();
                        if (expanded) assertTrue("Open clauses on a different word", linked.select(other, true, false));
                        Layout layout = arabic.getLayout();
                        int start = start(ayah, word), line = layout.getLineForOffset(start);
                        RectF bounds = new RectF();
                        assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, start,
                                Math.min(end(ayah, word), layout.getLineVisibleEnd(line)), line, bounds));
                        assertTrue(word.id, tap(arabic, line, bounds.centerX()));
                        assertSame("Opening Arabic tap selects its own ID", word, privateField(linked, "selectedWord"));
                        assertEquals("Exact disjoint opening forward characters " + word.id,
                                expected, selectedHindiCharacters(linked));
                        assertArabicUnderlinedWord(arabic, word.arabic);
                        assertTrue("Opening individual meaning " + word.id,
                                ((TextView) privateField(linked, "gloss")).getText().toString().endsWith(meanings[index]));
                        assertTrue("Opening individual note " + word.id,
                                ((TextView) privateField(linked, "note")).getText().toString().contains(lessons[index]));
                        arabicChecks++;
                        Matcher tokens = Pattern.compile("[\\p{L}\\p{M}\\p{N}]+").matcher(reverseFragments[index]);
                        while (tokens.find()) {
                            for (boolean hold : new boolean[] {false, true}) {
                                // Preserve every previous first-token hold and add the
                                // final shared copula hold; jo is B3's first token.
                                if (hold && tokens.start() != 0 && !tokens.group().equals("है")) continue;
                                linked.clearSelection();
                                if (expanded) assertTrue("Open clauses on a different word", linked.select(other, true, false));
                                int before = selection.callbacks;
                                touchHindiFragment(hindi, openingText, tokens.group(), hold, width);
                                selection.assertGesture(before, word, hold,
                                        "Opening reverse " + word.id + " token=" + tokens.group()
                                                + " at " + width + " expanded=" + expanded);
                                assertSame("Opening Hindi token keeps its primary Bismillah identity: " + tokens.group(),
                                        word, privateField(linked, "selectedWord"));
                                assertEquals("Opening tap/hold pin state", hold, privateField(linked, "pinned"));
                                assertEquals("Exact disjoint opening reverse highlight " + word.id,
                                        expected, selectedHindiCharacters(linked));
                                assertArabicUnderlinedWord(arabic, word.arabic);
                                assertTrue("Opening reverse meaning " + word.id,
                                        ((TextView) privateField(linked, "gloss")).getText().toString().endsWith(meanings[index]));
                                TextView note = (TextView) privateField(linked, "note");
                                assertEquals("Opening reverse note is visible", TextView.VISIBLE, note.getVisibility());
                                assertTrue("Opening reverse lesson " + word.id, note.getText().toString().contains(lessons[index]));
                                hindiChecks++;
                                if (tokens.group().equals("जो") || tokens.group().equals("है")) sharedHindiChecks++;
                            }
                        }
                        linked.clearSelection();
                    }
                    openings++;
                }
            }
        }
        int count = lastSurah - firstSurah + 1;
        assertEquals("Every reviewed opening at both widths and both layouts", count * 4, openings);
        assertEquals("All four Arabic opening words in every layout", count * 16, arabicChecks);
        assertEquals("Every opening Hindi token tap plus first-token and shared-copula holds", count * 68, hindiChecks);
        assertEquals("Independent jo-to-B3 and hai-to-B4 taps and holds in every layout", count * 16, sharedHindiChecks);
        System.out.printf("Independent Bismillah checks: %d surah openings, %d width/layout instances, %d Arabic taps, %d fresh Hindi tap/hold checks, %d shared jo/hai checks; both widths and both layouts%n",
                count, openings, arabicChecks, hindiChecks, sharedHindiChecks);
    }

    @Test public void juzTwentyThreeAndFourReviewedLiteralTargetsStayExactAtBothWidths() throws Exception {
        verifyReviewedLiteralTargets("juz-23-24-review", 23, 24);
    }

    @Test public void juzTwentyFiveAndSixReviewedLiteralTargetsStayExactAtBothWidths() throws Exception {
        verifyReviewedLiteralTargets("juz-25-26-review", 25, 26);
    }

    private void verifyReviewedLiteralTargets(String directory, int firstJuz, int lastJuz) throws Exception {
        JSONArray rows = new JSONArray(Files.readString(REPO.resolve(
                "docs/easy-hindi-reviews/" + directory + "/literal-cases.json")));
        String metadata = Files.readString(REPO.resolve("source-vault/tanzil/quran-data.js"));
        int start = metadata.indexOf("QuranData.Juz = [");
        assertTrue("Tanzil juz metadata exists", start >= 0);
        String juzSection = metadata.substring(start, metadata.indexOf("];", start));
        Matcher pairs = Pattern.compile("\\[(\\d+),\\s*(\\d+)\\]").matcher(juzSection);
        List<int[]> boundaries = new ArrayList<>();
        while (pairs.find()) boundaries.add(new int[] {Integer.parseInt(pairs.group(1)), Integer.parseInt(pairs.group(2))});
        assertEquals("Thirty juz starts and final sentinel", 31, boundaries.size());
        List<PhraseOracle> cases = new ArrayList<>();
        Set<Integer> coveredJuz = new HashSet<>();
        for (int i = 0; i < rows.length(); i++) {
            JSONObject row = rows.getJSONObject(i);
            String[] ref = row.getString("ref").split(":");
            assertEquals("Surah:ayah fixture reference", 2, ref.length);
            int surah = Integer.parseInt(ref[0]), ayah = Integer.parseInt(ref[1]);
            int juz = 0;
            for (int j = 0; j < 30; j++) {
                int[] boundary = boundaries.get(j);
                if (surah > boundary[0] || surah == boundary[0] && ayah >= boundary[1]) juz = j + 1;
            }
            assertTrue("Literal belongs to the reviewed paras: " + row.getString("ref"), juz >= firstJuz && juz <= lastJuz);
            coveredJuz.add(juz);
            List<ExpectedPiece> pieces = new ArrayList<>();
            JSONArray expected = row.getJSONArray("pieces");
            assertTrue("Independent literal pieces are present", expected.length() > 0);
            for (int p = 0; p < expected.length(); p++) {
                JSONObject piece = expected.getJSONObject(p);
                pieces.add(new ExpectedPiece(piece.getString("anchor"), piece.getString("text")));
            }
            cases.add(new PhraseOracle(surah, ayah, row.getInt("word"), pieces));
        }
        assertEquals("Each reviewed juz has independently reviewed literals",
                firstJuz == lastJuz ? Set.of(firstJuz) : Set.of(firstJuz, lastJuz), coveredJuz);
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(cases, width);
    }

    @Test public void juzTwentyThreeAndFourIndependentHindiReverseTargetsAtBothWidths() throws Exception {
        verifyReviewedReverseTargets("juz-23-24-review", 23, 24);
    }

    @Test public void juzTwentyFiveAndSixIndependentHindiReverseTargetsAtBothWidths() throws Exception {
        verifyReviewedReverseTargets("juz-25-26-review", 25, 26);
    }

    private static boolean inTanzilJuzRange(int firstJuz, int lastJuz, int surah, int ayah) throws IOException {
        String metadata = Files.readString(REPO.resolve("source-vault/tanzil/quran-data.js"));
        Matcher table = Pattern.compile("QuranData\\.Juz\\s*=\\s*\\[(.*?)\\];", Pattern.DOTALL).matcher(metadata);
        assertTrue("Tanzil para boundaries are present", table.find());
        Matcher pair = Pattern.compile("\\[(\\d+),\\s*(\\d+)\\]").matcher(table.group(1));
        List<int[]> starts = new ArrayList<>();
        while (pair.find()) starts.add(new int[] {Integer.parseInt(pair.group(1)), Integer.parseInt(pair.group(2))});
        assertEquals("Thirty para starts and end sentinel", 31, starts.size());
        int[] first = starts.get(firstJuz - 1), after = starts.get(lastJuz);
        return (surah > first[0] || surah == first[0] && ayah >= first[1])
                && (surah < after[0] || surah == after[0] && ayah < after[1]);
    }

    private void verifyReviewedReverseTargets(String directory, int firstJuz, int lastJuz) throws Exception {
        JSONArray rows = new JSONArray(Files.readString(REPO.resolve(
                "docs/easy-hindi-reviews/" + directory + "/reverse-cases.json")));
        assertTrue("Independently authored reverse targets are present", rows.length() > 0);
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (int width : new int[] {360, 510}) {
            int checks = 0;
            for (int i = 0; i < rows.length(); i++) {
                JSONObject oracle = rows.getJSONObject(i);
                String[] ref = oracle.getString("ref").split(":");
                assertEquals("Independent reverse reference has surah and ayah", 2, ref.length);
                int surah = Integer.parseInt(ref[0]), number = Integer.parseInt(ref[1]);
                assertTrue("Reverse case belongs to the reviewed paras", inTanzilJuzRange(firstJuz, lastJuz, surah, number));
                Ayah ayah = ayah(surah, number);
                List<ContentStore.Word> words = words(ayah);
                QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
                HindiSelectionProbe selection = new HindiSelectionProbe();
                List<ReadingAlignment.Clause> opening = number == 1 && surah != 1 && surah != 9
                        ? store.clauses(1, 1) : List.of();
                LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                        store.clauses(surah, number), opening, theme, false, selection,
                        word -> fail("Unexpected details " + word.words.get(0).id));
                assertNotNull(oracle.getString("ref"), linked);
                for (boolean expanded : new boolean[] {false, true}) {
                    for (boolean hold : new boolean[] {false, true}) {
                        // Expected primary Arabic identity comes only from the reviewer's
                        // fixture, never from span ownership or an Arabic-forward selection.
                        checks += verifyExplicitReverseTouches(linked, words, oracle,
                                width, expanded, hold, selection);
                    }
                }
                linked.clearSelection();
            }
            System.out.printf("Independent Juz%d–%d reverse fixtures at %d px: %d cases, %d fresh tap/hold checks in both layouts%n",
                    firstJuz, lastJuz, width, rows.length(), checks);
        }
    }

    @Test public void juzTwentyThreeAndFourReviewedWordMeaningsAreVisibleAtBothWidths() throws Exception {
        verifyReviewedWordMeanings("juz-23-24-review", 23, 24);
    }

    @Test public void juzTwentyFiveAndSixReviewedWordMeaningsAreVisibleAtBothWidths() throws Exception {
        verifyReviewedWordMeanings("juz-25-26-review", 25, 26);
    }

    @Test public void juzTwentyFiveAndSixReviewedBaseMeaningsAreVisibleAtBothWidths() throws Exception {
        verifyReviewedWordMeanings("juz-25-26-review", 25, 26, "base-cases.json");
    }

    private void verifyReviewedWordMeanings(String directory, int firstJuz, int lastJuz) throws Exception {
        verifyReviewedWordMeanings(directory, firstJuz, lastJuz, "note-cases.json");
    }

    private void verifyReviewedWordMeanings(String directory, int firstJuz, int lastJuz, String file) throws Exception {
        boolean baseOnly = file.equals("base-cases.json");
        JSONArray rows = new JSONArray(Files.readString(REPO.resolve(
                "docs/easy-hindi-reviews/" + directory + "/" + file)));
        assertTrue("Independent reviewed word notes are present", rows.length() > 0);
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue(store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        for (int width : new int[] {360, 510}) {
            for (int i = 0; i < rows.length(); i++) {
                JSONObject row = rows.getJSONObject(i);
                String[] ref = row.getString("ref").split(":");
                int surah = Integer.parseInt(ref[0]), number = Integer.parseInt(ref[1]);
                assertTrue("Meaning case belongs to the reviewed paras",
                        inTanzilJuzRange(firstJuz, lastJuz, surah, number));
                int position = row.getInt("word");
                String expectedBase = row.getString("base");
                String expectedContext = baseOnly ? row.optString("context", "") : row.getString("context");
                String expectedNote = baseOnly ? row.optString("noteContains", "") : row.getString("noteContains");
                assertFalse("Reviewed base meaning is nonempty", expectedBase.isBlank());
                if (!baseOnly) {
                    assertFalse("Reviewed context meaning is nonempty", expectedContext.isBlank());
                    assertFalse("Reviewed note is nonempty", expectedNote.isBlank());
                }
                Ayah ayah = ayah(surah, number);
                List<ContentStore.Word> words = words(ayah);
                ContentStore.Word word = words.stream().filter(w -> w.position == position && w.id.contains(":W:")).findFirst().orElseThrow();
                List<ReadingAlignment.Clause> clauses = store.clauses(surah, number);
                QuranText arabic = reader(ayah, words, (w, owner) -> fail("Unexpected fallback " + w.id), width);
                LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                        clauses, List.of(), theme, false,
                        (owner, w, fromArabic, hold) -> owner.select(w, fromArabic, hold),
                        w -> fail("Unexpected details " + w.words.get(0).id));
                assertNotNull(word.id, linked);
                Layout layout = arabic.getLayout();
                int start = start(ayah, word), line = layout.getLineForOffset(start);
                RectF bounds = new RectF();
                assertTrue(new RoundedTextHighlight(context).boundsForLine(layout, start,
                        Math.min(end(ayah, word), layout.getLineVisibleEnd(line)), line, bounds));
                assertTrue(word.id, tap(arabic, line, bounds.centerX()));
                assertSame("Reviewed note belongs to the tapped Arabic word", word, privateField(linked, "selectedWord"));
                ReadingAlignment.Clause clause = expectedClause(clauses, position);
                ReadingAlignment.Link link = clause.links.stream().filter(value -> value.firstWord <= position && value.lastWord >= position).findFirst().orElseThrow();
                ReadingAlignment.WordMeaning member = clause.wordMeanings.get(position);
                String actualBase = member == null ? link.baseMeaning : member.baseMeaning;
                assertEquals("Exact reviewed base meaning " + word.id, expectedBase, actualBase);
                TextView gloss = (TextView) privateField(linked, "gloss");
                if (!expectedContext.isEmpty()) assertTrue("Popup shows the reviewed context " + word.id + "; actual=" + gloss.getText(),
                        gloss.getText().toString().endsWith("  ·  " + expectedContext));
                TextView note = (TextView) privateField(linked, "note");
                assertEquals("Reviewed note is visible " + word.id, TextView.VISIBLE, note.getVisibility());
                String visible = note.getText().toString();
                if (!expectedNote.isEmpty()) assertTrue("Popup explains the reviewed note " + word.id + "; actual=" + visible, visible.contains(expectedNote));
                String actualContext = member == null ? link.gloss : member.contextMeaning;
                if (!expectedBase.equals(actualContext)) {
                    assertTrue("Popup shows the separate base meaning " + word.id + "; actual=" + visible,
                            visible.lines().anyMatch(value -> value.equals("आम अर्थ: " + expectedBase)));
                }
                linked.clearSelection();
            }
        }
        System.out.println("Independent visible " + (baseOnly ? "base" : "base/context/note")
                + " cases at both widths: " + rows.length());
    }

    @Test public void juzTwentyOneAndTwentyTwoSelectReviewedHindiWords() throws Exception {
        verifyLiteralPhrases(List.of(
                o(29, 46, 3, p("वालों से")), o(29, 46, 4, p("किताब")),
                o(31, 14, 7, p("कमज़ोरी पर कमज़ोरी", "पर")), o(32, 7, 3, p("हर")), o(32, 7, 4, p("चीज़")),
                o(33, 41, 5, p("अल्लाह को")), o(34, 16, 4, p("सैलाब")),
                o(34, 16, 5, p("बाँध का")), o(35, 20, 2, p("अँधेरे")),
                o(35, 21, 2, p("छाँव")), o(36, 15, 11, p("कुछ"))));
    }

    @Test public void juzTwentySevenAndTwentyEightBidirectionalWordTaps() throws Exception {
        verifyTanzilJuz(27, 399, 2528, 24);
        verifyTanzilJuz(28, 137, 2618, 36);
    }

    @Test public void juzTwentySevenAndEightReviewedLiteralTargetsStayExactAtBothWidths() throws Exception {
        verifyReviewedLiteralTargets("juz-27-28-focused-audit-2026-12-06", 27, 28);
    }

    @Test public void juzTwentySevenAndEightIndependentHindiReverseTargetsAtBothWidths() throws Exception {
        verifyReviewedReverseTargets("juz-27-28-focused-audit-2026-12-06", 27, 28);
    }

    @Test public void juzTwentySevenAndEightReviewedWordMeaningsAreVisibleAtBothWidths() throws Exception {
        verifyReviewedWordMeanings("juz-27-28-focused-audit-2026-12-06", 27, 28);
    }

    @Test public void juzTwentySevenAndEightHindiTouchScopeKeepsBothBoundaries() throws Exception {
        for (int width : new int[] {360, 510}) {
            for (int[] ref : new int[][] {{41,46,1}, {41,47,1}, {46,1,1},
                    {51,30,1}, {51,31,1}, {57,29,1}, {58,1,1},
                    {66,12,1}, {67,1,1}, {77,50,1}, {78,1,1}, {114,6,1}}) {
                Ayah ayah = ayah(ref[0], ref[1]);
                QuranText view = reader(ayah, words(ayah), (word, owner) -> {}, width);
                assertEquals("Juz 27/28 preserves the reviewed touch scope " + ayah.id + " at " + width,
                        ref[2] == 1, view.useHindiWordTouches);
            }
        }
    }

    @Test public void juzTwentySevenAndEightOpeningBismillahKeepsFourExactWordMeanings() throws Exception {
        // Surah 51 begins in Juz 26; only the fifteen openings 52–66 belong here.
        verifyOpeningBismillah(52, 66);
    }

    @Test public void productionTapAndLinkedSpansForEveryJuzOneToTenBodyAndOpeningWord() throws Exception {
        verifyTraversal(1, 1, 9, 92, 1327, 25527, 28, 510);
    }

    @Test public void productionTapAndLinkedSpansForEveryJuzTenToTwentyBodyAndOpeningWord() throws Exception {
        verifyTraversal(8, 41, 29, 45, 2185, 28532, 80, 510);
    }

    @Test public void productionTapAndLinkedSpansForEveryJuzTwentyToThirtyBodyAndOpeningWord() throws Exception {
        verifyTraversal(27, 56, 114, 6, 3022, 28317, 348, 510);
    }

    @Test public void productionTapAndLinkedSpansForEveryJuzTwentyToThirtyWordAtNarrowWidth() throws Exception {
        verifyTraversal(27, 56, 114, 6, 3022, 28317, 348, 360);
    }

    private void verifyTraversal(int firstSurah, int firstAyah, int lastSurah, int lastAyah,
            int expectedAyahs, int expectedBody, int expectedOpening, int width) throws Exception {
        verifyTraversal(firstSurah, firstAyah, lastSurah, lastAyah,
                expectedAyahs, expectedBody, expectedOpening, width, false);
    }

    private void verifyTraversal(int firstSurah, int firstAyah, int lastSurah, int lastAyah,
            int expectedAyahs, int expectedBody, int expectedOpening, int width,
            boolean exhaustiveHindi) throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        assertTrue("Shipped manifest opens", store.available());
        Appearance theme = new Appearance();
        theme.reducedEffects = true;
        boolean firstJuzOnly = firstSurah == 1 && firstAyah == 1 && lastSurah == 2 && lastAyah == 141;
        boolean secondJuzOnly = firstSurah == 2 && firstAyah == 142 && lastSurah == 2 && lastAyah == 252;
        boolean thirdJuzOnly = firstSurah == 2 && firstAyah == 253 && lastSurah == 3 && lastAyah == 92;
        boolean fourthJuzOnly = firstSurah == 3 && firstAyah == 93 && lastSurah == 4 && lastAyah == 23;
        boolean fifthJuzOnly = firstSurah == 4 && firstAyah == 24 && lastSurah == 4 && lastAyah == 147;
        boolean sixthJuzOnly = firstSurah == 4 && firstAyah == 148 && lastSurah == 5 && lastAyah == 81;
        boolean seventhJuzOnly = firstSurah == 5 && firstAyah == 82 && lastSurah == 6 && lastAyah == 110;
        boolean eighthJuzOnly = firstSurah == 6 && firstAyah == 111 && lastSurah == 7 && lastAyah == 87;
        boolean ninthJuzOnly = firstSurah == 7 && firstAyah == 88 && lastSurah == 8 && lastAyah == 40;
        boolean tenthJuzOnly = firstSurah == 8 && firstAyah == 41 && lastSurah == 9 && lastAyah == 92;
        boolean eleventhJuzOnly = firstSurah == 9 && firstAyah == 93 && lastSurah == 11 && lastAyah == 5;
        boolean twelfthJuzOnly = firstSurah == 11 && firstAyah == 6 && lastSurah == 12 && lastAyah == 52;
        boolean thirteenthJuzOnly = firstSurah == 12 && firstAyah == 53 && lastSurah == 14 && lastAyah == 52;
        boolean fourteenthJuzOnly = firstSurah == 15 && firstAyah == 1 && lastSurah == 16 && lastAyah == 128;
        boolean fifteenOrSixteen = (firstSurah == 17 && firstAyah == 1 && lastSurah == 18 && lastAyah == 74)
                || (firstSurah == 18 && firstAyah == 75 && lastSurah == 20 && lastAyah == 135);
        boolean juz17through20 = firstSurah == 21 && firstAyah == 1 && lastSurah == 29 && lastAyah == 45;
        boolean juz21or22 = (firstSurah == 29 && firstAyah == 46 && lastSurah == 33 && lastAyah == 30)
                || (firstSurah == 33 && firstAyah == 31 && lastSurah == 36 && lastAyah == 27);
        boolean juz23or24 = (firstSurah == 36 && firstAyah == 28 && lastSurah == 39 && lastAyah == 31)
                || (firstSurah == 39 && firstAyah == 32 && lastSurah == 41 && lastAyah == 46);
        int hindiTouches = 0;
        int ayahCount = 0, bodyCount = 0, openingCount = 0, localGroupNotes = 0;
        try (var source = Files.lines(REPO.resolve("source-vault/tanzil/quran-uthmani.txt"))) {
            for (String line : (Iterable<String>) source::iterator) {
                if (!line.matches("^\\d+\\|\\d+\\|.*")) continue;
                String[] parts = line.split("\\|", 3);
                int surah = Integer.parseInt(parts[0]), number = Integer.parseInt(parts[1]);
                if (surah < firstSurah || surah == firstSurah && number < firstAyah) continue;
                if (surah > lastSurah || surah == lastSurah && number > lastAyah) break;
                ayahCount++;
                Ayah ayah = new Ayah(surah, number, parts[2], "", ayahCount - 1);
                List<ContentStore.Word> words = words(ayah);
                QuranText text = reader(ayah, words, (word, owner) -> fail("Unexpected source fallback " + word.id), width);
                Layout layout = text.getLayout();
                List<ReadingAlignment.Clause> body = store.clauses(surah, number);
                List<ReadingAlignment.Clause> opening = number == 1 && surah != 1 && surah != 9 ? store.clauses(1, 1) : List.of();
                Consumer<LinkedAyahTranslation.DetailsSelection> badFallback = selection -> fail("Unexpected word sheet " + selection.words.get(0).id);
                HindiSelectionProbe hindiSelection = new HindiSelectionProbe();
                LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, text, words, body, opening, theme,
                        false, hindiSelection, badFallback);
                assertNotNull(ayah.id, linked);
                if (firstJuzOnly || secondJuzOnly || thirdJuzOnly || fourthJuzOnly || fifthJuzOnly || sixthJuzOnly || seventhJuzOnly || eighthJuzOnly || ninthJuzOnly || tenthJuzOnly
                        || eleventhJuzOnly || twelfthJuzOnly || thirteenthJuzOnly || fourteenthJuzOnly || fifteenOrSixteen || juz17through20 || juz21or22 || juz23or24 || exhaustiveHindi) {
                    int collapsedTouches = verifyHindiTouches(linked, body, opening, words, width,
                            firstJuzOnly || secondJuzOnly || thirteenthJuzOnly || fourteenthJuzOnly || fifteenOrSixteen || juz17through20 || juz21or22 || juz23or24 || exhaustiveHindi, hindiSelection);
                    hindiTouches += collapsedTouches;
                    if (exhaustiveHindi || firstJuzOnly || secondJuzOnly || thirdJuzOnly || fourthJuzOnly || fifthJuzOnly) {
                        assertEquals("Every Hindi target also works with expanded reading clauses " + ayah.id,
                                collapsedTouches, verifyHindiTouches(linked, body, opening, words, width, exhaustiveHindi || firstJuzOnly || secondJuzOnly, true, hindiSelection));
                    }
                }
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
                    if (juz23or24 || fifthJuzOnly || exhaustiveHindi) {
                        assertTrue("Every Arabic link owns visible Hindi meaning characters " + word.id,
                                expectedFragments.stream().anyMatch(fragment -> Pattern.compile("[\\p{L}\\p{M}\\p{N}]").matcher(fragment).find()));
                    }
                    int start = start(ayah, word);
                    int lineNo = layout.getLineForOffset(start);
                    int end = Math.min(end(ayah, word), layout.getLineVisibleEnd(lineNo));
                    assertTrue("Glyph advance " + word.id, geometry.boundsForLine(layout, start, end, lineNo, bounds));
                    assertTrue("Tap delivered " + word.id, tap(text, lineNo, bounds.centerX()));
                    assertSame("Selected exact Arabic ID " + word.id, word, privateField(linked, "selectedWord"));
                    assertEquals("Selected Hindi spans " + word.id, expectedFragments, selectedHindi(linked));
                    ReadingAlignment.WordMeaning specific = expected.wordMeanings.get(position);
                    int passageOffset = pre || opening.isEmpty() ? 0 : 4;
                    assertArabicUnderlinedWords(text, specific != null ? List.of(word)
                            : words.subList(passageOffset + expectedLink.firstWord - 1,
                                    passageOffset + expectedLink.lastWord));
                    if ((firstJuzOnly || secondJuzOnly || fifthJuzOnly || juz23or24) && expectedLink.firstWord != expectedLink.lastWord) {
                        assertNotNull("Every Arabic phrase member keeps its own meaning " + word.id, specific);
                        assertFalse("Phrase member base meaning " + word.id, specific.baseMeaning.isBlank());
                        assertFalse("Phrase member context meaning " + word.id, specific.contextMeaning.isBlank());
                        assertFalse("Phrase member teaching note " + word.id, specific.teacherNote.isBlank());
                    }
                    String expectedVisibleMeaning = specific == null || specific.contextMeaning.isEmpty()
                            ? expectedLink.gloss : specific.contextMeaning;
                    if (exhaustiveHindi || fifthJuzOnly) {
                        assertFalse("Every Arabic word has a meaning " + word.id, expectedVisibleMeaning.isBlank());
                        if (expectedLink.firstWord != expectedLink.lastWord) {
                            assertNotNull("A phrase member has its own word meaning " + word.id, specific);
                            assertFalse("A phrase member has its own context meaning " + word.id, specific.contextMeaning.isBlank());
                        }
                        String base = specific == null ? expectedLink.baseMeaning : specific.baseMeaning;
                        assertFalse("Every Arabic word has a base meaning " + word.id, base.isBlank());
                        if (!base.equals(expectedVisibleMeaning)) {
                            assertTrue("Word base is visible on tap " + word.id, note.getText().toString().contains(base));
                        }
                    }
                    assertTrue("Inline meaning " + word.id, gloss.getText().toString().endsWith(expectedVisibleMeaning));
                    assertEquals("Note visible on tap " + word.id, TextView.VISIBLE, note.getVisibility());
                    String sharedNote = expectedLink.teacherNote.isEmpty() ? expected.note : expectedLink.teacherNote;
                    if (exhaustiveHindi || fifthJuzOnly) assertFalse("Every Arabic word has a learning note " + word.id, sharedNote.isBlank());
                    assertTrue("Local phrase or word lesson " + word.id, note.getText().toString().contains(sharedNote));
                    if (specific != null) {
                        localGroupNotes++;
                        String visibleNote = note.getText().toString();
                        assertTrue("Word-level lesson inside a phrase " + word.id,
                                visibleNote.contains(specific.teacherNote));
                        if (!specific.contextMeaning.equals(expectedLink.gloss)) {
                            assertTrue("Word-level context inside a phrase " + word.id,
                                    visibleNote.contains(specific.contextMeaning));
                        }
                        if (!specific.baseMeaning.equals(expectedLink.gloss)
                                && !specific.baseMeaning.equals(specific.contextMeaning)) {
                            assertTrue("Word-level base inside a phrase " + word.id,
                                    visibleNote.contains(specific.baseMeaning));
                        }
                    }
                    linked.clearSelection();
                }
            }
        }
        // Reviewed sentence repairs change the token totals: 2:14 -1 and 2:83 +3;
        // 2:196 adds the addressed "तुम" (+1), and 2:210 restores the predicate (+3).
        if (firstJuzOnly) assertEquals("Linked Hindi words in the first juz", 5445, hindiTouches);
        if (secondJuzOnly) assertEquals("Linked Hindi words in the second juz", 5547, hindiTouches);
        if (thirdJuzOnly) assertEquals("Linked Hindi words in the third juz", 5715, hindiTouches);
        if (fourthJuzOnly) assertEquals("Linked Hindi words in the fourth juz", 5552, hindiTouches);
        // The 1.3.28 Hindi reread has 5,440 lexical runs inside owner segments:
        // 44 neutral runs and 5,396 linked targets. Counts are independently
        // recorded per verse in juz-05-hindi-reread-2026-12-06/hindi-target-counts.json.
        if (fifthJuzOnly) assertEquals("Linked Hindi words in the fifth juz", 5396, hindiTouches);
        if (sixthJuzOnly) assertEquals("Linked Hindi words in the sixth juz", 5436, hindiTouches);
        if (seventhJuzOnly) assertEquals("Linked Hindi words in the seventh juz", 6040, hindiTouches);
        if (eighthJuzOnly) assertEquals("Linked Hindi words in the eighth juz", 5591, hindiTouches);
        if (ninthJuzOnly) assertEquals("Linked Hindi words in the ninth juz", 5487, hindiTouches);
        if (tenthJuzOnly) assertEquals("Linked Hindi words in the tenth juz", 5347, hindiTouches);
        if (eleventhJuzOnly) assertEquals("Linked Hindi words in the eleventh juz", 5848, hindiTouches);
        if (twelfthJuzOnly) assertEquals("Linked Hindi words in the twelfth juz", 5850, hindiTouches);
        if (juz21or22) assertEquals("Every linked Hindi word in the reviewed juz",
                firstSurah == 29 ? 5452 : 5510, hindiTouches);
        assertEquals(expectedAyahs, ayahCount);
        assertEquals(expectedBody, bodyCount);
        assertEquals(expectedOpening, openingCount);
        if (!fourthJuzOnly && !juz23or24 && !exhaustiveHindi) assertTrue("Authored word notes within a shared phrase are present", localGroupNotes > 0);
        if (exhaustiveHindi) assertTrue("Every para includes reverse Hindi touch targets", hindiTouches > 0);
        System.out.printf("Native Android reader at %d px checked %,d ayahs, %,d exact Arabic body touch targets, %,d opening touch targets, %,d Hindi touch targets, and %d group member meanings%n",
                width, ayahCount, bodyCount, openingCount, hindiTouches, localGroupNotes);
        if (exhaustiveHindi || thirdJuzOnly || fourthJuzOnly || fifthJuzOnly) System.out.printf("All %,d Hindi targets also passed expanded-clause taps at %d px%n", hindiTouches, width);
    }

    private void verifyParaThreeFourReverseCase(int surah, int number, int position,
            String anchor, String fragment) throws Exception {
        // These Arabic positions come from the reviewed Arabic words, not from
        // the production Hindi arrays. Each gesture must make a fresh callback.
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        JSONObject oracle = new JSONObject().put("word", position).put("anchor", anchor).put("text", fragment);
        for (int width : new int[] {360, 510}) {
            Ayah ayah = ayah(surah, number);
            List<ContentStore.Word> words = words(ayah);
            QuranText arabic = reader(ayah, words, (word, owner) -> fail("Unexpected fallback " + word.id), width);
            HindiSelectionProbe selection = new HindiSelectionProbe();
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(surah, number), List.of(), new Appearance(), false, selection,
                    details -> fail("Unexpected details action"));
            for (boolean expanded : new boolean[] {false, true}) for (boolean hold : new boolean[] {false, true}) {
                verifyExplicitReverseTouches(linked, words, oracle, width, expanded, hold, selection);
            }
            linked.clearSelection();
        }
    }

    @Test public void paraThreeFourDeathHasItsOwnPrimaryTarget() throws Exception {
        verifyParaThreeFourReverseCase(3, 143, 4, "मौत से तुम्हारा", "मौत");
        verifyParaThreeFourReverseCase(3, 143, 2, "पहले तुम उसी", "तुम");
    }

    @Test public void paraThreeFourFinalLiteralSelectionsStayExactAtBothWidths() throws Exception {
        verifyReviewedLiteralTargets("juz-03-04-final-audit-2026-12-06", 3, 4);
    }

    @Test public void paraThreeFourFinalLexicalBasesStayVisibleAtBothWidths() throws Exception {
        verifyReviewedWordMeanings("juz-03-04-final-audit-2026-12-06", 3, 4, "base-cases.json");
    }

    @Test public void paraThreeFourContextNotesExplainSharedAndLiteralMeanings() throws Exception {
        verifyReviewedWordMeanings("juz-03-04-final-audit-2026-12-06", 3, 4);
    }

    @Test public void paraThreeFourExclusiveParticleHasItsOwnPrimaryTarget() throws Exception {
        verifyParaThreeFourReverseCase(3, 65, 11, "उनके बाद ही", "ही");
    }

    @Test public void paraThreeFourSharedAddresseeIncludesBothGroups() throws Exception {
        // لِلَّذِينَ is the primary reverse owner, while وَالْأُمِّيِّينَ also
        // contributes the shared addressee. A correct primary alone is insufficient.
        verifyParaThreeFourReverseCase(3, 20, 10, "उनसे पूछो", "उनसे");
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(List.of(
                o(3,20,13,p("और जिन्हें पहले अल्लाह की किताब नहीं दी गई"),p("उनसे पूछो","उनसे"))
        ), width);
    }

    @Test public void paraThreeFourInsertedConjunctionRemainsNeutral() throws Exception {
        verifyParaThreeFourNeutralFragment(2, 273, "रोक दिए गए हैं और ज़मीन", "और");
        verifyParaThreeFourNeutralFragment(3, 4, "और बदला लेने वाला है", "और");
        verifyParaThreeFourNeutralFragment(3, 6, "और हर काम समझ-बूझ से करता है", "और");
        verifyParaThreeFourNeutralFragment(3, 99, "और उसे टेढ़ा", "और");
        verifyParaThreeFourNeutralFragment(3, 126, "और हर काम समझदारी से करता है", "और");
        verifyParaThreeFourNeutralFragment(4, 4, "ख़ुशी और बेफ़िक्री से", "और");
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(List.of(
                o(3,4,17,p("बदला लेने वाला है")),
                o(3,4,18,p("बदला लेने वाला है")),
                o(3,6,13,p("हर काम समझ-बूझ से करता है")),
                o(3,126,17,p("हर काम समझदारी से करता है")),
                o(4,4,14,p("बेफ़िक्री"),p("बेफ़िक्री से", "से"))
        ), width);
    }

    @Test public void paraThreeFourRootWawDoesNotInventAConjunction() throws Exception {
        // وَدُّوا starts with root w-d-d. Its initial waw is not an Arabic
        // coordinating conjunction and cannot own the added Hindi connector.
        verifyParaThreeFourNeutralFragment(3, 118, "छोड़ते और चाहते हैं", "और");
        for (int width : new int[] {360, 510}) verifyLiteralPhrases(List.of(
                o(3,118,12,p("वे तुम्हें", "वे"),p("चाहते हैं"))
        ), width);
    }

    private void verifyParaThreeFourNeutralFragment(int surah, int number, String anchor, String fragment) throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        for (int width : new int[] {360, 510}) {
            Ayah ayah = ayah(surah, number);
            List<ContentStore.Word> words = words(ayah);
            QuranText arabic = reader(ayah, words, (word, owner) -> {}, width);
            HindiSelectionProbe selection = new HindiSelectionProbe();
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                    store.clauses(surah,number), List.of(), new Appearance(), false, selection,
                    details -> fail("Unexpected details action"));
            TextView hindi = (TextView) privateField(linked, "translation");
            for (boolean expanded : new boolean[] {false, true}) for (boolean hold : new boolean[] {false, true}) {
                linked.clearSelection();
                if (expanded) linked.select(words.get(0), true, false);
                Object beforeWord = privateField(linked, "selectedWord");
                Set<Integer> beforePaint = selectedHindiCharacters(linked);
                int beforeCallbacks = selection.callbacks;
                touchHindiFragment(hindi, anchor, fragment, hold, width);
                assertEquals("The added Hindi conjunction has no Arabic selection callback", beforeCallbacks, selection.callbacks);
                assertSame("A neutral conjunction keeps the existing selection", beforeWord, privateField(linked, "selectedWord"));
                assertEquals("A neutral conjunction adds no highlight", beforePaint, selectedHindiCharacters(linked));
                assertEquals("A neutral conjunction cannot pin a word", false, privateField(linked, "pinned"));
            }
            linked.clearSelection();
        }
    }

    @Test public void paraThreeFourAllNeutralTokensIgnoreTapsAndHolds() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        Pattern tokenPattern = Pattern.compile("\\S+");
        int checks = 0, reviewedAyahs = 0;
        for (int width : new int[] {360, 510}) {
            for (int surah = 2; surah <= 4; surah++) {
                int first = surah == 2 ? 253 : 1;
                int last = surah == 2 ? 286 : surah == 3 ? 200 : 23;
                for (int number = first; number <= last; number++) {
                    List<ReadingAlignment.Clause> body = store.clauses(surah, number);
                    List<ReadingAlignment.Clause> opening = number == 1 ? store.clauses(1, 1) : List.of();
                    List<ReadingAlignment.Clause> clauses = new ArrayList<>(opening);
                    clauses.addAll(body);
                    if (clauses.stream().flatMap(clause -> clause.hindi.stream())
                            .noneMatch(segment -> segment.link == null && !segment.text.isBlank())) continue;
                    reviewedAyahs++;
                    Ayah ayah = ayah(surah, number);
                    List<ContentStore.Word> words = words(ayah);
                    QuranText arabic = reader(ayah, words, (word, owner) -> {}, width);
                    HindiSelectionProbe selection = new HindiSelectionProbe();
                    LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                            body, opening, new Appearance(), false, selection,
                            details -> fail("Unexpected details action"));
                    TextView hindi = (TextView) privateField(linked, "translation");
                    for (boolean expanded : new boolean[] {false, true}) {
                        int offset = 0;
                        for (int c = 0; c < clauses.size(); c++) {
                            if (c > 0) offset += expanded || !opening.isEmpty() && c == opening.size() ? 2 : 1;
                            for (ReadingAlignment.Segment segment : clauses.get(c).hindi) {
                                int segmentStart = offset;
                                offset += segment.text.length();
                                if (segment.link != null) continue;
                                Matcher tokens = tokenPattern.matcher(segment.text);
                                while (tokens.find()) for (boolean hold : new boolean[] {false, true}) {
                                    linked.clearSelection();
                                    if (expanded) linked.select(words.get(0), true, false);
                                    assertEquals(segment.text, hindi.getText().subSequence(segmentStart, offset).toString());
                                    Object beforeWord = privateField(linked, "selectedWord");
                                    Set<Integer> beforePaint = selectedHindiCharacters(linked);
                                    int before = selection.callbacks;
                                    int start = segmentStart + tokens.start(), end = segmentStart + tokens.end();
                                    int spec = MeasureSpec.makeMeasureSpec(width, MeasureSpec.EXACTLY);
                                    hindi.measure(spec, MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
                                    hindi.layout(0, 0, hindi.getMeasuredWidth(), hindi.getMeasuredHeight());
                                    Layout layout = hindi.getLayout();
                                    int line = layout.getLineForOffset(start);
                                    end = Math.min(end, layout.getLineVisibleEnd(line));
                                    float right = layout.getLineForOffset(end) == line
                                            ? layout.getPrimaryHorizontal(end) : layout.getLineRight(line);
                                    float x = (layout.getPrimaryHorizontal(start) + right) / 2f + hindi.getTotalPaddingLeft();
                                    float y = (layout.getLineTop(line) + layout.getLineBottom(line)) / 2f + hindi.getTotalPaddingTop();
                                    long time = SystemClock.uptimeMillis();
                                    MotionEvent down = MotionEvent.obtain(time, time, MotionEvent.ACTION_DOWN, x, y, 0);
                                    hindi.dispatchTouchEvent(down);
                                    down.recycle();
                                    if (hold) org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idleFor(
                                            java.time.Duration.ofMillis(android.view.ViewConfiguration.getLongPressTimeout()
                                                    + android.view.ViewConfiguration.getTapTimeout() + 25L));
                                    MotionEvent up = MotionEvent.obtain(time, hold ? SystemClock.uptimeMillis() : time + 35,
                                            MotionEvent.ACTION_UP, x, y, 0);
                                    hindi.dispatchTouchEvent(up);
                                    up.recycle();
                                    String label = ayah.id + " neutral " + tokens.group() + " at " + width
                                            + " expanded=" + expanded + " hold=" + hold;
                                    assertEquals(label + " has no callback", before, selection.callbacks);
                                    assertSame(label + " preserves selection", beforeWord, privateField(linked, "selectedWord"));
                                    assertEquals(label + " preserves painted selection", beforePaint, selectedHindiCharacters(linked));
                                    assertEquals(label + " cannot pin a word", false, privateField(linked, "pinned"));
                                    checks++;
                                }
                            }
                        }
                    }
                    linked.clearSelection();
                }
            }
        }
        assertTrue("Both paras retain deliberate neutral content", reviewedAyahs > 0 && checks > 0);
        System.out.printf("Para 3/4 neutral words and punctuation: %d tap/hold checks at both widths and layouts, %d ayah/width combinations%n",
                checks, reviewedAyahs);
    }

    @Test public void revisedParaThreeAndFourPhrases() throws Exception {
        verifyLiteralPhrases(List.of(
            o(2,253,36,p("उनमें आपस में मतभेद हो गया")),
            o(2,280,8,p("और उसका क़र्ज़ माफ़ कर देना")),
            o(2,280,9,p("और उसका क़र्ज़ माफ़ कर देना")),
            o(3,3,9,p("और उसी ने"),p("उतारी थीं")),
            o(3,140,20,p("गवाह चुने","गवाह"))
        ));
    }

    @Test public void paraThreeAndFourCloseClearsBothScriptsAndAllowsReselection() throws Exception {
        Context context = contextWithAssets();
        EasyHindiStore store = new EasyHindiStore(context);
        int[][] refs = {{3,13},{3,101},{3,143},{4,23}};
        String[] anchors = {"बेशक इसमें देखने", "तो उसे सचमुच", "मौत से तुम्हारा", "उन बीवियों के साथ"};
        String[] fragments = {"में", "उसे", "मौत", "बीवियों"};
        for (int width : new int[] {360, 510}) for (int index = 0; index < refs.length; index++) {
            int[] ref = refs[index];
            Ayah ayah = ayah(ref[0], ref[1]);
            List<ContentStore.Word> words = words(ayah);
            QuranText arabic = reader(ayah, words, (word, owner) -> {}, width);
            LinkedAyahTranslation linked = LinkedAyahTranslation.create(context, arabic, words,
                store.clauses(ref[0], ref[1]), List.of(), new Appearance(), false,
                (owner, word, fromArabic, hold) -> owner.select(word, fromArabic, hold),
                selection -> fail("Unexpected details"));
            ArrayList<android.view.View> buttons = new ArrayList<>();
            TextView hindi = (TextView)privateField(linked, "translation");
            String initial = hindi.getText().toString();
            for (boolean hold : new boolean[]{false, true}) {
                touchHindiFragment(hindi, anchors[index], fragments[index], hold, width);
                assertTrue(linked.hasSelection());
                assertFalse(selectedHindi(linked).isEmpty());
                buttons.clear();
                linked.findViewsWithText(buttons, "Clear word highlight", android.view.View.FIND_VIEWS_WITH_CONTENT_DESCRIPTION);
                assertEquals(1, buttons.size());
                assertTrue(buttons.get(0).performClick());
                assertFalse(linked.hasSelection());
                assertTrue(selectedHindi(linked).isEmpty());
                assertNull(linked.detailsSelection());
                assertEquals(-1, privateField(arabic, "linkedStart"));
                assertEquals(-1, privateField(arabic, "clauseStart"));
                assertEquals(android.view.View.GONE, ((android.view.View)privateField(linked, "explanation")).getVisibility());
                assertEquals(initial, hindi.getText().toString());
            }
        }
    }
}

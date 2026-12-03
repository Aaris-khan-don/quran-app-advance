package com.aaris.quran;

import android.content.Context;
import android.util.Log;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Offline learning notes keyed by the positions of existing source words. */
final class ReadingAlignment {
    static final class Link {
        final int firstWord, lastWord;
        final String gloss;

        Link(int firstWord, int lastWord, String gloss) {
            this.firstWord = firstWord;
            this.lastWord = lastWord;
            this.gloss = gloss;
        }
    }

    static final class Segment {
        final Link link;
        final String text;

        Segment(Link link, String text) {
            this.link = link;
            this.text = text;
        }
    }

    static final class Clause {
        final List<Link> links;
        final List<Segment> hindi;
        final String note;

        Clause(List<Link> links, List<Segment> hindi, String note) {
            this.links = Collections.unmodifiableList(links);
            this.hindi = Collections.unmodifiableList(hindi);
            this.note = note;
        }
    }

    private final Map<Integer, List<Clause>> verses;

    private ReadingAlignment(Map<Integer, List<Clause>> verses) {
        this.verses = verses;
    }

    List<Clause> verse(int number) {
        return verses.getOrDefault(number, Collections.emptyList());
    }

    static ReadingAlignment loadFatiha(Context context) {
        try (InputStream stream = context.getAssets().open("fatiha-hindi.json")) {
            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            byte[] chunk = new byte[4096];
            for (int read; (read = stream.read(chunk)) != -1; ) bytes.write(chunk, 0, read);
            JSONObject data = new JSONObject(new String(bytes.toByteArray(), StandardCharsets.UTF_8));
            if (data.getInt("format") != 1) throw new JSONException("Unsupported Fatiha alignment format");
            JSONObject rows = data.getJSONObject("verses");
            Map<Integer, List<Clause>> verses = new HashMap<>();
            for (int number = 1; number <= 7; number++) {
                JSONArray passages = rows.getJSONArray(Integer.toString(number));
                List<Clause> clauses = new ArrayList<>();
                int nextWord = 1;
                for (int index = 0; index < passages.length(); index++) {
                    Clause clause = readClause(passages.getJSONObject(index));
                    for (Link link : clause.links) {
                        if (link.firstWord != nextWord) throw new JSONException("Non-contiguous source words");
                        nextWord = link.lastWord + 1;
                    }
                    clauses.add(clause);
                }
                if (clauses.isEmpty()) throw new JSONException("Missing Fatiha clauses");
                verses.put(number, Collections.unmodifiableList(clauses));
            }
            return new ReadingAlignment(verses);
        } catch (IOException | JSONException error) {
            Log.e("ReadingAlignment", "Could not load offline Fatiha notes", error);
            return new ReadingAlignment(Collections.emptyMap());
        }
    }

    private static Clause readClause(JSONObject row) throws JSONException {
        JSONArray sources = row.getJSONArray("links");
        List<Link> links = new ArrayList<>();
        Map<Integer, Link> byFirstWord = new HashMap<>();
        for (int i = 0; i < sources.length(); i++) {
            JSONArray source = sources.getJSONArray(i);
            Link link = new Link(source.getInt(0), source.getInt(1), source.getString(2));
            if (link.firstWord < 1 || link.lastWord < link.firstWord || link.gloss.trim().isEmpty()
                    || byFirstWord.put(link.firstWord, link) != null) {
                throw new JSONException("Invalid source link");
            }
            links.add(link);
        }
        JSONArray targets = row.getJSONArray("hindi");
        List<Segment> hindi = new ArrayList<>();
        List<Link> referenced = new ArrayList<>();
        for (int i = 0; i < targets.length(); i++) {
            JSONArray target = targets.getJSONArray(i);
            int start = target.getInt(0);
            Link link = byFirstWord.get(start);
            String text = target.getString(1);
            if (text.isEmpty() || (start != 0 && link == null)) throw new JSONException("Invalid Hindi link");
            hindi.add(new Segment(link, text));
            if (link != null) referenced.add(link);
        }
        if (links.isEmpty() || !referenced.containsAll(links)) throw new JSONException("Incomplete clause alignment");
        return new Clause(links, hindi, row.getString("note"));
    }
}

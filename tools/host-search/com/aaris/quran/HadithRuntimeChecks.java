package com.aaris.quran;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.*;
import com.aaris.quran.core.*;
import java.io.File;
import java.util.*;
import java.util.concurrent.*;

/** Actual app search/store code + actual corpus/SQLite; host timing is not a phone benchmark. */
public final class HadithRuntimeChecks {
    static void check(boolean ok,String message){if(!ok)throw new AssertionError(message);}
    private static int phraseCount(SQLiteDatabase corpus,String phrase){
        String pattern="% "+phrase+" %";
        try(Cursor c=corpus.rawQuery("SELECT count(*) FROM hadith_fts WHERE (' '||arabic||' ') LIKE ? OR (' '||latin||' ') LIKE ?",new String[]{pattern,pattern})){
            check(c.moveToFirst(),"Missing independent phrase count");return c.getInt(0);
        }
    }
    private static void checkTranslationSearch(HadithStore store,HadithStore.Record record,String text,String language){
        List<String> tokens=TextMatch.tokens(text);
        check(!tokens.isEmpty(),"Displayed translation has no searchable words: "+record.id+" / "+language);
        int start=Math.max(0,(tokens.size()-14)/2),end=Math.min(tokens.size(),start+14);
        String query=store.collection(record.collectionId).nameEn+" "+String.join(" ",tokens.subList(start,end));
        HadithStore.SearchPage page=store.searchPage(query,200,0);
        check(page.hits.stream().anyMatch(h->h.record.id.equals(record.id)&&h.match.band==TextMatch.Band.HIGH&&!h.meaning),
            "Displayed "+language+" translation not reachable as source text: "+record.id+" / "+query);
    }
    private static void checkTranslations(HadithStore store,SQLiteDatabase corpus){
        Set<String> sources=new LinkedHashSet<>(),collections=new LinkedHashSet<>();
        int englishFallbacks=0,preferredTranslations=0;
        // Exercise one real record per collection/provider. This includes new fallback layers
        // automatically, while higher-priority HadeethEnc/IslamHouse/CTAN wording stays checked.
        try(Cursor c=corpus.rawQuery("SELECT h.id,h.collection_id,t.text,t.source_ref FROM editorial_translation t JOIN hadith h ON h.id=t.hadith_id WHERE t.language='en' AND t.status IN ('released','reviewed') ORDER BY h.collection_id,h.rowid",null)){
            while(c.moveToNext()){
                String source=c.getString(3);int boundary=source.indexOf(" · ");
                String provider=boundary<0?source:source.substring(0,boundary);
                String collection=c.getString(1);
                if(!sources.add(collection+" / "+provider))continue;
                collections.add(collection);HadithStore.Record record=store.record(c.getString(0));
                check(record!=null,"Translation lost its Arabic record");
                HadithStore.DisplayTranslation english=store.translation(record,"en");
                check(english!=null&&"en".equals(english.language)&&english.text.equals(c.getString(2))&&english.provenance.contains(source),
                    "Source wording/language/provenance changed at "+record.id+" / "+provider);
                checkTranslationSearch(store,record,english.text,"en");
                for(String preferred:new String[]{"hi","ur"}){
                    String expectedText=null,expectedSource=null;
                    try(Cursor local=corpus.rawQuery("SELECT text,source_ref FROM editorial_translation WHERE hadith_id=? AND language=? AND status IN ('released','reviewed')",new String[]{record.id,preferred})){
                        if(local.moveToFirst()){expectedText=local.getString(0);expectedSource=local.getString(1);}
                    }
                    HadithStore.DisplayTranslation display=store.translation(record,preferred);
                    if(expectedText!=null){
                        check(display!=null&&preferred.equals(display.language)&&expectedText.equals(display.text)&&display.provenance.contains(expectedSource),
                            "English fallback replaced preferred "+preferred+" source text at "+record.id);
                        preferredTranslations++;
                    }else{
                        check(display!=null&&"en".equals(display.language)&&english.text.equals(display.text)&&english.provenance.equals(display.provenance),
                            "Missing "+preferred+" should expose attributed English at "+record.id);
                        englishFallbacks++;
                    }
                }
            }
        }
        check(collections.containsAll(Arrays.asList("bukhari","muslim","nasai","abudawud","tirmidhi","ibnmajah","malik","ahmad","darimi")),
            "Every core collection must expose its available verified English translations");
        check(englishFallbacks>0&&preferredTranslations>0,"Need both actual fallback and preferred-language cases");
        try(Cursor c=corpus.rawQuery("SELECT hadith_id,text FROM editorial_translation WHERE language='hi' AND status='released' ORDER BY hadith_id LIMIT 1",null)){
            check(c.moveToFirst(),"Official Hindi source fixture missing");
            HadithStore.Record record=store.record(c.getString(0));String hindi=c.getString(1);
            checkTranslationSearch(store,record,hindi,"hi");
            checkTranslationSearch(store,record,MeaningSearch.romanizeHindi(hindi),"Hinglish");
        }
        try(Cursor c=corpus.rawQuery("SELECT h.id FROM hadith h WHERE (h.english IS NULL OR trim(h.english)='') AND (h.urdu IS NULL OR trim(h.urdu)='') AND NOT EXISTS (SELECT 1 FROM editorial_translation t WHERE t.hadith_id=h.id AND t.language IN ('en','hi','ur') AND t.status IN ('released','reviewed')) LIMIT 1",null)){
            if(c.moveToFirst()){
                HadithStore.Record record=store.record(c.getString(0));
                for(String language:new String[]{"en","hi","ur"})
                    check(store.translation(record,language)==null,"Unavailable translation was invented at "+record.id);
            }
        }
        System.out.printf(Locale.ROOT,"Displayed translations: %d collection/provider sources, %d English fallbacks, %d preferred-language selections; English/Hindi/Hinglish retrieval: PASS%n",sources.size(),englishFallbacks,preferredTranslations);
    }
    public static void main(String[] args)throws Exception{
        check(HadithStore.spellingSeeds("wrod").contains("word"),"Short transposition repair seed missing");
        check(HadithStore.spellingSeeds("woard").contains("word"),"Short extra-character repair seed missing");
        Context context=new Context(new File(args[0]),new File(args[1]));
        try(HadithStore store=HadithStore.openIfBundled(context);
            SQLiteDatabase corpus=SQLiteDatabase.openDatabase(new File(args[0],"hadith.sqlite").getAbsolutePath(),null,SQLiteDatabase.OPEN_READONLY)){
            check(store!=null,"Full source pack must open");
            int allRecords=0,coreRecords=0;
            Set<String> coreCollections=new HashSet<>(Arrays.asList("bukhari","muslim","nasai","abudawud","tirmidhi","ibnmajah","malik","ahmad","darimi"));
            for(HadithStore.CollectionInfo collection:store.collections()){
                allRecords+=collection.count;if(coreCollections.contains(collection.id))coreRecords+=collection.count;
            }
            check(allRecords==store.recordCount&&coreRecords==62169,"Collection totals must retain the full pinned Arabic core and added source collections");
            checkTranslations(store,corpus);
            String[] references={"sahih bhukhari 556","bukahri556","सही भुखारी ५५६","सहीह बुखारि ५५६","صحيح البخري ٥٥٦","صحیح بخری ۵۵۶"};
            for(String query:references){
                HadithStore.SearchPage page=store.searchPage(query,50,0);
                check(page.total==1&&page.hits.get(0).record.collectionId.equals("bukhari")&&page.hits.get(0).record.number.equals("556"),"Typo reference: "+query);
            }
            check(store.searchPage("muslem 5556",50,0).total==0,"Missing reference must stay missing");
            check(store.searchPage("sahih 556",50,0).total==2,"Ambiguous Sahih number should search both books");
            check(store.searchPage("sahih",50,0).total==12370,"Sahih title browsing");
            String marked="حَدَّثَنَا قُتَيْبَةُ بْنُ سَعِيدٍ حَدَّثَنَا",plain="حدثنا قتيبة بن سعيد حدثنا";
            int expectedPhrase=phraseCount(corpus,plain);
            check(expectedPhrase>=643,"Pinned Arabic screenshot phrase coverage regressed");
            List<String> previous=null;
            for(String query:new String[]{marked,plain}){
                SQLiteDatabase.fullRecordsRead.set(0);long start=System.nanoTime();
                HadithStore.SearchPage page=store.searchPage(query,50,0);
                int reads=SQLiteDatabase.fullRecordsRead.get();
                check(page.total==expectedPhrase&&page.hits.size()==50,"Screenshot phrase must complete with a page across all installed collections");
                check(reads==50,"Phrase search materialized "+reads+" full records");
                List<String> ids=new ArrayList<>();for(HadithStore.Hit hit:page.hits){
                    ids.add(hit.record.id);check(TextMatch.normalize(hit.record.arabic).contains(plain),"Phrase result not exact");
                }
                if(previous!=null)check(previous.equals(ids),"Harakat changed results");previous=ids;
                System.out.printf(Locale.ROOT,"Screenshot phrase: %d matches, %d full records read, %.3fs host%n",page.total,reads,(System.nanoTime()-start)/1e9);
            }
            HadithStore.SearchPage next=store.searchPage(plain,50,50);
            for(HadithStore.Hit hit:next.hits)check(!previous.contains(hit.record.id),"Pagination repeated a record");
            HadithStore.SearchPage scoped=store.searchPage("Tirmidhi "+plain,50,0);
            check(scoped.hits.stream().anyMatch(h->h.record.number.equals("1")),"Tirmidhi 1 lost");
            SQLiteDatabase.fullRecordsRead.set(0);
            HadithStore.SearchPage common=store.searchPage("حدثنا",50,0);
            check(common.total==phraseCount(corpus,"حدثنا")&&common.total>=57358&&SQLiteDatabase.fullRecordsRead.get()==50,"Common word became a full scan or lost source records");
            SQLiteDatabase.fullRecordsRead.set(0);long start=System.nanoTime();
            HadithStore.SearchPage fuzzy=store.searchPage("Tirmidhi حدثنا قتيبه بن سعيد حدثنا",50,0);
            int scanned=SQLiteDatabase.fullRecordsRead.get();
            check(scanned<=HadithSearchPlan.CANDIDATE_LIMIT+1,"Fuzzy full-record budget exceeded");
            check(fuzzy.hits.stream().anyMatch(h->h.record.number.equals("1")),"Actual spelling repair failed to find Tirmidhi 1");
            System.out.printf(Locale.ROOT,"Arabic typo: %d matches, %d full records read, %.3fs host%n",fuzzy.total,scanned,(System.nanoTime()-start)/1e9);
            SQLiteDatabase.fullRecordsRead.set(0);store.searchPage("Tirmidhi حدثنا قتيبه بن سعيد حدثنا",50,50);
            check(SQLiteDatabase.fullRecordsRead.get()==0,"Paging reran fuzzy scoring");
            check(store.searchPage("zzzzunfindable999xyz",50,0).total==0,"Nonsense must not produce a false result");
            CancellationSignal canceled=new CancellationSignal();canceled.cancel();
            try{store.searchPage(marked,50,0,canceled);throw new AssertionError("Canceled request continued");}catch(OperationCanceledException expected){}
            ExecutorService worker=Executors.newSingleThreadExecutor();
            try{
                Future<?> old=worker.submit(()->{Thread.currentThread().interrupt();try{store.searchPage(plain,50,0);throw new AssertionError("Interrupted request continued");}catch(CancellationException expected){}});old.get(5,TimeUnit.SECONDS);
                check(worker.submit(()->store.searchPage("bhukhari556",50,0).total).get(5,TimeUnit.SECONDS)==1,"Canceled search blocked next request");
            }finally{worker.shutdownNow();}
            check(SQLiteDatabase.cancellableQueries.get()>0,"Runtime searches did not pass SQLite cancellation signals");
            System.out.println("Production HadithStore: screenshot phrase, spelling repairs, four-script references, pagination, cancellation/recovery: PASS");
        }
    }
}

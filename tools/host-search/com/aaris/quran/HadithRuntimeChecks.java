package com.aaris.quran;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.*;
import com.aaris.quran.core.*;
import java.io.File;
import java.util.*;
import java.util.concurrent.*;

/** Actual app HadithStore + actual Arabic corpus; host timing is not a phone benchmark. */
public final class HadithRuntimeChecks {
    static void check(boolean ok,String message){if(!ok)throw new AssertionError(message);}

    private static int phraseCount(SQLiteDatabase corpus,String phrase){
        String pattern="% "+phrase+" %";
        try(Cursor c=corpus.rawQuery(
            "SELECT count(*) FROM hadith_fts WHERE (' '||arabic||' ') LIKE ?",
            new String[]{pattern})){
            check(c.moveToFirst(),"Missing independent phrase count");
            return c.getInt(0);
        }
    }

    private static void checkReaderNavigation(HadithStore store){
        List<HadithStore.Record> first=store.records("bukhari",null,null,51,0);
        check(first.size()==51,"The first reader page needs a following record");
        HadithStore.Record firstRecord=first.get(0),secondRecord=first.get(1);
        HadithStore.Record lastOnPage=first.get(49),firstOnNextPage=first.get(50);
        int count=store.collection("bukhari").count;
        List<HadithStore.Record> end=store.records("bukhari",null,null,2,count-2);
        HadithStore.Record finalRecord=end.get(1);
        SQLiteDatabase.fullRecordsRead.set(0);
        HadithStore.Neighbors beginning=store.neighbors(firstRecord,null,null);
        check(beginning.previousId==null&&secondRecord.id.equals(beginning.nextId),
            "The first record must only advance within its collection");
        HadithStore.Neighbors second=store.neighbors(secondRecord,null,null);
        check(firstRecord.id.equals(second.previousId)&&first.get(2).id.equals(second.nextId),
            "Previous and next must follow source order");
        check(firstOnNextPage.id.equals(store.neighbors(lastOnPage,null,null).nextId)
            &&lastOnPage.id.equals(store.neighbors(firstOnNextPage,null,null).previousId),
            "Reader navigation stopped at a list page boundary");
        HadithStore.Neighbors ending=store.neighbors(finalRecord,null,null);
        check(end.get(0).id.equals(ending.previousId)&&ending.nextId==null,
            "The final record must stop at the end of its collection");
        HadithStore.Neighbors outsideBook=store.neighbors(firstRecord,"different-book",null);
        HadithStore.Neighbors outsideChapter=store.neighbors(firstRecord,null,"different-chapter");
        check(outsideBook.previousId==null&&outsideBook.nextId==null
            &&outsideChapter.previousId==null&&outsideChapter.nextId==null,
            "Reader navigation must respect its book and chapter scope");
        check(SQLiteDatabase.fullRecordsRead.get()==0,"Neighbor lookup should only read record IDs");
    }
    public static void main(String[] args)throws Exception{
        check(HadithStore.spellingSeeds("wrod").contains("word"),"Short transposition repair seed missing");
        Context context=new Context(new File(args[0]),new File(args[1]));
        try(HadithStore store=HadithStore.openIfBundled(context);
            SQLiteDatabase corpus=SQLiteDatabase.openDatabase(
                new File(args[0],"hadith.sqlite").getAbsolutePath(),null,SQLiteDatabase.OPEN_READONLY)){
            check(store!=null,"Arabic source pack must open");
            check(store.languageCoverage.equals(Collections.singleton("ar")),"Hadith language coverage must be Arabic-only");

            int allRecords=0,coreRecords=0;
            Set<String> coreCollections=new HashSet<>(Arrays.asList(
                "bukhari","muslim","nasai","abudawud","tirmidhi","ibnmajah","malik","ahmad","darimi"));
            for(HadithStore.CollectionInfo collection:store.collections()){
                allRecords+=collection.count;
                if(coreCollections.contains(collection.id))coreRecords+=collection.count;
            }
            check(allRecords==store.recordCount&&coreRecords==62169,
                "Collection totals must retain the full pinned Arabic core and Arabic evidence collection");
            checkReaderNavigation(store);

            try(Cursor c=corpus.rawQuery(
                "SELECT count(*) FROM sqlite_master WHERE type='table' AND name IN ('editorial_translation','search_context')",null)){
                check(c.moveToFirst()&&c.getInt(0)==0,"Translation tables survived in Arabic-only database");
            }
            try(Cursor c=corpus.rawQuery("PRAGMA table_info(hadith)",null)){
                Set<String> columns=new HashSet<>();
                while(c.moveToNext())columns.add(c.getString(1));
                for(String forbidden:new String[]{"english","urdu","bangla","narrator_en","isnad_en","matn_en"})
                    check(!columns.contains(forbidden),"Translation column survived: "+forbidden);
            }

            String[] references={
                "sahih bhukhari 556","bukahri556","सही भुखारी ५५६",
                "सहीह बुखारि ५५६","صحيح البخري ٥٥٦","صحیح بخری ۵۵۶"
            };
            for(String query:references){
                HadithStore.SearchPage page=store.searchPage(query,50,0);
                check(page.total==1&&page.hits.get(0).record.collectionId.equals("bukhari")
                    &&page.hits.get(0).record.number.equals("556"),"Typo reference: "+query);
            }
            check(store.searchPage("muslem 5556",50,0).total==0,"Missing reference must stay missing");
            check(store.searchPage("sahih 556",50,0).total==2,"Ambiguous Sahih number should search both books");
            check(store.searchPage("sahih",50,0).total==12370,"Sahih title browsing");

            String marked="حَدَّثَنَا قُتَيْبَةُ بْنُ سَعِيدٍ حَدَّثَنَا";
            String plain="حدثنا قتيبة بن سعيد حدثنا";
            int expectedPhrase=phraseCount(corpus,plain);
            check(expectedPhrase>=643,"Pinned Arabic phrase coverage regressed");
            List<String> previous=null;
            for(String query:new String[]{marked,plain}){
                SQLiteDatabase.fullRecordsRead.set(0);long start=System.nanoTime();
                HadithStore.SearchPage page=store.searchPage(query,50,0);
                int reads=SQLiteDatabase.fullRecordsRead.get();
                check(page.total==expectedPhrase&&page.hits.size()==50,
                    "Arabic phrase must complete with a page across installed collections");
                check(reads==50,"Phrase search materialized "+reads+" full records");
                List<String> ids=new ArrayList<>();
                for(HadithStore.Hit hit:page.hits){
                    ids.add(hit.record.id);
                    check(TextMatch.normalize(hit.record.arabic).contains(plain),"Phrase result not exact Arabic");
                }
                if(previous!=null)check(previous.equals(ids),"Harakat changed results");
                previous=ids;
                System.out.printf(Locale.ROOT,
                    "Arabic phrase: %d matches, %d full records read, %.3fs host%n",
                    page.total,reads,(System.nanoTime()-start)/1e9);
            }

            HadithStore.SearchPage next=store.searchPage(plain,50,50);
            for(HadithStore.Hit hit:next.hits)check(!previous.contains(hit.record.id),"Pagination repeated a record");
            HadithStore.SearchPage scoped=store.searchPage("Tirmidhi "+plain,50,0);
            check(scoped.hits.stream().anyMatch(h->h.record.number.equals("1")),"Tirmidhi 1 lost");

            SQLiteDatabase.fullRecordsRead.set(0);
            HadithStore.SearchPage common=store.searchPage("حدثنا",50,0);
            check(common.total==phraseCount(corpus,"حدثنا")&&common.total>=57358
                &&SQLiteDatabase.fullRecordsRead.get()==50,
                "Common Arabic word became a full scan or lost source records");

            SQLiteDatabase.fullRecordsRead.set(0);long start=System.nanoTime();
            HadithStore.SearchPage fuzzy=store.searchPage("Tirmidhi حدثنا قتيبه بن سعيد حدثنا",50,0);
            int scanned=SQLiteDatabase.fullRecordsRead.get();
            check(scanned<=HadithSearchPlan.CANDIDATE_LIMIT+1,"Fuzzy full-record budget exceeded");
            check(fuzzy.hits.stream().anyMatch(h->h.record.number.equals("1")),
                "Arabic spelling repair failed to find Tirmidhi 1");
            System.out.printf(Locale.ROOT,
                "Arabic typo: %d matches, %d full records read, %.3fs host%n",
                fuzzy.total,scanned,(System.nanoTime()-start)/1e9);

            SQLiteDatabase.fullRecordsRead.set(0);
            store.searchPage("Tirmidhi حدثنا قتيبه بن سعيد حدثنا",50,50);
            check(SQLiteDatabase.fullRecordsRead.get()==0,"Paging reran fuzzy scoring");

            HadithStore.SearchPage reordered=store.searchPage("Bukhari بالنيات انما الاعمال",50,0);
            check(reordered.hits.stream().anyMatch(h->h.record.number.equals("1")),
                "Out-of-order Arabic memory failed to recover Bukhari 1");

            HadithStore.SearchPage clitic=store.searchPage("Bukhari والاعمال بالنيات",50,0);
            check(clitic.hits.stream().anyMatch(h->h.record.number.equals("1")),
                "Arabic clitic shadow failed to recover Bukhari 1");

            HadithStore.SearchPage partial=store.searchPage("Bukhari الاعمال بالنيت",50,0);
            check(partial.hits.stream().anyMatch(h->h.record.number.equals("1")),
                "Partial/typo Arabic token failed to recover Bukhari 1");

            SQLiteDatabase.fullRecordsRead.set(0);
            String noisyMemory="Bukhari سماء طريق كتاب ماء رجل انما الاعمال بالنيات بحر شجر باب قلم جبل نور صوت بيت";
            HadithRecallQuery.Plan recallPlan=HadithRecallQuery.plan(
                HadithQuery.parse(noisyMemory).text);
            HadithStore.SearchPage recalled=store.searchPage(noisyMemory,50,0);
            int recallReads=SQLiteDatabase.fullRecordsRead.get();
            check(recallPlan.segmented&&recalled.hits.stream().anyMatch(h->h.record.number.equals("1")),
                "Noisy medium-length memory failed to recover Bukhari 1");
            check(recallReads<=(recallPlan.probes.size()+1)*(HadithStore.RECALL_CANDIDATE_LIMIT+1),
                "Memory fusion exceeded bounded full-record budget: "+recallReads);
            System.out.printf(Locale.ROOT,
                "Arabic memory fusion: %d probes, %d matches, %d full records read%n",
                recallPlan.probes.size(),recalled.total,recallReads);

            SQLiteDatabase.fullRecordsRead.set(0);
            store.searchPage(noisyMemory,50,50);
            check(SQLiteDatabase.fullRecordsRead.get()==0,"Paging reran memory-fusion scoring");

            StringBuilder scatteredMemory=new StringBuilder("Bukhari ");
            for(int i=0;i<70;i++){
                if(i==4)scatteredMemory.append("بالنيات ");
                else if(i==34)scatteredMemory.append("انما ");
                else if(i==64)scatteredMemory.append("الاعمال ");
                else scatteredMemory.append("زززز ");
            }
            HadithRecallQuery.Plan scatteredPlan=HadithRecallQuery.plan(
                HadithQuery.parse(scatteredMemory.toString()).text);
            SQLiteDatabase.fullRecordsRead.set(0);
            HadithStore.SearchPage scattered=store.searchPage(scatteredMemory.toString(),50,0);
            int scatteredReads=SQLiteDatabase.fullRecordsRead.get();
            check(scatteredPlan.segmented&&scattered.hits.stream().anyMatch(h->h.record.number.equals("1")),
                "Far-apart out-of-order Arabic memory failed global-anchor recovery");
            check(scatteredReads<=(scatteredPlan.probes.size()+1)*(HadithStore.RECALL_CANDIDATE_LIMIT+1),
                "Global-anchor recall exceeded bounded full-record budget: "+scatteredReads);
            check(store.searchPage("prophet ablution ritual",50,0).total==0,
                "English prose unexpectedly matched Arabic-only Hadith text");
            check(store.searchPage("zzzzunfindable999xyz",50,0).total==0,
                "Nonsense must not produce a false result");

            HadithStore.Record he=null;
            for(HadithStore.CollectionInfo collection:store.collections()){
                if("hadeethenc".equals(collection.id)){
                    List<HadithStore.Record> records=store.records("hadeethenc",null,null,20,0);
                    if(!records.isEmpty())he=records.get(0);
                }
            }
            check(he!=null&&he.arabic!=null&&!he.arabic.trim().isEmpty(),
                "HadeethEnc Arabic evidence collection was removed");
            check(!store.references(he.id).isEmpty(),"HadeethEnc Arabic record lost its reference");

            CancellationSignal canceled=new CancellationSignal();canceled.cancel();
            try{
                store.searchPage(marked,50,0,canceled);
                throw new AssertionError("Canceled request continued");
            }catch(OperationCanceledException expected){}
            ExecutorService worker=Executors.newSingleThreadExecutor();
            try{
                Future<?> old=worker.submit(()->{
                    Thread.currentThread().interrupt();
                    try{
                        store.searchPage(plain,50,0);
                        throw new AssertionError("Interrupted request continued");
                    }catch(CancellationException expected){}
                });
                old.get(5,TimeUnit.SECONDS);
                check(worker.submit(()->store.searchPage("bhukhari556",50,0).total)
                    .get(5,TimeUnit.SECONDS)==1,"Canceled search blocked next request");
            }finally{worker.shutdownNow();}
            check(SQLiteDatabase.cancellableQueries.get()>0,
                "Runtime searches did not pass SQLite cancellation signals");
            System.out.println(
                "Production HadithStore: Arabic-only content, references, reader navigation, Arabic search, pagination and cancellation: PASS");
        }
    }
}

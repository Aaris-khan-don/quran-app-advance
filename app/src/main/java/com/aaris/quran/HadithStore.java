package com.aaris.quran;

import android.content.Context;
import com.aaris.quran.core.Arabic;
import com.aaris.quran.core.TextMatch;
import com.aaris.quran.core.HadithQuery;
import com.aaris.quran.core.HadithSearchPlan;
import com.aaris.quran.core.HadithRecallQuery;
import android.os.Build;
import android.os.CancellationSignal;
import java.util.concurrent.CancellationException;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import org.json.JSONObject;
import java.io.*;
import java.util.*;

/** Verified APK-bundled Hadith content. Source records are read-only; user data lives elsewhere. */
final class HadithStore implements AutoCloseable {
    static final class CollectionInfo {
        final String id,group,nameEn,nameAr,edition; final int count;
        CollectionInfo(Cursor c){id=c.getString(0);group=c.getString(1);nameEn=c.getString(2);
            nameAr=c.getString(3);edition=c.getString(4);count=c.getInt(5);}
    }
    static final class BookInfo {
        final String id,collectionId,number,nameEn,nameAr; final int count;
        BookInfo(Cursor c){id=c.getString(0);collectionId=c.getString(1);number=c.getString(2);
            nameEn=c.getString(3);nameAr=c.getString(4);count=c.getInt(5);}
    }
    static final class ChapterInfo {
        final String id,collectionId,bookId,number,nameEn,nameAr; final int count;
        ChapterInfo(Cursor c){id=c.getString(0);collectionId=c.getString(1);bookId=c.getString(2);
            number=c.getString(3);nameEn=c.getString(4);nameAr=c.getString(5);count=c.getInt(6);}
    }
    static final class Record {
        final String id,collectionId,bookId,chapterId,number,arabic,sourceRef;
        Record(Cursor c){id=c.getString(0);collectionId=c.getString(1);bookId=c.getString(2);
            chapterId=c.getString(3);number=c.getString(4);arabic=c.getString(5);sourceRef=c.getString(6);}
    }

    static final class Neighbors {
        final String previousId, nextId;
        Neighbors(String previousId, String nextId) {
            this.previousId=previousId;
            this.nextId=nextId;
        }
    }
    private static final String RECORD_COLUMNS =
        "h.id,h.collection_id,h.book_id,h.chapter_id,h.record_number,h.arabic,h.source_ref";
    private SQLiteDatabase db;
    private final Map<String,String> collectionAliases=new LinkedHashMap<>();
    private static final int SPELLING_CACHE_LIMIT=256;
    private final Map<String,List<String>> spellingCache=Collections.synchronizedMap(new LinkedHashMap<String,List<String>>(64,.75f,true){
        @Override protected boolean removeEldestEntry(Map.Entry<String,List<String>> eldest){return size()>SPELLING_CACHE_LIMIT;}
    });
    private final List<CollectionInfo> collectionCache;
    final String packHash,packId,contentVersion,sourceName,sourceVersion,redistributionBasis;
    final long packBytes;
    final int recordCount,collectionCount;
    final Set<String> languageCoverage;

    static HadithStore openIfBundled(Context context) throws Exception {
        boolean manifest=false,database=false;
        String[] root=context.getAssets().list("");
        if(root!=null)for(String name:root){
            if("hadith-manifest.json".equals(name))manifest=true;
            if("hadith.sqlite".equals(name))database=true;
        }
        if(!manifest&&!database)return null;
        if(manifest!=database)throw new IOException("Incomplete bundled Hadith pack");
        return new HadithStore(context);
    }

    private static String verificationValue(String hash,long bytes,long modified){
        return hash+"\n"+bytes+"\n"+modified+"\n";
    }
    private static void verifyInstalledPack(File target,String packHash) throws Exception {
        // Newer SQLite versions ask FTS5 to run its integrity-check command during quick_check.
        // Verify the already checksummed private file with a writable connection for that check.
        int flags=SQLiteDatabase.OPEN_READWRITE|SQLiteDatabase.NO_LOCALIZED_COLLATORS;
        SQLiteDatabase verification=Build.VERSION.SDK_INT>=28
                ? SQLiteDatabase.openDatabase(target,new SQLiteDatabase.OpenParams.Builder()
                        .setOpenFlags(flags).setJournalMode(SQLiteDatabase.JOURNAL_MODE_DELETE).build())
                : SQLiteDatabase.openDatabase(target.getAbsolutePath(),null,flags);
        try(SQLiteDatabase opened=verification;Cursor result=opened.rawQuery("PRAGMA quick_check",null)){
            if(!result.moveToFirst()||!"ok".equals(result.getString(0)))throw new IOException("Hadith integrity check failed");
        }
        if(!packHash.equals(ContentStore.hash(target)))throw new IOException("Hadith pack changed during verification");
    }
    private static boolean verificationMarkerMatches(File marker,File target,String hash,long bytes){
        if(!marker.isFile()||!target.isFile()||target.length()!=bytes)return false;
        try(InputStream in=new FileInputStream(marker);ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buffer=new byte[256];int n,total=0;
            while((n=in.read(buffer))!=-1){
                total+=n;if(total>512)return false;out.write(buffer,0,n);
            }
            return verificationValue(hash,bytes,target.lastModified()).equals(out.toString("UTF-8"));
        }catch(IOException ignored){return false;}
    }
    private static void writeVerificationMarker(File marker,File target,String hash,long bytes)throws IOException{
        File temp=new File(marker.getParentFile(),marker.getName()+".tmp");
        if(temp.exists()&&!temp.delete())throw new IOException("Cannot clear Hadith verification staging file");
        byte[] value=verificationValue(hash,bytes,target.lastModified()).getBytes("UTF-8");
        try(FileOutputStream out=new FileOutputStream(temp)){out.write(value);out.getFD().sync();}
        if(marker.exists()&&!marker.delete()){temp.delete();throw new IOException("Cannot replace Hadith verification marker");}
        if(!temp.renameTo(marker)){temp.delete();throw new IOException("Cannot install Hadith verification marker");}
    }
    private static void cleanupOldPacks(File folder,File keepDatabase,File keepMarker){
        File[] files=folder.listFiles();if(files==null)return;
        for(File file:files){
            String name=file.getName();
            if(file.equals(keepDatabase)||file.equals(keepMarker))continue;
            if((name.startsWith("hadith-")&&(name.endsWith(".sqlite")||name.endsWith(".sqlite.verified")))||
               name.equals("hadith-install.tmp"))file.delete(); // Best-effort cleanup after current pack verified.
        }
    }

    private HadithStore(Context context) throws Exception {
        JSONObject manifest=new JSONObject(ContentStore.asset(context,"hadith-manifest.json"));
        if(manifest.getInt("schema_version")!=3||!manifest.optBoolean("arabic_only",false))
            throw new IOException("Unsupported/non-Arabic-only Hadith pack schema");
        packHash=manifest.getString("sqlite_sha256");
        packBytes=manifest.getLong("sqlite_bytes");
        packId=manifest.getString("pack_id");
        contentVersion=manifest.getString("content_version");
        sourceName=manifest.getString("source_name");
        sourceVersion=manifest.getString("source_version");
        redistributionBasis=manifest.optString("redistribution_basis","Source license recorded in pack manifest");
        languageCoverage=Collections.singleton("ar");
        if(manifest.optJSONArray("language_coverage")==null
            ||manifest.optJSONArray("language_coverage").length()!=1
            ||!"ar".equals(manifest.optJSONArray("language_coverage").optString(0)))
            throw new IOException("Hadith pack contains non-Arabic language coverage");
        recordCount=manifest.getInt("records");
        collectionCount=manifest.getInt("collections");
        if(!packHash.matches("[a-f0-9]{64}")||packId.trim().isEmpty()||contentVersion.trim().isEmpty()||
            sourceName.trim().isEmpty()||sourceVersion.trim().isEmpty()||packBytes<1||recordCount<1||collectionCount<1)
            throw new IOException("Invalid Hadith manifest");

        File folder=new File(context.getFilesDir(),"evidence");
        if(!folder.exists()&&!folder.mkdirs())throw new IOException("Cannot create evidence storage");
        File target=new File(folder,"hadith-"+packHash.substring(0,16)+".sqlite");
        File marker=new File(folder,target.getName()+".verified");
        // An older hash-named pack cannot satisfy this manifest and is never used as fallback.
        // Delete it before copying the bundled replacement so upgrades do not require ~2x DB space.
        cleanupOldPacks(folder,target,marker);
        boolean trustedInstalledFile=verificationMarkerMatches(marker,target,packHash,packBytes);
        boolean fullVerification=!trustedInstalledFile;
        if(fullVerification){
            boolean existingValid=target.isFile()&&target.length()==packBytes&&packHash.equals(ContentStore.hash(target));
            if(!existingValid){
                File staging=new File(folder,"hadith-install.tmp");
                if(staging.exists()&&!staging.delete())throw new IOException("Cannot clear Hadith staging file");
                try(InputStream in=context.getAssets().open("hadith.sqlite");FileOutputStream out=new FileOutputStream(staging)){
                    byte[] bytes=new byte[65536];int n;
                    while((n=in.read(bytes))!=-1)out.write(bytes,0,n);
                    out.getFD().sync();
                }
                if(staging.length()!=packBytes||!packHash.equals(ContentStore.hash(staging))){
                    staging.delete();throw new IOException("Hadith checksum mismatch");
                }
                if(target.exists()&&!target.delete()){staging.delete();throw new IOException("Cannot replace corrupt Hadith pack");}
                if(!staging.renameTo(target))throw new IOException("Hadith pack install failed");
            }
            verifyInstalledPack(target,packHash);
        }
        SQLiteDatabase opened=SQLiteDatabase.openDatabase(target.getAbsolutePath(),null,SQLiteDatabase.OPEN_READONLY);
        try{
            try(Cursor c=opened.rawQuery("PRAGMA user_version",null)){
                if(!c.moveToFirst()||c.getInt(0)!=3)throw new IOException("Hadith schema mismatch");
            }
            try(Cursor c=opened.rawQuery("SELECT count(*) FROM hadith",null)){
                if(!c.moveToFirst()||c.getInt(0)!=recordCount)throw new IOException("Hadith record count mismatch");
            }
            try(Cursor c=opened.rawQuery("SELECT count(*) FROM collection",null)){
                if(!c.moveToFirst()||c.getInt(0)!=collectionCount)throw new IOException("Hadith collection count mismatch");
            }
            if(fullVerification){
                // The marker only avoids hashing this immutable private file on a later startup.
                // Evidence trust was already established above by SHA-256 + SQLite quick_check.
                // A transient low-storage/filesystem failure writing this tiny optimization must
                // never hide an otherwise valid Hadith pack from the user.
                try{writeVerificationMarker(marker,target,packHash,packBytes);}
                catch(IOException ignored){}
            }
            db=opened;
            collectionCache=Collections.unmodifiableList(loadCollections());
            for(CollectionInfo info:collectionCache){collectionAliases.put(info.id,info.id);collectionAliases.put(info.nameEn,info.id);collectionAliases.put(info.nameAr,info.id);}
            cleanupOldPacks(folder,target,marker);
        }catch(Exception invalid){
            db=null;opened.close();throw invalid;
        }
    }

    private List<CollectionInfo> loadCollections(){
        List<CollectionInfo> out=new ArrayList<>();
        if(db==null)return out;
        try(Cursor c=db.rawQuery("SELECT c.id,c.group_name,c.name_en,c.name_ar,c.edition,count(h.id) "+
            "FROM collection c LEFT JOIN hadith h ON h.collection_id=c.id GROUP BY c.id "+
            "ORDER BY c.group_name,c.name_en",null)){while(c.moveToNext())out.add(new CollectionInfo(c));}
        return out;
    }

    List<CollectionInfo> collections(){return new ArrayList<>(collectionCache);}

    CollectionInfo collection(String id){
        if(id==null)return null;
        for(CollectionInfo info:collectionCache)if(id.equals(info.id))return info;
        return null;
    }

    List<BookInfo> books(String collectionId){
        List<BookInfo> out=new ArrayList<>();if(db==null)return out;
        try(Cursor c=db.rawQuery("SELECT b.id,b.collection_id,b.number,b.name_en,b.name_ar,count(h.id) "+
            "FROM book b LEFT JOIN hadith h ON h.book_id=b.id WHERE b.collection_id=? "+
            "GROUP BY b.id ORDER BY CAST(b.number AS INTEGER),b.number",new String[]{collectionId})){
            while(c.moveToNext())out.add(new BookInfo(c));
        }
        return out;
    }

    List<ChapterInfo> chapters(String collectionId,String bookId){
        List<ChapterInfo> out=new ArrayList<>();if(db==null)return out;
        String sql="SELECT ch.id,ch.collection_id,ch.book_id,ch.number,ch.name_en,ch.name_ar,count(h.id) "+
            "FROM chapter ch LEFT JOIN hadith h ON h.chapter_id=ch.id WHERE ch.collection_id=? AND "+
            (bookId==null?"ch.book_id IS NULL":"ch.book_id=?")+
            " GROUP BY ch.id ORDER BY CAST(ch.number AS INTEGER),ch.number";
        String[] args=bookId==null?new String[]{collectionId}:new String[]{collectionId,bookId};
        try(Cursor c=db.rawQuery(sql,args)){while(c.moveToNext())out.add(new ChapterInfo(c));}
        return out;
    }

    private static String recordScope(String collectionId,String bookId,String chapterId,List<String> args){
        StringBuilder where=new StringBuilder("h.collection_id=?");
        args.add(collectionId);
        if(bookId!=null){where.append(" AND h.book_id=?");args.add(bookId);}
        if(chapterId!=null){where.append(" AND h.chapter_id=?");args.add(chapterId);}
        return where.toString();
    }
    List<Record> records(String collectionId,String bookId,String chapterId,int limit,int offset){
        List<Record> out=new ArrayList<>();if(db==null)return out;
        List<String> args=new ArrayList<>();
        String where=recordScope(collectionId,bookId,chapterId,args);
        args.add(""+Math.max(1,Math.min(200,limit)));args.add(""+Math.max(0,offset));
        try(Cursor c=db.rawQuery("SELECT "+RECORD_COLUMNS+" FROM hadith h WHERE "+where+
            " ORDER BY h.rowid LIMIT ? OFFSET ?",args.toArray(new String[0]))){
            while(c.moveToNext())out.add(new Record(c));
        }
        return out;
    }

    /** Follow the same source order as the collection, book or chapter list. */
    Neighbors neighbors(Record record,String bookId,String chapterId){
        if(db==null||(bookId!=null&&!bookId.equals(record.bookId))
            ||(chapterId!=null&&!chapterId.equals(record.chapterId)))return new Neighbors(null,null);
        List<String> args=new ArrayList<>();
        String where=recordScope(record.collectionId,bookId,chapterId,args);
        args.add(record.id);
        String[] bind=args.toArray(new String[0]);
        return new Neighbors(neighborId(where,bind,false),neighborId(where,bind,true));
    }
    private String neighborId(String where,String[] args,boolean forward){
        String comparison=forward?">":"<";
        String order=forward?" ASC":" DESC";
        try(Cursor c=db.rawQuery("SELECT h.id FROM hadith h WHERE "+where+
            " AND h.rowid "+comparison+" (SELECT rowid FROM hadith WHERE id=?)"+
            " ORDER BY h.rowid"+order+" LIMIT 1",args)){
            return c.moveToFirst()?c.getString(0):null;
        }
    }
    Record record(String id){
        if(db==null)return null;
        try(Cursor c=db.rawQuery("SELECT "+RECORD_COLUMNS+" FROM hadith h WHERE h.id=?",
            new String[]{id})){return c.moveToFirst()?new Record(c):null;}
    }
    /** Resolve a bounded saved selection without depending on which search page is currently loaded. */
    List<Record> records(Collection<String> ids){
        if(db==null||ids==null||ids.isEmpty())return Collections.emptyList();
        LinkedHashSet<String> wanted=new LinkedHashSet<>();
        for(String id:ids)if(id!=null&&!id.isEmpty())wanted.add(id);
        if(wanted.isEmpty())return Collections.emptyList();
        LinkedHashMap<String,Record> found=new LinkedHashMap<>();List<String> all=new ArrayList<>(wanted);
        for(int start=0;start<all.size();start+=400){
            if(Thread.currentThread().isInterrupted())throw new CancellationException();
            List<String> part=all.subList(start,Math.min(all.size(),start+400));
            String marks=String.join(",",Collections.nCopies(part.size(),"?"));
            try(Cursor c=db.rawQuery("SELECT "+RECORD_COLUMNS+" FROM hadith h WHERE h.id IN ("+marks+")",
                part.toArray(new String[0]))){
                while(c.moveToNext()){Record record=new Record(c);found.put(record.id,record);}
            }
        }
        List<Record> ordered=new ArrayList<>();for(String id:wanted){Record record=found.get(id);if(record!=null)ordered.add(record);}
        return ordered;
    }

    static final class Hit {
        final Record record;final TextMatch match;final boolean reference,selectionOnly;
        Hit(Record record,TextMatch match,boolean reference){this(record,match,reference,false);}
        private Hit(Record record,TextMatch match,boolean reference,boolean selectionOnly){
            this.record=record;this.match=match;this.reference=reference;this.selectionOnly=selectionOnly;
        }
        static Hit selected(Record record){
            if(record==null)throw new IllegalArgumentException("Missing selected Hadith record");
            return new Hit(record,null,false,true);
        }
    }
    static final class SearchPage {
        final List<Hit> hits;final int total,offset,nextOffset;final String query;final boolean limited;
        SearchPage(String query,List<Hit> hits,int total,int offset){this(query,hits,total,offset,false,offset+hits.size());}
        SearchPage(String query,List<Hit> hits,int total,int offset,boolean limited){this(query,hits,total,offset,limited,offset+hits.size());}
        SearchPage(String query,List<Hit> hits,int total,int offset,boolean limited,int nextOffset){
            this.query=query;this.hits=hits;this.total=total;this.offset=offset;this.limited=limited;
            this.nextOffset=Math.max(offset,nextOffset);
        }
    }
    private static final Comparator<Hit> ORDER=(a,b)->{
        if(a.selectionOnly||b.selectionOnly){
            int selected=Boolean.compare(a.selectionOnly,b.selectionOnly);if(selected!=0)return selected;
            return a.record.id.compareTo(b.record.id);
        }
        int c=Boolean.compare(b.reference,a.reference);if(c!=0)return c;
        c=TextMatch.compareHadith(a.match,a.record.collectionId,b.match,b.record.collectionId);if(c!=0)return c;
         c=a.record.collectionId.compareTo(b.record.collectionId);if(c!=0)return c;
        return a.record.id.compareTo(b.record.id);
    };
    List<Record> search(String query,int limit){List<Record> out=new ArrayList<>();for(Hit hit:searchPage(query,limit,0).hits)out.add(hit.record);return out;}
    private volatile SearchPage cachedText;
    static final int RECALL_CANDIDATE_LIMIT=400;
    SearchPage searchPage(String query,int limit,int offset){return searchPage(query,limit,offset,new CancellationSignal());}
    SearchPage searchPage(String query,int limit,int offset,CancellationSignal signal){
        return searchPage(query,limit,offset,signal,HadithSearchPlan.CANDIDATE_LIMIT);
    }
    private SearchPage searchPage(String query,int limit,int offset,CancellationSignal signal,int candidateLimit){
        cancelSearch(signal);
        String raw=query==null?"":query.trim();int start=Math.max(0,offset),cap=Math.max(1,Math.min(200,limit));
        if(raw.isEmpty()||db==null)return new SearchPage(raw,Collections.emptyList(),0,start);
        SearchPage cached=cachedText;
        if(cached!=null&&cached.query.equals(raw))return slice(cached,cap,start);
        HadithQuery intent=HadithQuery.parse(raw,collectionAliases);
        if(intent.isReference()||raw.startsWith("H:")||intent.isCollectionBrowse())
            return referencePage(intent,cap,start,signal);
        List<String> terms=TextMatch.tokens(intent.text);
        if(terms.isEmpty())return new SearchPage(raw,Collections.emptyList(),0,start);
        HadithRecallQuery.Plan recallPlan=HadithRecallQuery.plan(intent.text);
        if(recallPlan.segmented)return recallSearchPage(raw,intent,recallPlan,cap,start,signal);
        // A phrase lookup can return the first page immediately, even for very common words.
        // Count and pagination remain in SQLite; Java never materializes the entire match set.
        HadithSearchPlan phrase=HadithSearchPlan.phrase(intent);int exact;
        try(Cursor c=db.rawQuery("SELECT count(*) FROM hadith h WHERE "+phrase.where,phrase.args.toArray(new String[0]),signal)){
            c.moveToFirst();exact=c.getInt(0);
        }
        if(exact>0){
            List<String> args=new ArrayList<>(phrase.args);args.add(""+cap);args.add(""+start);
            List<Hit> hits=new ArrayList<>();
            try(Cursor c=db.rawQuery("SELECT "+RECORD_COLUMNS+" FROM hadith h WHERE "+phrase.where+HadithSearchPlan.ORDER+" LIMIT ? OFFSET ?",args.toArray(new String[0]),signal)){
                while(c.moveToNext()){
                    cancelSearch(signal);Record record=new Record(c);
                    TextMatch match=bestMatch(record,terms,Collections.emptyMap(),Collections.emptyMap(),signal);
                    if(match.accepted)hits.add(new Hit(record,match,false));
                }
            }
            int consumed=Math.min(cap,Math.max(0,exact-start));
            return new SearchPage(raw,hits,exact,start,false,start+consumed);
        }
        List<String> anchorTerms=new ArrayList<>(terms);
        Map<String,List<String>> repairs=new HashMap<>();Map<String,Double> weights=new HashMap<>();
        for(String term:new LinkedHashSet<>(terms)){
            cancelSearch(signal);int df=0;
            try(Cursor c=db.rawQuery("SELECT df FROM search_vocabulary WHERE token=?",new String[]{term},signal)){if(c.moveToFirst())df=c.getInt(0);}
            weights.put(term,Math.max(.25,Math.log(1.+recordCount/(1.+df))));
        }
        List<String> ranked=new ArrayList<>(new LinkedHashSet<>(anchorTerms));
        ranked.sort(Comparator.comparingDouble((String t)->weights.getOrDefault(t,1.)).reversed().thenComparing(t->t));
        for(String term:ranked.subList(0,Math.min(HadithSearchPlan.MAX_ANCHORS,ranked.size())))
            repairs.put(term,spellingCandidates(term,anchorTerms.size()>1,signal));
        HadithSearchPlan plan=HadithSearchPlan.candidates(intent,anchorTerms,repairs,weights,candidateLimit);
        List<Hit> matches=new ArrayList<>();int scanned=0;
        try(Cursor c=db.rawQuery("SELECT "+RECORD_COLUMNS+" FROM hadith h WHERE "+plan.where,plan.args.toArray(new String[0]),signal)){
            while(c.moveToNext()){
                cancelSearch(signal);scanned++;Record record=new Record(c);
                TextMatch match=bestMatch(record,terms,repairs,weights,signal);
                if(match.accepted)matches.add(new Hit(record,match,false));
            }
        }
        cancelSearch(signal);matches.sort(ORDER);
        SearchPage complete=new SearchPage(raw,Collections.unmodifiableList(matches),matches.size(),0,scanned>candidateLimit);
        cachedText=complete;return slice(complete,cap,start);
    }
    private static SearchPage slice(SearchPage page,int cap,int offset){
        int from=Math.min(offset,page.hits.size()),to=Math.min(from+cap,page.hits.size());
        return new SearchPage(page.query,new ArrayList<>(page.hits.subList(from,to)),page.total,offset,page.limited,to);
    }
    private SearchPage recallSearchPage(String raw,HadithQuery intent,HadithRecallQuery.Plan plan,int cap,int offset,CancellationSignal signal){
        LinkedHashMap<String,Hit> best=new LinkedHashMap<>();
        Map<String,Integer> support=new HashMap<>();Map<String,Double> fusion=new HashMap<>();
        boolean limited=plan.sourceWindows>plan.probes.size();
        List<String> probes=new ArrayList<>(plan.probes);
        String globalProbe=globalRecallProbe(intent,signal);
        if(!globalProbe.isEmpty()&&!probes.contains(globalProbe))probes.add(globalProbe);
        for(String probe:probes){
            cancelSearch(signal);
            String scoped=intent.collectionId!=null?intent.collectionId+" "+probe:
                intent.sahihCollections?"sahih "+probe:probe;
            SearchPage page=searchPage(scoped,120,0,signal,RECALL_CANDIDATE_LIMIT);
            limited|=page.limited||page.total>page.hits.size();
            HashSet<String> counted=new HashSet<>();int rank=0;
            for(Hit hit:page.hits){
                cancelSearch(signal);rank++;
                String id=hit.record.id;
                fusion.merge(id,1.0/(60.0+rank),Double::sum);
                if(counted.add(id))support.merge(id,1,Integer::sum);
                Hit previous=best.get(id);
                if(previous==null||ORDER.compare(hit,previous)<0)best.put(id,hit);
            }
        }
        List<Hit> merged=new ArrayList<>(best.values());
        merged.sort((a,b)->{
            int c=Boolean.compare(b.reference,a.reference);if(c!=0)return c;
            // Text evidence quality is primary. Fusion/support may break close ties, but repeated
            // weak windows must never outrank a much stronger rare-anchor match.
            c=TextMatch.compareHadith(a.match,a.record.collectionId,b.match,b.record.collectionId);if(c!=0)return c;
            c=Double.compare(fusion.getOrDefault(b.record.id,0.),fusion.getOrDefault(a.record.id,0.));if(c!=0)return c;
            c=Integer.compare(support.getOrDefault(b.record.id,0),support.getOrDefault(a.record.id,0));if(c!=0)return c;
            return a.record.id.compareTo(b.record.id);
        });
        SearchPage complete=new SearchPage(raw,Collections.unmodifiableList(merged),merged.size(),0,limited);
        cachedText=complete;return slice(complete,cap,offset);
    }

    /**
     * One bounded corpus-aware probe rescues memories whose correct words are far apart or badly
     * reordered. Only tokens that actually occur in the Arabic Hadith vocabulary are eligible, so
     * invented/noisy words cannot crowd out useful anchors. This never consults translation data.
     */
    private String globalRecallProbe(HadithQuery intent,CancellationSignal signal){
        List<String> terms=TextMatch.tokens(intent.text);
        if(terms.size()<=HadithRecallQuery.DIRECT_TOKENS)return "";
        LinkedHashMap<String,Integer> first=new LinkedHashMap<>();
        for(int i=0;i<terms.size();i++)first.putIfAbsent(terms.get(i),i);
        Map<String,Double> rarity=new HashMap<>();List<String> known=new ArrayList<>();
        for(String term:first.keySet()){
            cancelSearch(signal);int df=0;
            try(Cursor c=db.rawQuery("SELECT df FROM search_vocabulary WHERE token=?",new String[]{term},signal)){
                if(c.moveToFirst())df=c.getInt(0);
            }
            if(df>0){
                known.add(term);
                rarity.put(term,Math.log(1.+recordCount/(double)df));
            }
        }
        if(known.size()<3)return "";
        known.sort(Comparator.comparingDouble((String t)->rarity.getOrDefault(t,0.)).reversed()
            .thenComparingInt(first::get));
        Set<String> selected=new HashSet<>(known.subList(0,Math.min(HadithRecallQuery.DIRECT_TOKENS,known.size())));
        List<String> ordered=new ArrayList<>();
        for(String term:first.keySet())if(selected.contains(term))ordered.add(term);
        return ordered.size()<3?"":String.join(" ",ordered);
    }
    private TextMatch bestMatch(Record record,List<String> terms,Map<String,List<String>> repairs,Map<String,Double> weights,CancellationSignal signal){
        cancelSearch(signal);
        return TextMatch.compare(terms,TextMatch.tokens(record.arabic),repairs,weights);
    }
    private SearchPage referencePage(HadithQuery query,int cap,int offset,CancellationSignal signal){
        cancelSearch(signal);HadithQuery.Lookup lookup=query.lookup();
        List<String> args=new ArrayList<>(lookup.args);String predicate=lookup.where;
        int total;try(Cursor c=db.rawQuery("SELECT count(*) FROM hadith h WHERE "+predicate,args.toArray(new String[0]),signal)){c.moveToFirst();total=c.getInt(0);}
        args.add(""+cap);args.add(""+offset);List<Hit> hits=new ArrayList<>();
        try(Cursor c=db.rawQuery("SELECT "+RECORD_COLUMNS+" FROM hadith h WHERE "+predicate+HadithSearchPlan.ORDER+" LIMIT ? OFFSET ?",args.toArray(new String[0]),signal)){
            while(c.moveToNext()){cancelSearch(signal);hits.add(new Hit(new Record(c),TextMatch.exactReference(),query.isReference()||query.raw.startsWith("H:")));}
        }
        return new SearchPage(query.raw,hits,total,offset);
    }
    private List<String> spellingCandidates(String term,boolean hasContext,CancellationSignal signal){
        cancelSearch(signal);
        boolean arabicTerm=Arabic.hasArabic(term);
        int termLength=term.codePointCount(0,term.length());
        if(termLength<(arabicTerm?3:4)||termLength>128||TextMatch.negative(term))return Collections.emptyList();
        List<String> cached=spellingCache.get(term);if(cached!=null)return cached;
        int max=termLength>=8?2:1,maxFormExtra=4;
        Map<String,Integer> distances=new HashMap<>(),overlap=new HashMap<>();Set<String> forms=new HashSet<>();
        List<String> grams=new ArrayList<>(Arabic.trigrams(term));
        if(!grams.isEmpty()){
            String marks=String.join(",",Collections.nCopies(grams.size(),"?"));
            try(Cursor c=db.rawQuery("SELECT token,count(*) AS hits FROM search_gram WHERE gram IN ("+marks+") GROUP BY token ORDER BY hits DESC,token LIMIT 120",grams.toArray(new String[0]),signal)){
                while(c.moveToNext()){
                    cancelSearch(signal);String word=c.getString(0);if(word.equals(term))continue;
                    boolean form=arabicTerm?Arabic.lightFormRelated(term,word):
                        word.length()>=term.length()&&word.length()-term.length()<=maxFormExtra&&word.contains(term);
                    int distance=form?1:TextMatch.distance(term,word,max);
                    if(form||distance<=max){
                        distances.put(word,distance);overlap.put(word,c.getInt(1));if(form)forms.add(word);
                    }
                }
            }
        }
        if(distances.size()<5){
            List<String> seeds=spellingSeeds(term);
            if(!seeds.isEmpty()){
                String marks=String.join(",",Collections.nCopies(seeds.size(),"?"));
                try(Cursor c=db.rawQuery("SELECT token FROM search_vocabulary WHERE token IN ("+marks+") ORDER BY token",seeds.toArray(new String[0]),signal)){
                    while(c.moveToNext()){cancelSearch(signal);String word=c.getString(0);int distance=TextMatch.distance(term,word,max);if(distance<=max){distances.put(word,distance);overlap.putIfAbsent(word,0);}}
                }
            }
        }
        List<String> out=new ArrayList<>(distances.keySet());
        out.sort(Comparator.comparingInt((String w)->forms.contains(w)?0:1)
            .thenComparingInt(w->distances.get(w))
            .thenComparing(Comparator.comparingInt((String w)->overlap.getOrDefault(w,0)).reversed()).thenComparing(w->w));
        List<String> result=Collections.unmodifiableList(new ArrayList<>(out.subList(0,Math.min(8,out.size()))));spellingCache.put(term,result);return result;
    }
    static List<String> spellingSeeds(String term){
        int[] codePoints=term.codePoints().toArray();
        if(codePoints.length<2||codePoints.length>12)return Collections.emptyList();
        LinkedHashSet<String> seeds=new LinkedHashSet<>();
        for(int i=0;i+1<codePoints.length;i++)if(codePoints[i]!=codePoints[i+1]){
            int swap=codePoints[i];codePoints[i]=codePoints[i+1];codePoints[i+1]=swap;
            seeds.add(new String(codePoints,0,codePoints.length));
            codePoints[i+1]=codePoints[i];codePoints[i]=swap;
        }
        if(codePoints.length>2)for(int skip=0;skip<codePoints.length;skip++){
            int[] shortened=new int[codePoints.length-1];int at=0;
            for(int i=0;i<codePoints.length;i++)if(i!=skip)shortened[at++]=codePoints[i];
            seeds.add(new String(shortened,0,shortened.length));
        }
        return new ArrayList<>(seeds);
    }
    private static void cancelSearch(CancellationSignal signal){if(Thread.currentThread().isInterrupted())throw new CancellationException();signal.throwIfCanceled();}

    List<String> grades(String id){
        List<String> out=new ArrayList<>();if(db==null)return out;
        try(Cursor c=db.rawQuery("SELECT grade,grader,source_version FROM grade_assertion "+
            "WHERE hadith_id=? ORDER BY id",new String[]{id})){
            while(c.moveToNext())out.add(c.getString(0)+" · "+c.getString(1)+" · "+c.getString(2));
        }
        return out;
    }

    List<String> references(String id){
        List<String> out=new ArrayList<>();if(db==null)return out;
        try(Cursor c=db.rawQuery("SELECT scheme,value FROM hadith_reference WHERE hadith_id=? ORDER BY id",
            new String[]{id})){while(c.moveToNext())out.add(c.getString(0)+": "+c.getString(1));}
        return out;
    }

    String searchHint(){
        return "Arabic Hadith text or collection/reference";
    }

    @Override public void close(){cachedText=null;if(db!=null){db.close();db=null;}}
}

package com.aaris.quran;

import android.app.*;
import android.content.*;
import android.graphics.*;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.content.pm.PackageManager;
import android.text.*;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import com.aaris.quran.Glass.Surface;
import com.aaris.quran.core.*;
import org.json.*;
import java.io.*;
import java.lang.ref.WeakReference;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import static com.aaris.quran.Glass.*;

public final class MainActivity extends Activity {
    private QuranApp app;
    private ContentStore content;
    private LearningStore learning;
    private Typeface arabicFont;
    private Appearance appearance;
    private String translationId=EasyHindiStore.ID;
    private boolean fatihaEasyHindi;
    private ReadingAlignment fatihaAlignment;
    private LinkedAyahTranslation activeLinkedTranslation;
    private int pendingVoiceScope=-1;
    private TranslationSpeech translationSpeech;
    private FrameLayout root,overlay;
    private LinearLayout layout,body,header,bottom;
    private Glass.Backdrop backdrop;
    private int tab=1,readerSurah=1,readerStart=1;
    private int readerRevealDirection;
    private boolean reading=true,searching=false,highContrast=false,quietReader=false;
    private float arabicSize=32;
    private String language="hi",selectedWordId="";
    private ScrollView activeScroll,readerScroll,restoringReader;
    private String renderedPage="";
    private ReadingPosition readingPosition;
    private final Map<String,QuranText> readerVerses=new LinkedHashMap<>();
    private final Map<String,FrameLayout> readerPlayButtons=new LinkedHashMap<>();
    private final Map<String,FrameLayout> readerBookmarkButtons=new LinkedHashMap<>();
    private QuranText selectedVerse;
    private Dialog activeDialog,ayahActionDialog,recitationControlsDialog;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final AtomicInteger searchGeneration=new AtomicInteger();
    private final AtomicInteger readerPrefetchGeneration=new AtomicInteger();
    private final AtomicInteger hadithBrowseGeneration=new AtomicInteger();
    private Future<?> searchTask,quranSearchTask,readerPrefetchTask,hadithBrowseTask;
    private CancellationSignal searchCancellation;
    private Runnable searchTimeout;
    private int pendingCorpora,pendingSearchJobs;
    private Runnable debounce;
    private String pendingExport;
    private boolean wordAudioSummaryPending;
    private int recitationDownloadGeneration,wordAudioPromptGeneration,wordAudioPlayGeneration;
    private Runnable recitationDownloadCompletion;
    private volatile int recitationListGeneration;
    private int libraryListGeneration;
    private boolean pendingAmbient,previewAmbient,ambientSheetRequested,resumed,ambientResumePending,openOtherAppsAfterAmbientStart;
    private Dialog restorePrompt;
    private String searchQuery="",hadithQuery="",ayahActionListenId;
    private final List<HadithStore.Hit> hadithHits=new ArrayList<>();
    private final Set<String> selectedHadith=new LinkedHashSet<>();
    private final List<SearchEngine.Result> quranHits=new ArrayList<>();
    private int hadithTotal;
    private int searchScope=UnifiedQuery.ALL;
    private LinearLayout recitationBanner,recitationBannerInfo,ayahActionListen,recitationControlsTransport;
    private TextView recitationBannerEyebrow,recitationBannerLabel,operationBanner,recitationDownloadStatus,recitationPauseButton,wordAudioDownloadStatus,wordAudioPauseButton,recitationControlsStatus;
    private FrameLayout wordAudioReaderButton,readerListenButton;
    private FrameLayout recitationBannerToggle,recitationControlsToggle;
    private View recitationBannerPrevious,recitationBannerNext,recitationControlsPrevious,recitationControlsNext,recitationControlsStop;
    private ProgressBar searchProgress;
    private Runnable recitationListener,hadithListener,operationListener,researchPdfListener,preparedExportListener,restoreImportListener,activeSearchRefresh;
    private final LinkedHashSet<String> selectedEvidence=new LinkedHashSet<>();
    private final Map<String,JSONObject> selectionTrace=new LinkedHashMap<>();
    private final Map<String,List<TextView>> evidenceControls=new HashMap<>();
    private static final int EXPORT=700,IMPORT=701,OVERLAY_PERMISSION=702,NOTIFICATIONS=703,VOICE_SEARCH=704;
    private static final int SEARCH_RENDER_BATCH=8;
    private static final class HadithCardMeta {
        final List<String> grades;
        HadithCardMeta(List<String> grades){this.grades=grades==null?Collections.emptyList():grades;}
    }
    private static final class HadithDetailMeta {
        final HadithStore.Record record;final List<String> grades,references;
        final HadithStore.Neighbors neighbors;
        HadithDetailMeta(HadithStore.Record record,List<String> grades,List<String> references,HadithStore.Neighbors neighbors){
            this.record=record;
            this.neighbors=neighbors;
            this.grades=grades==null?Collections.emptyList():grades;
            this.references=references==null?Collections.emptyList():references;
        }
    }
    private static final class WordAudioDownloadUi implements QuranAudioDownloadManager.Listener {
        private final WeakReference<MainActivity> owner;
        private final int requestedSurah;
        private final boolean all;
        WordAudioDownloadUi(MainActivity activity,int requestedSurah,boolean all){
            owner=new WeakReference<>(activity);this.requestedSurah=requestedSurah;this.all=all;
        }
        private MainActivity activity(){
            MainActivity activity=owner.get();
            return activity==null||activity.isDestroyed()||activity.isFinishing()?null:activity;
        }
        public void onComplete(){
            MainActivity activity=activity();if(activity==null)return;
            if(all)activity.toast("All Quran audio installed offline ✓");
            else activity.toast(activity.content.surah(requestedSurah).name+" audio saved offline ✓");
        }
        public void onError(int surah,String message){
            MainActivity activity=activity();if(activity==null)return;
            if("Download cancelled".equals(message)){activity.toast("Download paused · partial audio is kept");return;}
            activity.toast(all?(surah>0?"Download stopped · Surah "+surah+": "+message:"Download stopped · "+message):"Audio download failed: "+message);
        }
    }

    /** Observes gestures before child dispatch without stealing taps or vertical scrolling. */
    private static final class GestureScrollView extends ScrollView {
        private GestureDetector observer;
        GestureScrollView(Context context){super(context);}
        void observe(GestureDetector detector){observer=detector;}
        @Override public boolean dispatchTouchEvent(MotionEvent event){
            if(observer!=null)observer.onTouchEvent(event);
            return super.dispatchTouchEvent(event);
        }
    }
    private ProgressBar premiumSpinner(){
        ProgressBar spinner=new ProgressBar(this);
        spinner.setIndeterminate(true);
        spinner.setIndeterminateTintList(android.content.res.ColorStateList.valueOf(MINT));
        spinner.setContentDescription("Loading");
        return spinner;
    }
    private View premiumLoading(String title,String detail){
        LinearLayout panel=column(this);panel.setGravity(Gravity.CENTER);pad(panel,24,22);
        panel.setBackground(new Surface(this,Surface.Kind.HERO,highContrast));
        FrameLayout iconFrame=new FrameLayout(this);iconFrame.setBackground(new Surface(this,Surface.Kind.PRIMARY,highContrast));
        Glass.Icon icon=new Glass.Icon(this,"book");icon.color=GOLD;
        iconFrame.addView(icon,new FrameLayout.LayoutParams(dp(this,46),dp(this,46),Gravity.CENTER));
        panel.addView(iconFrame,new LinearLayout.LayoutParams(dp(this,78),dp(this,78)));gap(panel,16);
        TextView heading=text(this,title,20,INK);heading.setGravity(Gravity.CENTER);heading.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));panel.addView(heading);
        if(detail!=null&&!detail.isEmpty()){gap(panel,6);TextView note=text(this,detail,12,MUTED);note.setGravity(Gravity.CENTER);panel.addView(note);}
        gap(panel,14);ProgressBar spinner=premiumSpinner();panel.addView(spinner,new LinearLayout.LayoutParams(dp(this,28),dp(this,28)));
        return panel;
    }
    private View openingSplash(){
        FrameLayout stage=new FrameLayout(this);
        LinearLayout panel=column(this);panel.setGravity(Gravity.CENTER);pad(panel,30,30);
        panel.setBackground(new Surface(this,Surface.Kind.HERO,highContrast));
        FrameLayout emblem=new FrameLayout(this);emblem.setBackground(new Surface(this,Surface.Kind.PRIMARY,highContrast));
        Glass.Icon book=new Glass.Icon(this,"book");book.color=GOLD;
        emblem.addView(book,new FrameLayout.LayoutParams(dp(this,58),dp(this,58),Gravity.CENTER));
        panel.addView(emblem,new LinearLayout.LayoutParams(dp(this,96),dp(this,96)));gap(panel,20);
        TextView title=text(this,"Opening Quran App",21,INK);title.setGravity(Gravity.CENTER);
        title.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));panel.addView(title);gap(panel,18);
        ProgressBar spinner=premiumSpinner();panel.addView(spinner,new LinearLayout.LayoutParams(dp(this,30),dp(this,30)));
        FrameLayout.LayoutParams card=new FrameLayout.LayoutParams(dp(this,286),-2,Gravity.CENTER);
        card.setMarginStart(dp(this,22));card.setMarginEnd(dp(this,22));stage.addView(panel,card);
        return stage;
    }
    private void setSearchBusy(boolean busy){
        ProgressBar spinner=searchProgress;
        if(spinner!=null&&spinner.isAttachedToWindow())spinner.setVisibility(busy?View.VISIBLE:View.GONE);
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);app=(QuranApp)getApplication();
        if(state!=null){pendingVoiceScope=state.getInt("voice_scope",-1);hadithQuery=state.getString("hadith_query","");}
        if(state!=null){pendingAmbient=state.getBoolean("pending_ambient");previewAmbient=state.getBoolean("preview_ambient");ambientResumePending=state.getBoolean("ambient_resume_pending");openOtherAppsAfterAmbientStart=state.getBoolean("ambient_open_other_apps");}
        if(state!=null&&ExportStaging.validToken(state.getString("pending_export")))pendingExport=state.getString("pending_export");
        appearance=Appearance.load(this);Glass.apply(appearance);arabicFont=appearance.typeface(this);
        if(Build.VERSION.SDK_INT>=30)getWindow().setDecorFitsSystemWindows(false);
        root=new FrameLayout(this);backdrop=new Glass.Backdrop(this);root.addView(backdrop,new FrameLayout.LayoutParams(-1,-1));
        layout=column(this);root.addView(layout,new FrameLayout.LayoutParams(-1,-1));
        overlay=new FrameLayout(this);root.addView(overlay,new FrameLayout.LayoutParams(-1,-1));
        root.setOnApplyWindowInsetsListener((view,insets)->{
            int left,top,right,bottom;
            if(Build.VERSION.SDK_INT>=30){
                android.graphics.Insets edges=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                left=edges.left;top=edges.top;right=edges.right;bottom=edges.bottom;
            }else{
                left=insets.getSystemWindowInsetLeft();top=insets.getSystemWindowInsetTop();
                right=insets.getSystemWindowInsetRight();bottom=insets.getSystemWindowInsetBottom();
            }
            // Keep the themed backdrop truly edge-to-edge; only interactive content avoids bars/IME.
            layout.setPadding(left,top,right,bottom);overlay.setPadding(left,top,right,bottom);
            return insets;
        });setContentView(root);
        View opening=openingSplash();layout.addView(opening,new LinearLayout.LayoutParams(-1,-1));
        app.ready(()->{
            if(isFinishing()||isDestroyed())return;
            if(app.loadError!=null){
                layout.removeAllViews();
                TextView error=text(this,app.loadError+"\nOpen the app again. Your learning data remains stored separately.",15,INK);
                error.setGravity(Gravity.CENTER);pad(error,24,24);layout.addView(error,new LinearLayout.LayoutParams(-1,-1));return;
            }
            content=app.content;learning=app.learning;recitationListener=this::refreshRecitation;app.recitationChanged=recitationListener;operationListener=this::refreshOperationUi;app.operationChanged=operationListener;researchPdfListener=this::deliverResearchPdfResult;app.researchPdfChanged=researchPdfListener;preparedExportListener=this::deliverPreparedExportResult;app.preparedExportChanged=preparedExportListener;restoreImportListener=this::deliverRestoreImportResult;app.restoreImportChanged=restoreImportListener;if(resumed){deliverResearchPdfResult();deliverPreparedExportResult();deliverRestoreImportResult();}
            hadithListener=()->{if(isDestroyed()||isFinishing())return;if(searching){String q=searchQuery.trim();if(!q.isEmpty()&&UnifiedQuery.parse(q,searchScope).hadith){Runnable refresh=activeSearchRefresh;if(refresh!=null)refresh.run();}}else if(tab==2)show();};app.hadithChanged=hadithListener;
            language=learning.get("language","hi");translationId=learning.get("translation_edition",EasyHindiStore.ID);
            fatihaEasyHindi=Boolean.parseBoolean(learning.get("fatiha_easy_hindi","true"));
            if(app.translations!=null){
                TranslationStore.Edition preferred=app.translations.preferredEdition(translationId,language);
                if(preferred!=null&&!preferred.id.equals(translationId)){
                    translationId=preferred.id;
                    learning.set("translation_edition",translationId);
                }
            }
            translationSpeech=new TranslationSpeech(this);
            highContrast=Boolean.parseBoolean(learning.get("contrast","false"));
            arabicSize=appearance.arabicSize;
            String last=learning.get("position","Q:1:1");Ayah a=content.ayah(last);
            if(a!=null){readerSurah=a.surah;readerStart=a.number;}
            if(state!=null){tab=state.getInt("tab",1);reading=state.getBoolean("reading",true);quietReader=state.getBoolean("quiet_reader",false);readerSurah=state.getInt("surah",readerSurah);readerStart=state.getInt("start",readerStart);
                searchQuery=state.getString("query","");searchScope=state.getInt("search_scope",UnifiedQuery.ALL);ArrayList<String> ids=state.getStringArrayList("evidence");if(ids!=null)for(String id:ids)if(selectedEvidence.size()<50&&content.ayah(id)!=null)selectedEvidence.add(id);
                ArrayList<String> hadithIds=state.getStringArrayList("hadith_evidence");if(hadithIds!=null)for(String id:hadithIds)if(id!=null&&!id.isEmpty()&&selectedHadith.size()<ResearchExport.MAX_RECORDS)selectedHadith.add(id);
                try{JSONObject traces=new JSONObject(state.getString("selection_trace","{}"));for(String id:selectedEvidence)selectionTrace.put(id,traces.has(id)?traces.getJSONObject(id):selectionOrigin("RESTORED_SELECTION_WITHOUT_TRACE"));}catch(JSONException ignored){}
            }
            readingPosition=content.readingPosition(state==null?learning.get("reader_anchor",""):state.getString("reader_anchor",""));
            if(readingPosition!=null){
                Ayah anchor=content.ayah(readingPosition.anchorId);
                if(anchor!=null){
                    readerSurah=anchor.surah;readerStart=readerPageStart(anchor.number);String canonicalPage="Q:"+readerSurah+":"+readerStart;
                    if(!canonicalPage.equals(readingPosition.pageId))readingPosition=new ReadingPosition(canonicalPage,readingPosition.anchorId,readingPosition.codePoint,readingPosition.lineOffsetDp,false);
                }
            }else{
                readerSurah=Math.max(1,Math.min(114,readerSurah));
                readerStart=readerPageStart(Math.max(1,Math.min(content.surah(readerSurah).count,readerStart)));
            }
            if(openRecitationIntent(getIntent()))return;
            if(getIntent().getBooleanExtra("open_ambient",false)){tab=3;ambientSheetRequested=true;getIntent().removeExtra("open_ambient");}
            tab=Math.max(0,Math.min(3,tab));
            boolean reopenSearch=state!=null&&state.getBoolean("search_open",false)&&!ambientSheetRequested;
            if(reopenSearch){applyWindowAppearance();searchScreen();}else show();
            if(ambientSheetRequested){ambientSheetRequested=false;ambientSettings();}
        });
    }
    private static float clamp(float x,float min,float max){return Math.max(min,Math.min(max,x));}
    private static float parseFloat(String value,float fallback){try{return Float.parseFloat(value);}catch(Exception e){return fallback;}}
    @Override protected void onSaveInstanceState(Bundle state){captureReaderPosition();super.onSaveInstanceState(state);state.putBoolean("pending_ambient",pendingAmbient);state.putBoolean("ambient_resume_pending",ambientResumePending);state.putBoolean("preview_ambient",previewAmbient);state.putBoolean("ambient_open_other_apps",openOtherAppsAfterAmbientStart);state.putString("pending_export",pendingExport);state.putInt("tab",tab);state.putBoolean("reading",reading);state.putBoolean("quiet_reader",quietReader);state.putInt("surah",readerSurah);state.putInt("start",readerStart);if(readingPosition!=null)state.putString("reader_anchor",readingPosition.encode());state.putString("query",searchQuery);state.putBoolean("search_open",searching);state.putInt("search_scope",searchScope);state.putString("hadith_query",hadithQuery);state.putInt("voice_scope",pendingVoiceScope);state.putStringArrayList("hadith_evidence",new ArrayList<>(selectedHadith));state.putStringArrayList("evidence",new ArrayList<>(selectedEvidence));String trace=new JSONObject(selectionTrace).toString();if(trace.length()<=64000)state.putString("selection_trace",trace);}
    @Override protected void onPostResume(){super.onPostResume();resumed=true;deliverResearchPdfResult();deliverPreparedExportResult();deliverRestoreImportResult();if(ambientResumePending){ambientResumePending=false;beginAmbient();}}
    @Override protected void onPause(){resumed=false;captureReaderPosition();super.onPause();}
    @Override protected void onStop(){if(learning!=null&&readingPosition!=null)learning.setReadingPosition(readingPosition.anchorId,readingPosition.encode());super.onStop();}
    @Override protected void onDestroy(){wordAudioPromptGeneration++;wordAudioPlayGeneration++;ui.removeCallbacksAndMessages(null);searchGeneration.incrementAndGet();cancelSearchWork();cancelReaderPrefetch();hadithBrowseGeneration.incrementAndGet();if(hadithBrowseTask!=null)hadithBrowseTask.cancel(true);hadithBrowseTask=null;Dialog dialog=activeDialog;activeDialog=null;if(dialog!=null)dialog.dismiss();Dialog restore=restorePrompt;restorePrompt=null;if(restore!=null)restore.dismiss();if(app!=null&&app.recitationChanged==recitationListener)app.recitationChanged=null;if(app!=null&&app.hadithChanged==hadithListener)app.hadithChanged=null;if(app!=null&&app.operationChanged==operationListener)app.operationChanged=null;if(app!=null&&app.researchPdfChanged==researchPdfListener)app.researchPdfChanged=null;if(app!=null&&app.preparedExportChanged==preparedExportListener)app.preparedExportChanged=null;if(app!=null&&app.restoreImportChanged==restoreImportListener)app.restoreImportChanged=null;if(translationSpeech!=null)translationSpeech.close();super.onDestroy();}
    private boolean openRecitationIntent(Intent intent){
        if(intent==null||content==null||!intent.getBooleanExtra(RecitationService.OPEN_READER,false))return false;
        int surah=intent.getIntExtra(RecitationService.OPEN_SURAH,app==null?1:app.recitationSurah);
        int ayah=intent.getIntExtra(RecitationService.OPEN_AYAH,app==null?1:app.recitationAyah);
        intent.removeExtra(RecitationService.OPEN_READER);intent.removeExtra(RecitationService.OPEN_SURAH);intent.removeExtra(RecitationService.OPEN_AYAH);
        Dialog previous=activeDialog;activeDialog=null;if(previous!=null)previous.dismiss();
        open(surah,ayah);return true;
    }
    @Override protected void onNewIntent(Intent intent){super.onNewIntent(intent);setIntent(intent);if(openRecitationIntent(intent))return;if(intent.getBooleanExtra("open_ambient",false)){intent.removeExtra("open_ambient");if(content==null){ambientSheetRequested=true;return;}tab=3;show();ambientSettings();}}
    private void applyWindowAppearance(){
        applyWindowBars(getWindow());
        backdrop.highContrast=highContrast;backdrop.invalidate();
    }
    private void applyWindowBars(Window window){
        boolean lightBars=Appearance.luminance(appearance.background)>.38;
        if(Build.VERSION.SDK_INT>=30){
            WindowInsetsController controller=window.getInsetsController();
            if(controller!=null){
                int light=WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS|WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                controller.setSystemBarsAppearance(lightBars?light:0,light);
            }
        }else{
            int bars=window.getDecorView().getSystemUiVisibility();
            int light=View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            window.getDecorView().setSystemUiVisibility(lightBars?bars|light:bars&~light);
        }
        if(Build.VERSION.SDK_INT<35){window.setStatusBarColor(appearance.background);window.setNavigationBarColor(appearance.background);}
    }
    private void updateHighContrast(boolean enabled){
        if(highContrast==enabled)return;
        highContrast=enabled;learning.set("contrast",""+enabled);
        show();settings();
    }
    private void show(){
        if(content==null||isDestroyed()||isFinishing())return;
        wordAudioPromptGeneration++;
        applyWindowAppearance();
        captureReaderPosition();hideKeyboard();activeScroll=null;readerScroll=null;restoringReader=null;readerListenButton=null;readerVerses.clear();readerPlayButtons.clear();readerBookmarkButtons.clear();evidenceControls.clear();searchGeneration.incrementAndGet();cancelSearchWork();cancelReaderPrefetch();if(debounce!=null)ui.removeCallbacks(debounce);hidePeek();layout.removeAllViews();searching=false;activeSearchRefresh=null;searchProgress=null;
        header=row(this);pad(header,20,10);layout.addView(header,new LinearLayout.LayoutParams(-1,-2));
        body=column(this);layout.addView(body,new LinearLayout.LayoutParams(-1,0,1));
        recitationBanner=recitationMiniPlayer();LinearLayout.LayoutParams playerSize=new LinearLayout.LayoutParams(-1,-2);playerSize.setMargins(dp(this,16),dp(this,4),dp(this,16),dp(this,5));layout.addView(recitationBanner,playerSize);refreshRecitation();
        operationBanner=button("",this::openOperationStatus);layout.addView(operationBanner);refreshOperationUi();
        bottom=row(this);pad(bottom,6,5);
        LinearLayout.LayoutParams navSize=new LinearLayout.LayoutParams(-1,-2);
        if(appearance.isIvoryPaper()){
            bottom.setBackgroundColor(appearance.surface);
        }else{
            bottom.setBackground(new Surface(this,Surface.Kind.NAV,highContrast));
            navSize.setMargins(dp(this,16),dp(this,6),dp(this,16),dp(this,10));
        }
        layout.addView(bottom,navSize);
        if(tab==0)today();else if(tab==1){if(reading)reader();else library();}else if(tab==2)hadithLibrary();else map();
        nav("sun","Today",0);nav("book","Quran",1);nav("hadith","Hadith",2);nav("cards","Recall",3);
        if(tab==1&&reading&&readerRevealDirection!=0){
            int direction=readerRevealDirection;readerRevealDirection=0;Glass.revealHorizontal(body,direction);
        }else{readerRevealDirection=0;Glass.reveal(body);}
    }
    private void nav(String icon,String title,int index){
        LinearLayout v=column(this);v.setGravity(Gravity.CENTER);pad(v,4,7);
        int ink=tab==index?appearance.buttonInk():MUTED;
        if(appearance.isIvoryPaper()){
            int fill=tab==index?Appearance.mix(appearance.surface,appearance.accent,.11f):Color.TRANSPARENT;
            v.setBackground(Glass.roundedTouch(this,fill,Color.TRANSPARENT,Math.min(appearance.corners,14)));
            if(tab==index)ink=Appearance.readable(appearance.accent,fill);
        }else{
            v.setBackground(Glass.touch(this,tab==index?Surface.Kind.PRIMARY:Surface.Kind.NAV,highContrast));
        }
        Glass.Icon i=new Glass.Icon(this,icon);i.color=ink;v.addView(i,new LinearLayout.LayoutParams(dp(this,22),dp(this,22)));
        TextView t=text(this,title,11,ink);t.setGravity(Gravity.CENTER);v.addView(t);
        v.setContentDescription(title+(tab==index?", selected":""));v.setTooltipText(title);v.setSelected(tab==index);v.setFocusable(true);v.setMinimumHeight(dp(this,56));v.setOnClickListener(x->{
            if(tab==index&&(index!=1||reading)){
                ScrollView target=activeScroll;
                if(target!=null){
                    x.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
                    if(index==1&&reading)hidePeek();
                    if(appearance.reducedEffects||!android.animation.ValueAnimator.areAnimatorsEnabled())target.scrollTo(0,0);else target.smoothScrollTo(0,0);
                }
                return;
            }
            x.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);tab=index;quietReader=false;if(index==1)reading=true;show();
        });Glass.motion(v);
        LinearLayout.LayoutParams item=new LinearLayout.LayoutParams(0,-2,1);item.setMargins(dp(this,3),0,dp(this,3),0);bottom.addView(v,item);
    }
    private View iconButton(String icon,String description,Runnable action){
        return iconButton(icon,description,action,false);
    }
    private View primaryIconButton(String icon,String description,Runnable action){
        return iconButton(icon,description,action,true);
    }
    private View iconButton(String icon,String description,Runnable action,boolean primary){
        FrameLayout f=new FrameLayout(this);f.setMinimumHeight(dp(this,48));f.setMinimumWidth(dp(this,48));f.setContentDescription(description);f.setTooltipText(description);f.setFocusable(true);
        f.setBackground(Glass.touch(this,primary?Surface.Kind.PRIMARY:Surface.Kind.BUTTON,highContrast));
        int glyphSize=primary?25:23;Glass.Icon view=new Glass.Icon(this,icon);view.color=appearance.buttonInk();FrameLayout.LayoutParams p=new FrameLayout.LayoutParams(dp(this,glyphSize),dp(this,glyphSize),Gravity.CENTER);f.addView(view,p);f.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);action.run();});Glass.motion(f);return f;
    }
    private void updateBookmarkButton(FrameLayout button,Glass.Icon icon,boolean saved){
        String action=saved?"Remove bookmark":"Save ayah";
        button.setContentDescription(action);button.setTooltipText(action);button.setSelected(saved);
        icon.setType(saved?"bookmark-filled":"bookmark");icon.color=saved?Appearance.readable(appearance.accent,appearance.buttonSurface()):appearance.buttonInk();icon.invalidate();
    }
    private void updateReaderBookmarkUi(String ayahId,boolean saved){
        FrameLayout button=readerBookmarkButtons.get(ayahId);
        if(button==null||!button.isAttachedToWindow()||button.getChildCount()==0)return;
        View first=button.getChildAt(0);
        if(first instanceof Glass.Icon)updateBookmarkButton(button,(Glass.Icon)first,saved);
    }
    private void clearReaderRecitationOfflineState(int surah){
        if(readerSurah!=surah)return;
        for(FrameLayout play:readerPlayButtons.values())if(play!=null&&play.isAttachedToWindow())setReaderOfflineBadge(play,false);
        refreshReaderPlaybackUi();
    }
    private void setReaderOfflineBadge(FrameLayout button,boolean offline){
        if(button==null)return;
        button.setTag(offline?Boolean.TRUE:Boolean.FALSE);
        View badge=null;
        for(int i=1;i<button.getChildCount();i++){
            View child=button.getChildAt(i);
            if("reader-offline-badge".equals(child.getTag())){badge=child;break;}
        }
        if(offline&&badge==null){
            Glass.Icon tick=new Glass.Icon(this,"check");tick.color=MINT;tick.setTag("reader-offline-badge");
            FrameLayout.LayoutParams badgeSize=new FrameLayout.LayoutParams(dp(this,13),dp(this,13),Gravity.BOTTOM|Gravity.END);
            badgeSize.setMarginEnd(dp(this,4));badgeSize.bottomMargin=dp(this,4);button.addView(tick,badgeSize);
        }else if(!offline&&badge!=null)button.removeView(badge);
    }
    private LinearLayout scrollBody(){GestureScrollView sc=new GestureScrollView(this);sc.setFillViewport(false);sc.setClipToPadding(false);sc.setOverScrollMode(View.OVER_SCROLL_NEVER);activeScroll=sc;body.addView(sc,new LinearLayout.LayoutParams(-1,-1));LinearLayout page=column(this);pad(page,20,12);sc.addView(page);return page;}
    private LinearLayout card(LinearLayout parent,Surface.Kind kind){LinearLayout v=column(this);pad(v,22,20);v.setBackground(new Surface(this,kind,highContrast));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(this,16);parent.addView(v,lp);return v;}
    private TextView button(String title,Runnable click){return action(title,click,false);}
    private TextView primary(String title,Runnable click){return action(title,click,true);}
    private View settingsRow(String icon,String title,Runnable click){
        LinearLayout row=row(this);pad(row,14,9);row.setMinimumHeight(dp(this,52));row.setBackground(Glass.touch(this,Surface.Kind.BUTTON,highContrast));row.setFocusable(true);row.setClickable(true);
        Glass.Icon glyph=new Glass.Icon(this,icon);glyph.color=MINT;row.addView(glyph,new LinearLayout.LayoutParams(dp(this,24),dp(this,24)));
        TextView label=text(this,title,15,INK);label.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));pad(label,12,0);row.addView(label,new LinearLayout.LayoutParams(0,-2,1));
        Glass.Icon next=new Glass.Icon(this,"next");next.color=MUTED;row.addView(next,new LinearLayout.LayoutParams(dp(this,20),dp(this,20)));
        row.setContentDescription(title);row.setTooltipText(title);row.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);click.run();});Glass.motion(row);return row;
    }
    private View actionRow(String icon,String title,Runnable click){
        LinearLayout row=row(this);pad(row,14,9);row.setMinimumHeight(dp(this,52));row.setBackground(Glass.touch(this,Surface.Kind.BUTTON,highContrast));row.setFocusable(true);row.setClickable(true);
        Glass.Icon glyph=new Glass.Icon(this,icon);glyph.color=MINT;row.addView(glyph,new LinearLayout.LayoutParams(dp(this,24),dp(this,24)));
        TextView label=text(this,title,15,INK);label.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));pad(label,12,0);row.addView(label,new LinearLayout.LayoutParams(0,-2,1));
        row.setContentDescription(title);row.setTooltipText(title);row.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);click.run();});Glass.motion(row);return row;
    }
    private LinearLayout ayahShortcut(String icon,String title,Runnable click) {
        LinearLayout box=column(this);box.setGravity(Gravity.CENTER);pad(box,8,8);
        box.setMinimumHeight(dp(this,66));box.setFocusable(true);
        box.setBackground(Glass.roundedTouch(this,appearance.buttonSurface(),readerToolBorder(),Math.min(appearance.corners,14)));
        Glass.Icon glyph=new Glass.Icon(this,icon);glyph.color=appearance.buttonInk();
        box.addView(glyph,new LinearLayout.LayoutParams(dp(this,24),dp(this,24)));
        TextView name=text(this,title,13,appearance.buttonInk());
        name.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));name.setGravity(Gravity.CENTER);
        box.addView(name);
        box.setContentDescription(title);box.setTooltipText(title);
        box.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);click.run();});
        Glass.motion(box);return box;
    }
    private View actionChip(String icon,String title,Runnable click){
        return actionChip(icon,title,click,false);
    }
    private View primaryActionChip(String icon,String title,Runnable click){
        return actionChip(icon,title,click,true);
    }
    private View actionChip(String icon,String title,Runnable click,boolean primary){
        LinearLayout chip=row(this);pad(chip,12,9);chip.setGravity(Gravity.CENTER);chip.setMinimumHeight(dp(this,48));
        chip.setBackground(Glass.touch(this,primary?Surface.Kind.PRIMARY:Surface.Kind.BUTTON,highContrast));chip.setFocusable(true);chip.setClickable(true);
        Glass.Icon glyph=new Glass.Icon(this,icon);glyph.color=appearance.buttonInk();chip.addView(glyph,new LinearLayout.LayoutParams(dp(this,20),dp(this,20)));
        TextView name=text(this,title,13,appearance.buttonInk());name.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));pad(name,8,0);chip.addView(name);
        chip.setContentDescription(title);chip.setTooltipText(title);chip.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);click.run();});Glass.motion(chip);return chip;
    }
    private TextView action(String title,Runnable click,boolean primary){TextView b=text(this,title,14,appearance.buttonInk());b.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));b.setGravity(Gravity.CENTER);pad(b,16,13);b.setMinimumHeight(dp(this,48));b.setBackground(Glass.touch(this,primary?Surface.Kind.PRIMARY:Surface.Kind.BUTTON,highContrast));b.setFocusable(true);b.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);click.run();});Glass.motion(b);return b;}
    private TextView label(String text){TextView v=Glass.text(this,text,11,INK);v.setLetterSpacing(.12f);return v;}
    private void gap(LinearLayout v,int dp){View gap=new View(this);v.addView(gap,new LinearLayout.LayoutParams(1,Glass.dp(this,dp)));}
    private ArabicText arabic(String value,float size){ArabicText v=new ArabicText(this);v.setText(value);v.setTextSize(size);v.setReliefEnabled(!highContrast);v.setTypeface(arabicFont);v.setTextDirection(View.TEXT_DIRECTION_RTL);v.setLayoutDirection(View.LAYOUT_DIRECTION_RTL);v.setGravity(Gravity.CENTER);v.setLineSpacing(dp(this,appearance.spacing),1.08f);return v;}
    private ArabicText hadithArabic(String value,float size){
        ArabicText v=new ArabicText(this);v.setText(value);v.setTextSize(size);v.setTypeface(appearance.hadithTypeface(this));
        v.setReliefEnabled(!highContrast);v.setTextDirection(View.TEXT_DIRECTION_RTL);v.setLayoutDirection(View.LAYOUT_DIRECTION_RTL);v.setGravity(Gravity.START);
        v.setIncludeFontPadding(true);v.setLineSpacing(dp(this,appearance.spacing*.4f),1f);
        if(Build.VERSION.SDK_INT>=28)v.setFallbackLineSpacing(false);
        return v;
    }
    private void caption(LinearLayout v,String value){TextView t=text(this,value,13,MUTED);t.setLineSpacing(dp(this,3),1.12f);v.addView(t);}
    private void toast(String value){if(!isDestroyed()&&!isFinishing())Toast.makeText(this,value,Toast.LENGTH_SHORT).show();}

    private void mainTabHeading(String title) {
        pad(header,16,8);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView name=text(this,title,26,INK);
        name.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        if(Build.VERSION.SDK_INT>=28)name.setAccessibilityHeading(true);
        header.addView(name,new LinearLayout.LayoutParams(0,-2,1));
        View settings=iconButton("settings","Settings",this::settings);
        stylePaperIcon(settings);
        header.addView(settings);
    }
    private LinearLayout groupedRows(LinearLayout parent,String title,boolean boxed) {
        if(title!=null){
            TextView heading=text(this,title,15,INK);
            heading.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
            if(Build.VERSION.SDK_INT>=28)heading.setAccessibilityHeading(true);
            LinearLayout.LayoutParams size=new LinearLayout.LayoutParams(-1,-2);
            size.bottomMargin=dp(this,6);
            parent.addView(heading,size);
        }
        if(boxed){
            LinearLayout group=card(parent,Surface.Kind.PANEL);
            pad(group,5,4);
            return group;
        }
        LinearLayout group=column(this);
        parent.addView(group,new LinearLayout.LayoutParams(-1,-2));
        return group;
    }
    private void sectionDivider(LinearLayout parent,int inset) {
        View rule=new View(this);
        rule.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        rule.setBackgroundColor(Appearance.mix(appearance.effectiveSurface(),appearance.accent,.16f));
        LinearLayout.LayoutParams size=new LinearLayout.LayoutParams(-1,dp(this,1));
        size.setMarginStart(dp(this,inset));size.setMarginEnd(dp(this,inset));
        parent.addView(rule,size);
    }
    private void addGroupRow(LinearLayout group,View entry) {
        if(group.getChildCount()>0)sectionDivider(group,12);
        entry.setBackground(Glass.roundedTouch(this,Color.TRANSPARENT,Color.TRANSPARENT,Math.min(appearance.corners,12)));
        group.addView(entry,new LinearLayout.LayoutParams(-1,-2));
    }
    private void emphasizeAction(LinearLayout button) {
        int fill=Appearance.readable(appearance.accent,appearance.background);
        int ink=Appearance.readable(appearance.background,fill);
        button.setBackground(Glass.roundedTouch(this,fill,Color.TRANSPARENT,Math.min(appearance.corners,14)));
        Glass.Icon glyph=(Glass.Icon)button.getChildAt(0);
        glyph.color=ink;glyph.invalidate();
        ((TextView)button.getChildAt(1)).setTextColor(ink);
    }
    private void today(){
        mainTabHeading("Today");
        LinearLayout page=scrollBody();pad(page,16,4);
        ContentStore.Surah s=content.surah(readerSurah);
        RecallTarget lastPlace=readingPosition==null?null:RecallTarget.parse(readingPosition.anchorId);
        int resumeAyah=lastPlace==null?readerStart:lastPlace.ayah;
        Ayah resume=content.ayah("Q:"+readerSurah+":"+resumeAyah);
        if(resume==null){resumeAyah=readerStart;resume=content.ayah("Q:"+readerSurah+":"+resumeAyah);}
        if(resume==null){readerSurah=1;resumeAyah=1;s=content.surah(1);resume=content.ayah("Q:1:1");}
        final Ayah resumeTarget=resume;

        LinearLayout hero=card(page,Surface.Kind.HERO);pad(hero,16,15);
        LinearLayout location=row(this);location.setGravity(Gravity.CENTER_VERTICAL);
        TextView title=text(this,s.name,22,INK);
        title.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        location.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        TextView progress=text(this,"Ayah "+resumeAyah+" of "+s.count,13,MUTED);
        progress.setGravity(Gravity.END);progress.setMaxWidth(dp(this,112));
        LinearLayout.LayoutParams progressSize=new LinearLayout.LayoutParams(-2,-2);
        progressSize.setMarginStart(dp(this,10));location.addView(progress,progressSize);
        hero.addView(location);
        TextView preview=arabic(resume.arabic,30);
        preview.setLineSpacing(dp(this,4),.92f);
        preview.setMaxLines(2);preview.setEllipsize(TextUtils.TruncateAt.END);
        hero.addView(preview);gap(hero,8);
        View openQuran=primaryActionChip("book","Continue reading",()->{tab=1;reading=true;show();});
        emphasizeAction((LinearLayout)openQuran);
        hero.addView(openQuran,new LinearLayout.LayoutParams(-1,-2));

        LinearLayout library=groupedRows(page,"Saved and study",true);
        addGroupRow(library,settingsRow("bookmark","Bookmarks · "+learning.bookmarks().size()+" saved",this::bookmarks));
        addGroupRow(library,settingsRow("book","Study library",this::studyLibrary));

        LinearLayout preferences=groupedRows(page,"Reading preferences",true);
        addGroupRow(preferences,settingsRow("text","Appearance · Colors & fonts",this::appearanceStudio));
        addGroupRow(preferences,settingsRow("settings","Translation & reading",this::settings));
        addGroupRow(preferences,settingsRow("speaker","Reciter & downloads",()->audioControls(resumeTarget)));
    }
    private void appearanceStudio(){
        Dialog previous=activeDialog;activeDialog=null;if(previous!=null)previous.dismiss();
        TranslationStore.Entry sample=app.translations==null?null:app.translations.get(translationId,"Q:1:1");
        activeDialog=AppearanceStudio.show(this,content.ayah("Q:1:1").arabic,sample==null?"Selected translation is not installed.":sample.text+"\n"+sample.edition.attribution(),sample!=null&&"ur".equals(sample.edition.language),()->{
            activeDialog=null;if(isFinishing()||isChangingConfigurations())return;
            appearance=Appearance.load(this);Glass.apply(appearance);arabicFont=appearance.typeface(this);arabicSize=appearance.arabicSize;show();
        });
    }
    private void hadithLibrary(){
        mainTabHeading("Hadith");
        hadithHits.clear();selectedHadith.clear();hadithTotal=0;
        LinearLayout page=scrollBody();pad(page,16,4);
        HadithStore store=app.hadith;
        if(store==null){
            LinearLayout unavailable=card(page,Surface.Kind.HERO);
            if(app.hadithLoading){
                unavailable.addView(premiumLoading("Opening Hadith Library","Loading the offline collections…"));
            }else{
                unavailable.addView(text(this,"Hadith pack unavailable",21,INK));gap(unavailable,8);
                caption(unavailable,app.hadithLoadError==null?"This app build has no offline Hadith pack.":app.hadithLoadError);
            }
            return;
        }

        View searchEntry=settingsRow("search","Search Hadith",()->{searchScope=UnifiedQuery.HADITH;searchScreen();});
        searchEntry.setBackground(Glass.roundedTouch(this,appearance.buttonSurface(),readerToolBorder(),Math.min(appearance.corners,14)));
        page.addView(searchEntry,new LinearLayout.LayoutParams(-1,-2));gap(page,7);

        List<HadithStore.CollectionInfo> collections=new ArrayList<>();
        for(HadithStore.CollectionInfo info:store.collections()){
            if(!"HadeethEnc — Arabic Hadiths".equals(info.nameEn))collections.add(info);
        }
        LinearLayout catalog=row(this);catalog.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout listing=column(this);
        TextView label=text(this,collections.size()+" collections",17,INK);
        label.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        if(Build.VERSION.SDK_INT>=28)label.setAccessibilityHeading(true);
        listing.addView(label);
        catalog.addView(listing,new LinearLayout.LayoutParams(0,-2,1));
        View about=iconButton("info","About this edition",()->{
            LinearLayout details=sheet("Hadith edition");caption(details,store.sourceName+" · "+store.sourceVersion);
            caption(details,store.redistributionBasis);caption(details,"Reference numbering follows this edition. Other editions can use different numbers.");
        });
        stylePaperIcon(about);catalog.addView(about);
        page.addView(catalog);gap(page,3);
        LinearLayout list=groupedRows(page,null,true);
        for(HadithStore.CollectionInfo info:collections){
            addGroupRow(list,hadithCatalogRow(info.nameEn,info.nameAr,info.count,()->hadithCollection(info.id)));
        }
    }
    private String hadithRecordCount(int count) {
        return String.format(Locale.getDefault(),"%,d",count)+(count==1?" record":" records");
    }
    private View hadithCatalogRow(String title,String arabicName,int count,Runnable open) {
        LinearLayout entry=row(this);entry.setGravity(Gravity.CENTER_VERTICAL);
        entry.setPaddingRelative(dp(this,12),dp(this,9),dp(this,12),dp(this,9));
        entry.setMinimumHeight(dp(this,64));entry.setFocusable(true);
        LinearLayout names=column(this);
        TextView name=text(this,title,16,INK);
        name.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        names.addView(name);
        String recordCount=hadithRecordCount(count);
        names.addView(text(this,recordCount,12,MUTED));
        entry.addView(names,new LinearLayout.LayoutParams(0,-2,1));
        if(arabicName!=null&&!arabicName.isEmpty()){
            TextView original=hadithArabic(arabicName,19);
            original.setLineSpacing(0,.86f);
            original.setMaxWidth(dp(this,106));
            LinearLayout.LayoutParams originalSize=new LinearLayout.LayoutParams(-2,-2);
            originalSize.setMarginStart(dp(this,9));entry.addView(original,originalSize);
        }
        Glass.Icon arrow=new Glass.Icon(this,"next");arrow.color=MUTED;
        LinearLayout.LayoutParams arrowSize=new LinearLayout.LayoutParams(dp(this,20),dp(this,20));
        arrowSize.setMarginStart(dp(this,8));entry.addView(arrow,arrowSize);
        entry.setContentDescription(title+", "+recordCount+(arabicName==null?"":", "+arabicName));
        entry.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);open.run();});
        Glass.cardMotion(entry);
        return entry;
    }
    private void cancelSearchWork(){
        setSearchBusy(false);
        if(searchTimeout!=null)ui.removeCallbacks(searchTimeout);searchTimeout=null;
        if(searchCancellation!=null)searchCancellation.cancel();searchCancellation=null;
        if(searchTask!=null)searchTask.cancel(true);
        if(quranSearchTask!=null)quranSearchTask.cancel(true);
    }
    private CancellationSignal beginSearch(int generation,TextView status){
        CancellationSignal signal=new CancellationSignal();searchCancellation=signal;
        searchTimeout=()->{
            if(searchGeneration.get()!=generation||searchCancellation!=signal)return;
            cancelSearchWork();pendingCorpora=0;pendingSearchJobs=0;setSearchBusy(false);
            status.setText("Search took too long. Try again — your full pasted text is supported.");
        };
        ui.postDelayed(searchTimeout,20000);return signal;
    }
    private void finishSearch(CancellationSignal signal){
        if(searchCancellation!=signal)return;
        if(searchTimeout!=null)ui.removeCallbacks(searchTimeout);searchTimeout=null;searchCancellation=null;setSearchBusy(false);
    }
    private Map<String,HadithCardMeta> prepareHadithCards(HadithStore.SearchPage response,CancellationSignal signal){
        LinkedHashMap<String,HadithCardMeta> out=new LinkedHashMap<>();HadithStore store=app.hadith;
        if(store==null||response==null)return out;
        for(HadithStore.Hit hit:response.hits){
            if(Thread.currentThread().isInterrupted())throw new CancellationException();
            signal.throwIfCanceled();
            out.put(hit.record.id,new HadithCardMeta(store.grades(hit.record.id)));
        }
        return out;
    }
    private void loadHadithSearch(String q,int offset,int generation,LinearLayout list,TextView status,TextView more){
        if(searchGeneration.get()!=generation||isDestroyed()||!searching)return;
        setSearchBusy(true);status.setText("Loading more Hadith matches…");
        if(more!=null&&more.isAttachedToWindow()){more.setEnabled(false);more.setText("Loading 50 more Hadith matches…");}
        final CancellationSignal signal=searchCancellation!=null?searchCancellation:beginSearch(generation,status);
        pendingSearchJobs++;
        searchTask=app.searchWorker.submit(()->{try{
            HadithStore.SearchPage response=app.hadith.searchPage(q,50,offset,signal);
            Map<String,HadithCardMeta> metadata=prepareHadithCards(response,signal);
            ui.post(()->{if(isDestroyed()||!searching||signal.isCanceled()||searchGeneration.get()!=generation)return;
                if(more!=null&&more.getParent() instanceof ViewGroup)((ViewGroup)more.getParent()).removeView(more);
                appendHadithResults(q,response,metadata,generation,list,status);if(--pendingSearchJobs==0)finishSearch(signal);
            });
        }catch(CancellationException|OperationCanceledException ignored){ui.post(()->{
            if(!isDestroyed()&&searching&&searchGeneration.get()==generation&&more!=null&&more.isAttachedToWindow()){
                more.setEnabled(true);more.setText("Show 50 more Hadith matches");
            }
        });}catch(Exception error){ui.post(()->{
            if(!isDestroyed()&&searching&&!signal.isCanceled()&&searchGeneration.get()==generation){
                if(--pendingSearchJobs==0)finishSearch(signal);
                if(more!=null&&more.isAttachedToWindow()){more.setEnabled(true);more.setText("Show 50 more Hadith matches");}
                status.setText("Hadith search could not finish. Retry below.");
            }
        });}});
    }
    private void appendHadithResults(String q,HadithStore.SearchPage response,Map<String,HadithCardMeta> metadata,int generation,LinearLayout list,TextView status){
        hadithTotal=response.total;hadithHits.addAll(response.hits);
        if(response.offset==0)showSearchShortcut(list,true,q);
        appendHadithBatch(q,response,metadata,generation,list,status,0);
    }
    private void appendHadithBatch(String q,HadithStore.SearchPage response,Map<String,HadithCardMeta> metadata,int generation,LinearLayout list,TextView status,int cursor){
        if(isDestroyed()||!searching||searchGeneration.get()!=generation)return;
        boolean browse=HadithQuery.parse(q).isCollectionBrowse();
        int end=Math.min(cursor+SEARCH_RENDER_BATCH,response.hits.size());
        for(HadithStore.Hit hit:response.hits.subList(cursor,end)){
            LinearLayout wrapper=column(this);list.addView(wrapper);
            wrapper.addView(label(browse?"COLLECTION RECORD":hit.reference?"REFERENCE MATCH":hit.match.band+" TEXT MATCH"));
            if(!hit.reference&&!browse)caption(wrapper,hit.match.explanation());
            hadithResultCard(wrapper,hit.record,metadata.get(hit.record.id));
            wrapper.addView(button("Remember this match",()->rememberSearch(true,q,hit.record.id)));
            CheckBox select=new CheckBox(this);select.setText("Select for PDF");select.setTextColor(INK);select.setMinHeight(dp(this,48));select.setChecked(selectedHadith.contains(hit.record.id));wrapper.addView(select);
            select.setOnCheckedChangeListener((v,checked)->{
                if(!checked){selectedHadith.remove(hit.record.id);return;}
                if(selectedHadith.contains(hit.record.id))return;
                if(selectedHadith.size()>=ResearchExport.MAX_RECORDS){v.setChecked(false);toast("Select up to "+ResearchExport.MAX_RECORDS+" Hadith records per PDF");return;}
                selectedHadith.add(hit.record.id);
            });gap(wrapper,16);
        }
        if(end<response.hits.size()){
            status.setText("Showing "+(response.offset+end)+" of "+response.total+"…");
            list.postOnAnimation(()->appendHadithBatch(q,response,metadata,generation,list,status,end));return;
        }
        status.setText(response.total==0?(HadithQuery.parse(q).isReference()?"This reference is not in the installed edition. Check its numbering or search an Arabic phrase.":"No Hadith text match in the installed edition."):hadithHits.size()+" of "+response.total+(response.limited?" closest Hadith matches · Narrow the phrase for more precision":" Hadith matches"));
        if(response.nextOffset<response.total){TextView more=button("Show 50 more Hadith matches",()->{});list.addView(more);more.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);loadHadithSearch(q,response.nextOffset,generation,list,status,more);});}
    }

    private void hadithResultCard(LinearLayout parent,HadithStore.Record record,HadithCardMeta metadata){
        HadithStore store=app.hadith;if(store==null)return;
        HadithStore.CollectionInfo info=store.collection(record.collectionId);
        LinearLayout c=card(parent,Surface.Kind.PANEL);
        c.addView(label((info==null?record.collectionId:info.nameEn)+" · "+record.number));gap(c,10);
        TextView ar=hadithArabic(record.arabic,Math.min(appearance.arabicSize,28));ar.setMaxLines(5);ar.setEllipsize(TextUtils.TruncateAt.END);c.addView(ar);gap(c,8);
        List<String> grades=metadata==null?Collections.emptyList():metadata.grades;if(!grades.isEmpty())caption(c,String.join(" · ",grades));
        c.setFocusable(true);c.setContentDescription((info==null?"Hadith":info.nameEn)+" "+record.number);
        c.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);hadithRecord(record.id);});Glass.cardMotion(c);
    }

    private int beginHadithBrowse(){
        int generation=hadithBrowseGeneration.incrementAndGet();
        Future<?> previous=hadithBrowseTask;hadithBrowseTask=null;
        if(previous!=null)previous.cancel(true);
        return generation;
    }
    private boolean liveHadithBrowse(int generation,View page){
        return generation==hadithBrowseGeneration.get()&&!isDestroyed()&&!isFinishing()&&page!=null&&page.isAttachedToWindow();
    }
    private void hadithCollection(String collectionId){
        HadithStore store=app.hadith;if(store==null)return;
        HadithStore.CollectionInfo info=store.collection(collectionId);if(info==null)return;
        int generation=beginHadithBrowse();
        HadithPage screen=new HadithPage(info.nameEn,null,null);
        LinearLayout page=screen.content;
        page.addView(premiumLoading("Opening "+info.nameEn,"Loading books from the verified local Hadith pack…"));
        try{
            hadithBrowseTask=app.hadithBrowseWorker.submit(()->{
                try{
                    final List<HadithStore.BookInfo> books=store.books(collectionId);
                    final List<HadithStore.Record> direct=books.isEmpty()?store.records(collectionId,null,null,51,0):Collections.emptyList();
                    ui.post(()->{
                        if(!liveHadithBrowse(generation,page))return;
                        page.removeAllViews();
                        if(books.isEmpty()){renderHadithRecordsPage(screen,info.nameEn,collectionId,null,null,0,direct,null);return;}
                        caption(page,info.edition);gap(page,12);
                        LinearLayout list=groupedRows(page,"Books",true);
                        for(HadithStore.BookInfo book:books){
                            String bookLabel=book.nameEn==null?"Book "+book.number:book.number+" · "+book.nameEn;
                            addGroupRow(list,hadithCatalogRow(bookLabel,book.nameAr,book.count,()->hadithBook(collectionId,book)));
                        }
                    });
                }catch(Exception error){
                    android.util.Log.w("AarisHadith","Hadith collection could not open",error);
                    ui.post(()->{if(liveHadithBrowse(generation,page)){page.removeAllViews();caption(page,"This Hadith collection could not be opened. Please try again.");}});
                }
            });
        }catch(RejectedExecutionException rejected){page.removeAllViews();caption(page,"Hadith browsing could not start. Please try again.");}
    }

    private void hadithBook(String collectionId,HadithStore.BookInfo book){
        HadithStore store=app.hadith;if(store==null)return;
        String title=book.nameEn==null?"Book "+book.number:book.nameEn;
        int generation=beginHadithBrowse();
        HadithPage screen=new HadithPage(title,()->hadithCollection(collectionId),null);
        LinearLayout page=screen.content;
        page.addView(premiumLoading("Opening "+title,"Loading chapters from the verified local Hadith pack…"));
        try{
            hadithBrowseTask=app.hadithBrowseWorker.submit(()->{
                try{
                    final List<HadithStore.ChapterInfo> chapters=store.chapters(collectionId,book.id);
                    final List<HadithStore.Record> direct=chapters.isEmpty()?store.records(collectionId,book.id,null,51,0):Collections.emptyList();
                    ui.post(()->{
                        if(!liveHadithBrowse(generation,page))return;
                        page.removeAllViews();
                        if(chapters.isEmpty()){renderHadithRecordsPage(screen,title,collectionId,book.id,null,0,direct,()->hadithCollection(collectionId));return;}
                        if(book.nameAr!=null)page.addView(arabic(book.nameAr,26));gap(page,10);
                        Runnable backToBook=()->hadithBook(collectionId,book);
                        page.addView(button("Browse all "+book.count+" records",()->hadithRecordsPage(title,collectionId,book.id,null,0,backToBook)));gap(page,14);
                        page.addView(label("CHAPTERS"));gap(page,8);
                        for(HadithStore.ChapterInfo chapter:chapters){
                            String name=chapter.nameEn==null?"Chapter "+chapter.number:chapter.nameEn;
                            TextView b=button(chapter.number+" · "+name+"  ("+chapter.count+")",
                                ()->hadithRecordsPage(name,collectionId,book.id,chapter.id,0,backToBook));
                            b.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);page.addView(b);gap(page,8);
                        }
                    });
                }catch(Exception error){
                    android.util.Log.w("AarisHadith","Hadith book could not open",error);
                    ui.post(()->{if(liveHadithBrowse(generation,page)){page.removeAllViews();caption(page,"This Hadith book could not be opened. Please try again.");}});
                }
            });
        }catch(RejectedExecutionException rejected){page.removeAllViews();caption(page,"Hadith browsing could not start. Please try again.");}
    }

    private void renderHadithRecordsPage(HadithPage screen,String title,String collectionId,String bookId,String chapterId,int offset,List<HadithStore.Record> records,Runnable back){
        final int size=50,visibleCount=Math.min(size,records.size());
        boolean hasPrevious=offset>0;
        boolean hasNext=records.size()>size;
        LinearLayout page=screen.content;
        if(visibleCount==0){
            caption(page,"No records in this section.");
            return;
        }
        String recordRange="Records "+(offset+1)+"–"+(offset+visibleCount);
        if(!hasPrevious&&!hasNext){
            caption(page,recordRange+" · Offline");
            gap(page,12);
        }
        LinearLayout recordsList=groupedRows(page,null,true);
        for(HadithStore.Record record:records.subList(0,visibleCount)){
            addGroupRow(recordsList,settingsRow("hadith","Hadith "+record.number,()->{
                int scrollY=screen.scroll.getScrollY();
                Runnable returnToPage=()->hadithRecordsPage(title,collectionId,bookId,chapterId,offset,back,scrollY);
                hadithRecord(record.id,bookId,chapterId,returnToPage);
            }));
        }
        if(hasPrevious||hasNext){
            LinearLayout nav=row(this);pad(nav,20,7);
            nav.setGravity(Gravity.CENTER_VERTICAL);
            nav.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            int touchSize=dp(this,48);
            View previous=iconButton("back","Previous Hadith page",()->
                hadithRecordsPage(title,collectionId,bookId,chapterId,Math.max(0,offset-size),back));
            previous.setEnabled(hasPrevious);previous.setAlpha(hasPrevious?1f:.36f);
            nav.addView(previous,new LinearLayout.LayoutParams(touchSize,touchSize));
            TextView range=text(this,recordRange,14,INK);
            range.setGravity(Gravity.CENTER);
            range.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
            nav.addView(range,new LinearLayout.LayoutParams(0,-2,1));
            View next=iconButton("next","Next Hadith page",()->
                hadithRecordsPage(title,collectionId,bookId,chapterId,offset+size,back));
            next.setEnabled(hasNext);next.setAlpha(hasNext?1f:.36f);
            nav.addView(next,new LinearLayout.LayoutParams(touchSize,touchSize));
            screen.setFooter(nav);
        }
    }

    private void hadithRecordsPage(String title,String collectionId,String bookId,String chapterId,int offset,Runnable back){
        hadithRecordsPage(title,collectionId,bookId,chapterId,offset,back,0);
    }
    private void hadithRecordsPage(String title,String collectionId,String bookId,String chapterId,int offset,Runnable back,int scrollY){
        HadithStore store=app.hadith;if(store==null)return;
        int generation=beginHadithBrowse();
        HadithPage screen=new HadithPage(title,back,null);
        LinearLayout page=screen.content;
        page.addView(premiumLoading("Loading Hadith","Opening saved records from this section…"));
        try{
            hadithBrowseTask=app.hadithBrowseWorker.submit(()->{
                try{
                    final List<HadithStore.Record> records=store.records(collectionId,bookId,chapterId,51,offset);
                    ui.post(()->{
                        if(!liveHadithBrowse(generation,page))return;
                        page.removeAllViews();
                        renderHadithRecordsPage(screen,title,collectionId,bookId,chapterId,offset,records,back);
                        if(scrollY>0)page.addOnLayoutChangeListener(new View.OnLayoutChangeListener(){
                            @Override public void onLayoutChange(View v,int l,int t,int r,int b,int oldL,int oldT,int oldR,int oldB){
                                v.removeOnLayoutChangeListener(this);
                                screen.scroll.scrollTo(0,scrollY);
                            }
                        });
                    });
                }catch(Exception error){
                    android.util.Log.w("AarisHadith","Hadith records could not load",error);
                    ui.post(()->{if(liveHadithBrowse(generation,page)){page.removeAllViews();caption(page,"These Hadith records could not be loaded. Please try again.");}});
                }
            });
        }catch(RejectedExecutionException rejected){page.removeAllViews();caption(page,"Hadith browsing could not start. Please try again.");}
    }

    private void hadithRecord(String id,String bookId,String chapterId,Runnable back){
        HadithStore store=app.hadith;
        if(store!=null)new HadithRecordReader(store,bookId,chapterId,back).load(id);
    }
    private void hadithRecord(String id){hadithRecord(id,null,null,null);}
    private final class HadithPage {
        final TextView title;
        final ScrollView scroll;
        final LinearLayout content;
        private final LinearLayout footerArea;

        HadithPage(String name,Runnable back,View footer){
            wordAudioPromptGeneration++;
            hidePeek();hideKeyboard();
            Dialog previous=activeDialog;activeDialog=null;
            if(previous!=null)previous.dismiss();
            Dialog dialog=new Dialog(MainActivity.this,android.R.style.Theme_Material_Light_NoActionBar);
            activeDialog=dialog;
            dialog.setCanceledOnTouchOutside(false);
            if(back!=null)dialog.setOnCancelListener(d->{if(!isDestroyed()&&!isFinishing())back.run();});
            dialog.setOnDismissListener(d->{if(activeDialog==dialog)activeDialog=null;});

            LinearLayout screen=column(MainActivity.this);
            screen.setBackgroundColor(appearance.background);
            screen.setOnApplyWindowInsetsListener((view,insets)->{
                if(Build.VERSION.SDK_INT>=30){
                    Insets edges=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                    view.setPadding(edges.left,edges.top,edges.right,edges.bottom);
                }
                return insets;
            });
            LinearLayout toolbar=row(MainActivity.this);pad(toolbar,16,5);
            toolbar.setGravity(Gravity.CENTER_VERTICAL);
            View up=iconButton("back","Back",dialog::cancel);
            stylePaperIcon(up);
            toolbar.addView(up,new LinearLayout.LayoutParams(dp(MainActivity.this,48),dp(MainActivity.this,48)));
            title=text(MainActivity.this,name,21,INK);
            title.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
            title.setMaxLines(2);title.setEllipsize(TextUtils.TruncateAt.END);
            if(Build.VERSION.SDK_INT>=28)title.setAccessibilityHeading(true);
            LinearLayout.LayoutParams titleSize=new LinearLayout.LayoutParams(0,-2,1);
            titleSize.setMarginStart(dp(MainActivity.this,8));toolbar.addView(title,titleSize);
            screen.addView(toolbar);
            sectionDivider(screen,20);

            scroll=new ScrollView(MainActivity.this);
            scroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
            content=column(MainActivity.this);pad(content,20,14);
            scroll.addView(content);
            screen.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
            footerArea=column(MainActivity.this);
            screen.addView(footerArea,new LinearLayout.LayoutParams(-1,-2));
            setFooter(footer);
            dialog.setContentView(screen);
            Window window=dialog.getWindow();
            if(window!=null){
                window.setBackgroundDrawableResource(android.R.color.transparent);
                window.clearFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
                if(Build.VERSION.SDK_INT>=30)window.setDecorFitsSystemWindows(false);
            }
            dialog.show();
            if(window!=null){window.setLayout(-1,-1);applyWindowBars(window);}
            screen.requestApplyInsets();
        }
        private void setFooter(View footer){
            footerArea.removeAllViews();
            footerArea.setVisibility(footer==null?View.GONE:View.VISIBLE);
            if(footer==null)return;
            sectionDivider(footerArea,20);
            footerArea.addView(footer,new LinearLayout.LayoutParams(-1,-2));
        }
    }
    private final class HadithRecordReader {
        private final HadithStore store;
        private final String bookId,chapterId;
        private final HadithPage screen;
        private final LinearLayout page;
        private final View previous,next;
        private final TextView position;
        private HadithStore.Neighbors neighbors;
        private boolean loading;

        HadithRecordReader(HadithStore store,String bookId,String chapterId,Runnable back){
            this.store=store;
            this.bookId=bookId;
            this.chapterId=chapterId;
            LinearLayout navigation=row(MainActivity.this);pad(navigation,20,7);
            navigation.setGravity(Gravity.CENTER_VERTICAL);
            navigation.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            previous=iconButton("back","Previous Hadith",()->step(false));
            next=iconButton("next","Next Hadith",()->step(true));
            int touchSize=dp(MainActivity.this,48);
            navigation.addView(previous,new LinearLayout.LayoutParams(touchSize,touchSize));
            position=text(MainActivity.this,"",14,INK);
            position.setGravity(Gravity.CENTER);
            position.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
            navigation.addView(position,new LinearLayout.LayoutParams(0,-2,1));
            navigation.addView(next,new LinearLayout.LayoutParams(touchSize,touchSize));
            updateNavigation();
            screen=new HadithPage("Hadith",back,navigation);
            page=screen.content;
            page.addView(premiumLoading("Opening Hadith","Loading source text and local evidence…"));
        }
        private void step(boolean forward){
            if(loading||neighbors==null)return;
            String id=forward?neighbors.nextId:neighbors.previousId;
            if(id!=null)load(id);
        }
        private void load(String id){
            int generation=beginHadithBrowse();
            loading=true;
            try{
                hadithBrowseTask=app.hadithBrowseWorker.submit(()->{
                    try{
                        HadithStore.Record record=store.record(id);
                        HadithDetailMeta detail=record==null?null:new HadithDetailMeta(
                            record,store.grades(id),store.references(id),store.neighbors(record,bookId,chapterId));
                        ui.post(()->{
                            if(!liveHadithBrowse(generation,page))return;
                            loading=false;
                            if(detail==null)showFailure("This Hadith record is not available in the installed edition.");
                            else render(detail);
                        });
                    }catch(Exception error){
                        android.util.Log.w("AarisHadith","Hadith record could not open",error);
                        ui.post(()->{
                            if(liveHadithBrowse(generation,page))showFailure("This Hadith record could not be opened. Please try again.");
                        });
                    }
                });
            }catch(RejectedExecutionException rejected){
                showFailure("Hadith browsing could not start. Please try again.");
            }
        }
        private void showFailure(String message){
            loading=false;
            if(neighbors!=null){toast(message);return;}
            page.removeAllViews();
            caption(page,message);
        }
        private void updateNavigation(){
            boolean hasPrevious=neighbors!=null&&neighbors.previousId!=null;
            boolean hasNext=neighbors!=null&&neighbors.nextId!=null;
            previous.setEnabled(hasPrevious);
            previous.setAlpha(hasPrevious?1f:.36f);
            next.setEnabled(hasNext);
            next.setAlpha(hasNext?1f:.36f);
        }
        private void render(HadithDetailMeta detail){
            page.removeAllViews();
            HadithStore.Record record=detail.record;
            HadithStore.CollectionInfo info=store.collection(record.collectionId);
            screen.title.setText(info==null?"Hadith":info.nameEn);
            ArabicText source=hadithArabic(record.arabic,Math.max(22f,appearance.arabicSize*.88f));
            source.setLineSpacing(dp(MainActivity.this,appearance.spacing*.45f),.88f);
            source.setTextIsSelectable(true);
            page.addView(source,new LinearLayout.LayoutParams(-1,-2));
            gap(page,16);sectionDivider(page,0);gap(page,14);
            if(!detail.grades.isEmpty()){
                page.addView(label("GRADING"));
                for(String grade:detail.grades)caption(page,grade);
                gap(page,12);
            }
            if(!detail.references.isEmpty()){
                page.addView(label("REFERENCES"));
                for(String ref:detail.references)caption(page,ref);
                gap(page,12);
            }
            caption(page,"Source record: "+record.sourceRef+"\nPack: "+store.packId+" · "+store.contentVersion);
            screen.scroll.scrollTo(0,0);
            position.setText("Hadith "+record.number);
            neighbors=detail.neighbors;
            updateNavigation();
        }
    }
    private void openWebsite(Uri uri){hideKeyboard();try{startActivity(new Intent(Intent.ACTION_VIEW,uri));}catch(ActivityNotFoundException e){toast("Install a browser to open this link");}}
    private int ambientItems(){int count=0;for(Recall.State state:learning.states().values())if(state.active&&content.hasRecallTarget(state.target)){ContentStore.Word w=content.word(state.target);if(w==null||w.hasGloss(language))count++;}return count;}
    private void ambientCard(LinearLayout page){
        LinearLayout c=card(page,Surface.Kind.PANEL);
        c.addView(settingsRow("clock",app.ambientRunning?"Recall timer · "+AmbientSettings.minutes(this)+" min":"Recall timer · Off",this::ambientSettings));
    }
    private void ambientSettings(){
        LinearLayout page=sheet("Set timer");Dialog dialog=activeDialog;
        TextView status=text(this,app.ambientRunning?"Running · every "+AmbientSettings.minutes(this)+" min":"",13,MINT);
        status.setGravity(Gravity.CENTER);status.setVisibility(app.ambientRunning?View.VISIBLE:View.GONE);page.addView(status);if(app.ambientRunning)gap(page,10);

        EditText minutes=new EditText(this);minutes.setTextColor(INK);minutes.setHintTextColor(MUTED);minutes.setTextSize(22);
        minutes.setHint("Minutes");minutes.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);minutes.setFilters(new InputFilter[]{new InputFilter.LengthFilter(3)});
        minutes.setSingleLine(true);minutes.setText(""+AmbientSettings.minutes(this));minutes.setSelectAllOnFocus(true);
        minutes.setGravity(Gravity.CENTER);minutes.setBackground(new Surface(this,Surface.Kind.BUTTON,highContrast));pad(minutes,16,8);
        page.addView(minutes,new LinearLayout.LayoutParams(-1,dp(this,56)));gap(page,10);

        LinearLayout presets=row(this);
        for(int value:new int[]{3,5,10,15}){
            TextView choice=button(value+" min",()->minutes.setText(""+value));pad(choice,6,11);
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMarginEnd(dp(this,4));presets.addView(choice,p);
        }
        page.addView(presets);gap(page,14);

        Switch due=new Switch(this);due.setText("Due items only");due.setTextColor(INK);due.setChecked(AmbientSettings.dueOnly(this));due.setMinimumHeight(dp(this,48));page.addView(due);gap(page,12);

        page.addView(settingsRow("cards",ambientItems()+" saved items",this::chooseAmbientItems));gap(page,14);

        java.util.function.Consumer<Boolean> start=preview->{
            int value;try{value=Integer.parseInt(minutes.getText().toString());}catch(NumberFormatException e){value=0;}
            if(value<1||value>120){minutes.setError("Choose 1–120 minutes");return;}
            AmbientSettings.save(this,value,due.isChecked());
            if(ambientItems()==0){openOtherAppsAfterAmbientStart=false;chooseAmbientItems();return;}
            previewAmbient=preview;pendingAmbient=true;beginAmbient();
        };

        page.addView(primary(app.ambientRunning?"Update timer":"Start timer",()->{openOtherAppsAfterAmbientStart=false;start.accept(false);}));gap(page,9);
        page.addView(settingsRow("share","Open in other apps",()->{
            if(app.ambientRunning){dialog.dismiss();openOtherApps();}
            else{openOtherAppsAfterAmbientStart=true;start.accept(false);}
        }));gap(page,9);
        page.addView(actionRow("clock","Test (10 seconds)",()->{openOtherAppsAfterAmbientStart=true;start.accept(true);}));gap(page,9);

        if(app.ambientRunning){
            page.addView(actionRow("close","Stop timer",()->{openOtherAppsAfterAmbientStart=false;AmbientSettings.status(this,false,"Stopped");stopService(new Intent(this,AmbientRecallService.class));dialog.dismiss();ui.postDelayed(this::show,250);}));
        }
    }
    private void chooseAmbientItems(){chooseRecallItems(true);}
    private void chooseRecallItems(boolean timerFlow){
        LinearLayout page=sheet("Add recall items");
        Dialog dialog=activeDialog;
        if(!timerFlow)dialog.setOnDismissListener(d->{
            if(activeDialog!=dialog)return;
            activeDialog=null;
            if(tab==3&&!searching)show();
        });
        Runnable done=timerFlow?this::ambientSettings:dialog::dismiss;
        Ayah a=content.ayah(readingPosition==null?"Q:"+readerSurah+":"+readerStart:readingPosition.anchorId);if(a==null)return;
        page.addView(label(content.surah(a.surah).name+" · "+a.surah+":"+a.number));gap(page,10);
        page.addView(button("Add this ayah",()->{enroll(a.id,a.id);done.run();}));gap(page,12);
        Map<String,Recall.State> savedStates=learning.states();
        int count=0;for(ContentStore.Word word:content.words(a.id))if(word.hasGloss(language)){
            if(count++==8)break;LinearLayout row=Glass.row(this);pad(row,8,10);TextView ar=arabic(word.arabic,30);row.addView(ar,new LinearLayout.LayoutParams(0,-2,1));
            Recall.State memory=savedStates.get(word.id);String gloss=word.gloss(language);boolean remembered=memory!=null&&memory.active;
            LinearLayout definition=column(this);TextView meaning=text(this,gloss+(remembered?" ✓":"  +"),15,INK);definition.addView(meaning);caption(definition,word.glossAttribution(language));row.addView(definition,new LinearLayout.LayoutParams(0,-2,1));
            row.setContentDescription(word.arabic+". "+gloss+(remembered?". Remembered":". Add to memory"));
            row.setBackground(Glass.touch(this,Surface.Kind.BUTTON,highContrast));row.setFocusable(true);row.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);enroll(word.id,word.ayahId);meaning.setText(gloss+" ✓");row.setContentDescription(word.arabic+". "+gloss+". Remembered");});Glass.motion(row);
            page.addView(row);gap(page,8);
        }
        gap(page,10);page.addView(primary(timerFlow?"Back to timer":"Done",done));gap(page,8);
        page.addView(button("Open another ayah",()->{dialog.dismiss();tab=1;reading=false;show();}));
    }
    private void openOtherApps(){
        try{
            Intent home=new Intent(Intent.ACTION_MAIN);home.addCategory(Intent.CATEGORY_HOME);home.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(home);
        }catch(ActivityNotFoundException e){toast("Open another app from your Home screen");}
    }
    private void beginAmbient(){
        if(!pendingAmbient||isFinishing()||isDestroyed())return;
        if(!resumed){ambientResumePending=true;return;}
        if(!Settings.canDrawOverlays(this)){
            Intent permission=new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,Uri.parse("package:"+getPackageName()));
            try{startActivityForResult(permission,OVERLAY_PERMISSION);}catch(ActivityNotFoundException e){pendingAmbient=false;openOtherAppsAfterAmbientStart=false;toast("Overlay permission settings are not available on this phone");}return;
        }
        if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED&&!AmbientSettings.askedNotifications(this)){
            AmbientSettings.notificationsAsked(this);requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},NOTIFICATIONS);return;
        }
        if(learning==null){app.ready(this::beginAmbient);return;}
        pendingAmbient=false;
        if(ambientItems()==0){openOtherAppsAfterAmbientStart=false;chooseAmbientItems();return;}
        boolean leave=openOtherAppsAfterAmbientStart;openOtherAppsAfterAmbientStart=false;
        try{
            startForegroundService(new Intent(this,AmbientRecallService.class).putExtra(AmbientRecallService.PREVIEW,previewAmbient));
            if(activeDialog!=null)activeDialog.dismiss();
            if(leave)ui.postDelayed(this::openOtherApps,220);else ui.postDelayed(this::show,250);
        }catch(RuntimeException e){
            openOtherAppsAfterAmbientStart=false;AmbientSettings.status(this,false,"Start failed");toast("Timer could not start. Try again.");
        }
    }
    @Override public void onRequestPermissionsResult(int request,String[] permissions,int[] results){super.onRequestPermissionsResult(request,permissions,results);if(request==NOTIFICATIONS)beginAmbient();}
    private void library(){
        mainTabHeading("Quran");LinearLayout page=scrollBody();pad(page,16,4);
        LinearLayout filterBox=row(this);pad(filterBox,12,0);filterBox.setGravity(Gravity.CENTER_VERTICAL);filterBox.setBackground(new Surface(this,Surface.Kind.PANEL,highContrast));
        Glass.Icon filterIcon=new Glass.Icon(this,"search");filterIcon.color=MUTED;filterIcon.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);filterBox.addView(filterIcon,new LinearLayout.LayoutParams(dp(this,22),dp(this,22)));
        EditText filter=new EditText(this);filter.setSingleLine(true);filter.setTextColor(INK);filter.setHintTextColor(MUTED);filter.setHint("Surah name or exact number");filter.setTextSize(15);filter.setContentDescription("Find a Surah by name or exact number");pad(filter,10,0);filter.setBackgroundColor(Color.TRANSPARENT);filterBox.addView(filter,new LinearLayout.LayoutParams(0,dp(this,52),1));
        View clearFilter=iconButton("close","Clear Surah search",()->filter.setText(""));clearFilter.setBackground(Glass.touch(this,Surface.Kind.PANEL,highContrast));clearFilter.setVisibility(View.GONE);filterBox.addView(clearFilter,new LinearLayout.LayoutParams(dp(this,48),dp(this,48)));
        page.addView(filterBox,new LinearLayout.LayoutParams(-1,dp(this,52)));gap(page,10);
        LinearLayout list=column(this);page.addView(list);
        Runnable fill=()->fillLibrarySurahs(list,Arabic.tolerant(filter.getText().toString()));
        final Runnable[] pendingFilter={null};
        filter.addTextChangedListener(watcher(()->{
            boolean hasQuery=filter.length()>0;
            if(clearFilter.getVisibility()!=(hasQuery?View.VISIBLE:View.GONE)){clearFilter.setVisibility(hasQuery?View.VISIBLE:View.GONE);if(hasQuery)Glass.reveal(clearFilter);}
            if(pendingFilter[0]!=null)ui.removeCallbacks(pendingFilter[0]);
            pendingFilter[0]=()->{
                pendingFilter[0]=null;
                if(filter.isAttachedToWindow())fill.run();
            };
            ui.postDelayed(pendingFilter[0],100);
        }));
        fill.run();
    }
    private boolean surahMatchesQuery(ContentStore.Surah surah,String query){
        if(query==null||query.isEmpty())return true;
        if(query.matches("\\d{1,3}"))return surah.id==Integer.parseInt(query);
        return Arabic.tolerant(surah.name+" "+surah.arabic+" "+surah.meaning+" "+surah.id).contains(query);
    }
    private void fillLibrarySurahs(LinearLayout list,String query){
        int generation=++libraryListGeneration;list.removeAllViews();
        if(!query.isEmpty()){
            boolean any=false;
            for(int id=1;id<=114;id++){
                if(surahMatchesQuery(content.surah(id),query)){any=true;break;}
            }
            if(!any){caption(list,"No Surah matches this name or number.");return;}
        }
        appendLibrarySurahs(list,query,1,generation);
    }
    private void appendLibrarySurahs(LinearLayout list,String query,int start,int generation){
        if(isDestroyed()||generation!=libraryListGeneration||start>1&&!list.isAttachedToWindow())return;
        int end=Math.min(114,start+17);
        for(int id=start;id<=end;id++){
            ContentStore.Surah s=content.surah(id);
            if(!surahMatchesQuery(s,query))continue;
            LinearLayout row=Glass.row(this);pad(row,12,8);row.setGravity(Gravity.CENTER_VERTICAL);
            row.setMinimumHeight(dp(this,64));row.setBackground(Glass.touch(this,Surface.Kind.PANEL,highContrast));
            int numberFill=Appearance.mix(appearance.effectiveSurface(),appearance.accent,.09f);
            TextView number=text(this,String.format(Locale.ROOT,"%02d",s.id),12,Appearance.readable(appearance.accent,numberFill));
            number.setGravity(Gravity.CENTER);
            number.setBackground(Glass.roundedTouch(this,numberFill,Color.TRANSPARENT,8));
            LinearLayout.LayoutParams numberSize=new LinearLayout.LayoutParams(dp(this,34),dp(this,34));
            numberSize.setMarginEnd(dp(this,10));row.addView(number,numberSize);
            LinearLayout names=column(this);
            names.addView(text(this,s.name,16,INK));
            names.addView(text(this,s.count+" ayahs · "+s.meaning,12,MUTED));
            row.addView(names,new LinearLayout.LayoutParams(0,-2,1));
            TextView ar=arabic(s.arabic,22);ar.setMaxWidth(dp(this,106));
            ar.setLineSpacing(0,.86f);
            LinearLayout.LayoutParams arSize=new LinearLayout.LayoutParams(-2,-2);
            arSize.setMarginStart(dp(this,8));arSize.setMarginEnd(dp(this,8));row.addView(ar,arSize);
            Glass.Icon next=new Glass.Icon(this,"next");next.color=MUTED;
            row.addView(next,new LinearLayout.LayoutParams(dp(this,20),dp(this,20)));
            row.setContentDescription(s.name+", "+s.count+" ayahs");row.setTooltipText("Open "+s.name);row.setFocusable(true);
            row.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);open(s.id,1);});Glass.motion(row);
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(this,10);list.addView(row,lp);
        }
        if(end<114)list.postOnAnimation(()->appendLibrarySurahs(list,query,end+1,generation));
    }
    private static int readerPageStart(int ayah){return ((Math.max(1,ayah)-1)/8)*8+1;}
    private void open(int surah,int ayah){
        readerScroll=null;readerVerses.clear();readerSurah=Math.max(1,Math.min(114,surah));
        int target=Math.max(1,Math.min(content.surah(readerSurah).count,ayah));readerStart=readerPageStart(target);
        reading=true;tab=1;String pageId="Q:"+readerSurah+":"+readerStart,anchorId="Q:"+readerSurah+":"+target;
        readingPosition=new ReadingPosition(pageId,anchorId,0,0,target==readerStart);hideKeyboard();show();
    }
    private boolean moveReaderPage(int direction){
        if(direction<0){
            if(readerStart>1){readerRevealDirection=-1;open(readerSurah,Math.max(1,readerStart-8));return true;}
            if(readerSurah>1){int previous=readerSurah-1;readerRevealDirection=-1;open(previous,readerPageStart(content.surah(previous).count));return true;}
            return false;
        }
        ContentStore.Surah current=content.surah(readerSurah);
        if(readerStart+8<=current.count){readerRevealDirection=1;open(readerSurah,readerStart+8);return true;}
        if(readerSurah<114){readerRevealDirection=1;open(readerSurah+1,1);return true;}
        return false;
    }
    private void enableReaderSwipe(){
        final int minimumFling=ViewConfiguration.get(this).getScaledMinimumFlingVelocity();
        GestureDetector detector=new GestureDetector(this,new GestureDetector.SimpleOnGestureListener(){
            @Override public boolean onDown(MotionEvent event){return true;}
            @Override public boolean onFling(MotionEvent start,MotionEvent end,float velocityX,float velocityY){
                if(start==null||end==null)return false;
                float dx=end.getX()-start.getX(),dy=end.getY()-start.getY(),horizontal=Math.abs(dx);
                if(horizontal<dp(MainActivity.this,72)||horizontal<Math.abs(dy)*1.35f||Math.abs(velocityX)<minimumFling)return false;
                int direction=dx<0?1:-1;hidePeek();ui.post(()->moveReaderPage(direction));return true;
            }
        });
        ((GestureScrollView)readerScroll).observe(detector);
    }
    private void cancelReaderPrefetch(){
        readerPrefetchGeneration.incrementAndGet();
        Future<?> task=readerPrefetchTask;readerPrefetchTask=null;if(task!=null)task.cancel(true);
    }
    private void prefetchReaderNeighbors(){
        final int generation=readerPrefetchGeneration.incrementAndGet();
        Future<?> previous=readerPrefetchTask;if(previous!=null)previous.cancel(true);
        final int surah=readerSurah,start=readerStart;final String edition=translationId;
        readerPrefetchTask=app.readerWorker.submit(()->{
            LinkedHashSet<String> targets=new LinkedHashSet<>();ContentStore.Surah current=content.surah(surah);
            if(start+8<=current.count)targets.add(surah+":"+(start+8));
            else if(surah<114)targets.add((surah+1)+":1");
            if(start>1)targets.add(surah+":"+Math.max(1,start-8));
            else if(surah>1){int prior=surah-1;targets.add(prior+":"+readerPageStart(content.surah(prior).count));}
            for(String target:targets){
                if(Thread.currentThread().isInterrupted()||readerPrefetchGeneration.get()!=generation)return;
                String[] p=target.split(":");int s=Integer.parseInt(p[0]),a=Integer.parseInt(p[1]);
                List<Ayah> page=content.page(s,a,8);content.words(page);
                if(app.translations!=null){
                    List<String> ids=new ArrayList<>();for(Ayah ayah:page)ids.add(ayah.id);
                    app.translations.get(edition,ids);
                }
            }
        });
    }
    private boolean useFatihaHindi(){
        return (EasyHindiStore.ID.equals(translationId)&&app.translations!=null&&app.translations.easyHindi.covers(readerSurah)
                &&!app.translations.easyHindi.clauses(readerSurah,readerStart).isEmpty())
            || (readerSurah==1&&fatihaEasyHindi&&"hindi_omari".equals(translationId));
    }
    private String readerTranslationLabel(){
        if(useFatihaHindi())return "आसान हिंदी";
        TranslationStore.Edition edition=app.translations==null?null:app.translations.edition(translationId);
        return edition==null?"Translation":languageName(edition.language);
    }
    private void readerControls(boolean linkedFatiha) {
        LinearLayout controls=column(this);
        pad(controls,16,0);
        LinearLayout tools=row(this);
        tools.setGravity(Gravity.CENTER_VERTICAL);
        boolean inlineEdition=linkedFatiha&&getResources().getConfiguration().screenWidthDp>=360
            &&getResources().getConfiguration().fontScale<=1.25f;
        readerListenButton=(FrameLayout)primaryIconButton("play","Listen from ayah "+readerStart,()->{
            Ayah target=readerListenTarget();
            if(target!=null)toggleReaderPlayback(target);
        });
        wordAudioReaderButton=(FrameLayout)iconButton("download",wordAudioReaderLabel(readerSurah),()->audioSurahPrompt(readerSurah));
        addReaderTool(tools,readerListenButton,true,inlineEdition);
        addReaderTool(tools,wordAudioReaderButton,false,inlineEdition);
        addReaderTool(tools,(FrameLayout)iconButton("text","Reading style",this::appearanceStudio),false,inlineEdition);
        addReaderTool(tools,(FrameLayout)iconButton("focus","Focus reading",()->{quietReader=true;show();}),false,inlineEdition);
        controls.addView(tools,new LinearLayout.LayoutParams(-1,-2));
        if(linkedFatiha){
            TextView edition=button("आसान हिंदी  ⌄",this::translationSettings);
            edition.setContentDescription("Translation · आसान हिंदी");
            edition.setBackground(Glass.roundedTouch(this,appearance.buttonSurface(),readerToolBorder(),Math.min(appearance.corners,12)));
            if(inlineEdition){
                pad(edition,8,0);edition.setSingleLine(true);edition.setEllipsize(TextUtils.TruncateAt.END);
                LinearLayout.LayoutParams size=new LinearLayout.LayoutParams(0,dp(this,48),1);
                size.setMarginStart(dp(this,8));tools.addView(edition,size);
            }else{
                LinearLayout.LayoutParams size=new LinearLayout.LayoutParams(-2,-2);
                size.topMargin=dp(this,8);controls.addView(edition,size);
            }
        }
        body.addView(controls,new LinearLayout.LayoutParams(-1,-2));
        updateWordAudioReaderButton(wordAudioReaderButton,wordAudioReaderLabel(readerSurah));
        verifyWordAudioReaderState(readerSurah,wordAudioReaderButton);
    }
    private int readerToolBorder() {
        return appearance.isIvoryPaper() ? 0xffceba98 : Appearance.mix(appearance.buttonSurface(),appearance.accent,.28f);
    }
    private void addReaderTool(LinearLayout tools,FrameLayout button,boolean primary,boolean compact) {
        int fill=primary?Appearance.readable(appearance.accent,appearance.background):appearance.buttonSurface();
        button.setBackground(Glass.roundedTouch(this,fill,primary?Color.TRANSPARENT:readerToolBorder(),Math.min(appearance.corners,14)));
        Glass.Icon icon=(Glass.Icon)button.getChildAt(0);
        icon.color=primary?Appearance.readable(appearance.background,fill):appearance.buttonInk();
        LinearLayout.LayoutParams size=compact
            ?new LinearLayout.LayoutParams(dp(this,48),dp(this,48))
            :new LinearLayout.LayoutParams(0,dp(this,48),1);
        if(tools.getChildCount()>0)size.setMarginStart(dp(this,8));
        tools.addView(button,size);
    }
    private void stylePaperIcon(View button) {
        if(appearance.isIvoryPaper())button.setBackground(Glass.roundedTouch(this,Color.TRANSPARENT,Color.TRANSPARENT,Math.min(appearance.corners,12)));
    }
    private void reader(){
        ContentStore.Surah s=content.surah(readerSurah);
        boolean linkedFatiha=useFatihaHindi();
        if(linkedFatiha){
            fatihaAlignment=EasyHindiStore.ID.equals(translationId)?app.translations.easyHindi.surah(readerSurah):ReadingAlignment.loadFatiha(this);
        }
        if(quietReader){
            LinearLayout focusHeader=column(this);pad(focusHeader,4,0);
            focusHeader.addView(label("FOCUS READING"));
            TextView focusLocation=text(this,s.name+" · Ayahs "+readerStart+"–"+Math.min(s.count,readerStart+7),13,MUTED);
            focusLocation.setSingleLine(true);focusLocation.setEllipsize(TextUtils.TruncateAt.END);focusHeader.addView(focusLocation);
            header.addView(focusHeader,new LinearLayout.LayoutParams(0,-2,1));
            header.addView(iconButton("close","Exit focus reading",()->{quietReader=false;show();}));
        }else{
            header.setGravity(Gravity.CENTER_VERTICAL);
            pad(header,16,8);
            View back=iconButton("back","Surah list",()->{reading=false;show();});
            stylePaperIcon(back);
            header.addView(back);
            LinearLayout titles=column(this);pad(titles,8,0);
            if(linkedFatiha){
                TextView location=text(this,readerSurah==1?"अल-फ़ातिहा":s.name,23,INK);
                location.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
                location.setSingleLine(true);location.setEllipsize(TextUtils.TruncateAt.END);
                titles.addView(location);
                titles.addView(text(this,s.count+" आयतें",13,MUTED));
            }else{
                titles.addView(label("QURAN · OFFLINE"));
                TextView location=text(this,s.name+" · Ayahs "+readerStart+"–"+Math.min(s.count,readerStart+7),20,INK);
                location.setSingleLine(true);location.setEllipsize(TextUtils.TruncateAt.END);
                location.setContentDescription(s.name+", ayahs "+readerStart+" to "+Math.min(s.count,readerStart+7));
                titles.addView(location);
            }
            header.addView(titles,new LinearLayout.LayoutParams(0,-2,1));
            View search=iconButton("search","Search Quran",this::searchScreen);
            stylePaperIcon(search);
            header.addView(search);
            readerControls(linkedFatiha);
        }
        LinearLayout page=scrollBody();pad(page,16,8);readerScroll=(ScrollView)page.getParent();renderedPage="Q:"+readerSurah+":"+readerStart;
        readerScroll.setOnScrollChangeListener((View v,int x,int y,int oldX,int oldY)->{if(y!=oldY)hidePeek();});
        enableReaderSwipe();
        if(!linkedFatiha||quietReader){
            LinearLayout surahHeading=row(this);surahHeading.setGravity(Gravity.CENTER_VERTICAL);pad(surahHeading,3,0);
            TextView name=arabic(s.arabic,31);
            name.setIncludeFontPadding(false);
            name.setLineSpacing(0,1f);
            if(quietReader){
                surahHeading.addView(name,new LinearLayout.LayoutParams(-1,-2));
            }else{
                String translationLabel=readerTranslationLabel();
                TextView edition=button(translationLabel,this::translationSettings);
                edition.setContentDescription("Translation · "+translationLabel);
                surahHeading.addView(edition,new LinearLayout.LayoutParams(-2,-2));
                name.setGravity(Gravity.START);
                surahHeading.addView(name,new LinearLayout.LayoutParams(0,-2,1));
            }
            page.addView(surahHeading);
            if(!quietReader){TextView interaction=text(this,"Tap a word for meaning · Tap a card or ⋯ for ayah tools · Swipe sideways to turn pages",12,MUTED);
                interaction.setGravity(Gravity.CENTER);page.addView(interaction);
            }
            gap(page,10);
        }
        String reciter=RecitationDownloads.valid(getSharedPreferences("recitation",0).getString("reciter",RecitationDownloads.IDS[0]));
        int recitationOfflineState=app.recitationDownloads.markedCompleteState(reciter,readerSurah,s.count);
        boolean recitationOffline=recitationOfflineState>0;
        List<Ayah> ayahs=content.page(readerSurah,readerStart,8);
        List<ReadingAlignment.Clause> opening=linkedFatiha&&readerStart==1&&readerSurah!=1&&readerSurah!=9
            ?app.translations.easyHindi.clauses(1,1):Collections.emptyList();
        List<FrameLayout> recitationPlayButtons=new ArrayList<>();
        Map<String,List<ContentStore.Word>> pageWords=content.words(ayahs);
        List<String> pageIds=new ArrayList<>();for(Ayah a:ayahs)pageIds.add(a.id);
        Map<String,TranslationStore.Entry> pageTranslations=app.translations==null?Collections.emptyMap():app.translations.get(translationId,pageIds);
        Set<String> pageBookmarks=learning.bookmarks(pageIds);
        List<String> pageWordIds=new ArrayList<>();
        for(List<ContentStore.Word> words:pageWords.values())for(ContentStore.Word word:words)pageWordIds.add(word.id);
        Map<String,Recall.State> learningStates=learning.states(pageWordIds);long recallNow=System.currentTimeMillis();
        for(Ayah a:ayahs){
            LinearLayout panel=card(page,Surface.Kind.MUSHAF);panel.setBackground(Glass.touch(this,Surface.Kind.MUSHAF,highContrast));Glass.cardMotion(panel);
            pad(panel,16,linkedFatiha?8:12);
            LinearLayout.LayoutParams cardSize=(LinearLayout.LayoutParams)panel.getLayoutParams();
            cardSize.bottomMargin=dp(this,12);panel.setLayoutParams(cardSize);
            View.OnLongClickListener ayahLongPress=v->{v.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);ayahActions(a);return true;};
            panel.setLongClickable(true);panel.setOnLongClickListener(ayahLongPress);
            panel.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);ayahActions(a);});panel.setTooltipText("Ayah actions");
            LinearLayout bar=row(this);bar.setGravity(Gravity.CENTER_VERTICAL);
            int referenceInk=appearance.isIvoryPaper()?Appearance.readable(0xff805921,appearance.effectiveSurface()):GOLD;
            TextView reference=text(this,String.format(Locale.ROOT,"%d:%d",a.surah,a.number),14,referenceInk);
            reference.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
            reference.setContentDescription("Ayah "+a.surah+":"+a.number);
            bar.addView(reference,new LinearLayout.LayoutParams(0,-2,1));
            FrameLayout play=(FrameLayout)primaryIconButton("play","Listen to ayah "+a.number+(recitationOffline?" · Surah downloaded":""),()->toggleReaderPlayback(a));
            setReaderOfflineBadge(play,recitationOffline);readerPlayButtons.put(a.id,play);recitationPlayButtons.add(play);
            LinearLayout.LayoutParams playSize=new LinearLayout.LayoutParams(dp(this,52),dp(this,52));playSize.setMarginEnd(dp(this,6));
            if(linkedFatiha){playSize.width=playSize.height=dp(this,48);playSize.setMarginEnd(0);stylePaperIcon(play);}
            bar.addView(play,playSize);
            FrameLayout bookmark=(FrameLayout)iconButton("bookmark","Save ayah",()->{});
            Glass.Icon bookmarkIcon=(Glass.Icon)bookmark.getChildAt(0);updateBookmarkButton(bookmark,bookmarkIcon,pageBookmarks.contains(a.id));readerBookmarkButtons.put(a.id,bookmark);
            bookmark.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);boolean saved=learning.toggleBookmark(a.id);updateReaderBookmarkUi(a.id,saved);toast(saved?"Ayah saved":"Bookmark removed");});
            View menu=iconButton("more","Ayah "+a.number+": study, bookmark, meaning, recall and share",()->ayahActions(a));
            if(linkedFatiha){stylePaperIcon(bookmark);stylePaperIcon(menu);}
            bar.addView(bookmark);
            bar.addView(menu,new LinearLayout.LayoutParams(dp(this,48),dp(this,48)));
            panel.addView(bar);gap(panel,linkedFatiha?2:5);
            List<ContentStore.Word> words=pageWords.getOrDefault(a.id,Collections.emptyList());
            QuranText verse=new QuranText(this,arabicFont,a,words,arabicSize,this::tapWord);verse.setReliefEnabled(!highContrast);verse.setLineSpacing(dp(this,appearance.spacing),1.08f);
            verse.setLongClickable(true);verse.setOnLongClickListener(ayahLongPress);readerVerses.put(a.id,verse);panel.addView(verse,new LinearLayout.LayoutParams(-1,-2));
            LinkedAyahTranslation aligned=linkedFatiha?LinkedAyahTranslation.create(this,verse,words,
                fatihaAlignment.verse(a.number),a.number==1?opening:Collections.emptyList(),
                appearance,highContrast,this::selectLinkedWord,this::linkedWordDetails):null;
            if(aligned!=null){
                panel.setOnClickListener(v->{
                    if(activeLinkedTranslation!=null&&activeLinkedTranslation.hasSelection()){hidePeek();return;}
                    v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);ayahActions(a);
                });
                View divider=new View(this);
                divider.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
                int dividerInk=appearance.isIvoryPaper()?0xffad8957:appearance.accent;
                divider.setBackgroundColor(Appearance.mix(appearance.effectiveSurface(),dividerInk,.46f));
                LinearLayout.LayoutParams rule=new LinearLayout.LayoutParams(-1,dp(this,1));
                rule.topMargin=dp(this,3);rule.bottomMargin=dp(this,9);panel.addView(divider,rule);
                panel.addView(aligned,new LinearLayout.LayoutParams(-1,-2));
            }else renderTranslation(panel,pageTranslations.get(a.id));
            for(ContentStore.Word w:words){Recall.State memory=learningStates.get(w.id);if(memory!=null&&memory.active&&memory.reviews>0&&memory.due<=recallNow){
                gap(panel,12);TextView recall=button("Review due word",()->review(w.id));panel.addView(recall);break;
            }}
        }
        refreshReaderPlaybackUi();
        if(recitationOfflineState<0)verifyReaderRecitationState(reciter,readerSurah,s.count,renderedPage,ayahs,recitationPlayButtons);
        LinearLayout pager=row(this);
        boolean hasPrevious=readerStart>1||readerSurah>1,hasNext=readerStart+8<=s.count||readerSurah<114;
        View previous=iconButton("back",hasPrevious?"Previous Quran page":"Start of Quran",()->moveReaderPage(-1));
        previous.setEnabled(hasPrevious);previous.setAlpha(hasPrevious?1f:.42f);
        pager.addView(previous,new LinearLayout.LayoutParams(dp(this,52),dp(this,52)));
        TextView counter=text(this,"Ayahs "+readerStart+"–"+Math.min(s.count,readerStart+7)+" of "+s.count,12,MUTED);counter.setGravity(Gravity.CENTER);counter.setContentDescription("Ayahs "+readerStart+" to "+Math.min(s.count,readerStart+7)+" of "+s.count+" · Swipe horizontally to change page");counter.setTooltipText("Swipe left or right to change page");pager.addView(counter,new LinearLayout.LayoutParams(0,-2,1));
        View next=iconButton("next",hasNext?"Next Quran page":"End of Quran",()->moveReaderPage(1));
        next.setEnabled(hasNext);next.setAlpha(hasNext?1f:.42f);
        pager.addView(next,new LinearLayout.LayoutParams(dp(this,52),dp(this,52)));page.addView(pager);gap(page,12);
        if(!quietReader){
            page.addView(settingsRow("clock","Recall companion · Timer",this::ambientSettings));gap(page,12);
            TextView source=text(this,"Tanzil Project · Uthmani 1.1",11,MUTED);source.setGravity(Gravity.CENTER);source.setMinimumHeight(dp(this,48));source.setFocusable(true);source.setContentDescription("Quran source · Tanzil Project · Uthmani 1.1 · Open source details");source.setTooltipText("Open source details");source.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);sources();});Glass.motion(source);page.addView(source);gap(page,12);
        }
        if(quietReader)bottom.setVisibility(View.GONE);
        restoreReaderPosition();prefetchReaderNeighbors();
    }

    private LinearLayout recitationMiniPlayer(){
        LinearLayout bar=row(this);pad(bar,8,6);bar.setBackground(new Surface(this,Surface.Kind.PANEL,highContrast));
        recitationBannerPrevious=iconButton("skip-previous","Previous ayah",()->{
            if(app!=null&&app.recitationActive)RecitationService.command(this,RecitationService.PREVIOUS,app.recitationSurah,app.recitationAyah);
        });
        bar.addView(recitationBannerPrevious,new LinearLayout.LayoutParams(dp(this,48),dp(this,48)));

        LinearLayout info=column(this);pad(info,10,4);info.setMinimumHeight(dp(this,48));info.setGravity(Gravity.CENTER_VERTICAL);info.setFocusable(true);info.setClickable(true);info.setBackground(Glass.touch(this,Surface.Kind.BUTTON,highContrast));
        recitationBannerEyebrow=text(this,"",10,MUTED);recitationBannerEyebrow.setLetterSpacing(.06f);info.addView(recitationBannerEyebrow);
        recitationBannerLabel=text(this,"",13,INK);recitationBannerLabel.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        recitationBannerLabel.setSingleLine(true);recitationBannerLabel.setEllipsize(TextUtils.TruncateAt.END);info.addView(recitationBannerLabel);
        recitationBannerInfo=info;info.setContentDescription("Open recitation controls");info.setTooltipText("Open recitation controls");
        info.setOnClickListener(v->{
            if(app==null||content==null)return;
            Ayah current=content.ayah("Q:"+app.recitationSurah+":"+app.recitationAyah);
            if(current!=null){v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);audioControls(current);}
        });
        Glass.motion(info);LinearLayout.LayoutParams infoSize=new LinearLayout.LayoutParams(0,-2,1);infoSize.setMarginStart(dp(this,4));infoSize.setMarginEnd(dp(this,4));bar.addView(info,infoSize);

        recitationBannerToggle=(FrameLayout)primaryIconButton("pause","Pause recitation",()->{
            if(app!=null&&app.recitationActive)RecitationService.command(this,RecitationService.PAUSE,app.recitationSurah,app.recitationAyah);
        });
        LinearLayout.LayoutParams toggleSize=new LinearLayout.LayoutParams(dp(this,52),dp(this,52));toggleSize.setMarginStart(dp(this,4));toggleSize.setMarginEnd(dp(this,4));bar.addView(recitationBannerToggle,toggleSize);

        recitationBannerNext=iconButton("skip-next","Next ayah",()->{
            if(app!=null&&app.recitationActive)RecitationService.command(this,RecitationService.NEXT,app.recitationSurah,app.recitationAyah);
        });
        bar.addView(recitationBannerNext,new LinearLayout.LayoutParams(dp(this,48),dp(this,48)));
        bar.setVisibility(View.GONE);return bar;
    }
    private Glass.PlaybackState recitationState(boolean active){
        if(!active)return Glass.PlaybackState.IDLE;
        if(app.recitationPaused)return Glass.PlaybackState.PAUSED;
        return app.recitationBuffering?Glass.PlaybackState.LOADING:Glass.PlaybackState.PLAYING;
    }
    private void refreshRecitation(){
        if(isDestroyed()||app==null)return;
        if(recitationBanner!=null){
            boolean active=app.recitationActive;
            Glass.PlaybackState state=recitationState(active);
            Glass.playbackOutline(recitationBanner,state,false,true);
            boolean wasVisible=recitationBanner.getVisibility()==View.VISIBLE;
            if(active){
                if(!wasVisible){recitationBanner.setVisibility(View.VISIBLE);Glass.reveal(recitationBanner);}
                boolean paused=state==Glass.PlaybackState.PAUSED;
                int surah=Math.max(1,Math.min(114,app.recitationSurah));
                String address=surah+":"+app.recitationAyah;
                String surahName=content==null?"Surah "+surah:content.surah(surah).name;
                if(recitationBannerEyebrow!=null)recitationBannerEyebrow.setText(state.label.toUpperCase(Locale.ROOT)+" · "+address);
                if(recitationBannerLabel!=null)recitationBannerLabel.setText(surahName);
                if(recitationBannerInfo!=null){String infoDescription=state.label+". Open recitation controls. "+app.recitationLabel;recitationBannerInfo.setContentDescription(infoDescription);recitationBannerInfo.setTooltipText(infoDescription);}
                if(recitationBannerToggle!=null&&recitationBannerToggle.getChildCount()>0&&recitationBannerToggle.getChildAt(0) instanceof Glass.Icon){
                    ((Glass.Icon)recitationBannerToggle.getChildAt(0)).setType(paused?"play":"pause");
                    String toggleDescription=paused?"Resume recitation":"Pause recitation";
                    recitationBannerToggle.setContentDescription(toggleDescription);recitationBannerToggle.setTooltipText(toggleDescription);
                    recitationBannerToggle.setSelected(!paused);
                    if(Build.VERSION.SDK_INT>=30)recitationBannerToggle.setStateDescription(state.label);
                }
                int ayahCount=content==null?1:content.surah(surah).count;
                boolean canPrevious=surah>1||app.recitationAyah>1;
                boolean canNext=surah<114||app.recitationAyah<ayahCount;
                if(recitationBannerPrevious!=null){
                    String previousDescription=canPrevious?"Previous ayah":"Start of Quran";
                    recitationBannerPrevious.setEnabled(canPrevious);recitationBannerPrevious.setAlpha(canPrevious?1f:.42f);
                    recitationBannerPrevious.setContentDescription(previousDescription);recitationBannerPrevious.setTooltipText(previousDescription);
                }
                if(recitationBannerNext!=null){
                    String nextDescription=canNext?"Next ayah":"End of Quran";
                    recitationBannerNext.setEnabled(canNext);recitationBannerNext.setAlpha(canNext?1f:.42f);
                    recitationBannerNext.setContentDescription(nextDescription);recitationBannerNext.setTooltipText(nextDescription);
                }
            }else if(wasVisible){
                Glass.dismiss(recitationBanner,()->{
                    if(app==null||!app.recitationActive)recitationBanner.setVisibility(View.GONE);
                });
            }
        }
        refreshReaderPlaybackUi();
        refreshAyahActionPlaybackUi();
        refreshRecitationControlsUi();
    }
    private void toggleReaderPlayback(Ayah a){
        if(a==null||app==null)return;
        if(app.recitationActive&&app.recitationSurah==a.surah&&app.recitationAyah==a.number){
            RecitationService.command(this,RecitationService.PAUSE,a.surah,a.number);
            return;
        }
        playAyah(a);
    }
    private Ayah readerListenTarget(){
        if(content==null)return null;
        int last=Math.min(content.surah(readerSurah).count,readerStart+7);
        if(app!=null&&app.recitationActive&&app.recitationSurah==readerSurah&&app.recitationAyah>=readerStart&&app.recitationAyah<=last){
            Ayah current=content.ayah("Q:"+readerSurah+":"+app.recitationAyah);
            if(current!=null)return current;
        }
        return content.ayah("Q:"+readerSurah+":"+readerStart);
    }
    private void refreshReaderListenUi(){
        FrameLayout button=readerListenButton;
        if(button==null||!button.isAttachedToWindow()||app==null||content==null)return;
        int last=Math.min(content.surah(readerSurah).count,readerStart+7);
        boolean currentPage=app.recitationActive&&app.recitationSurah==readerSurah&&app.recitationAyah>=readerStart&&app.recitationAyah<=last;
        boolean paused=currentPage&&app.recitationPaused;
        String description=currentPage?(paused?"Resume ayah "+app.recitationAyah:"Pause ayah "+app.recitationAyah):"Listen from ayah "+readerStart;
        button.setContentDescription(description);
        button.setTooltipText(description);
        button.setSelected(currentPage&&!paused);
        Glass.Icon icon=(Glass.Icon)button.getChildAt(0);
        icon.setType(currentPage&&!paused?"pause":"play");
    }
    private void refreshAyahActionPlaybackUi(){
        LinearLayout action=ayahActionListen;String id=ayahActionListenId;Dialog dialog=ayahActionDialog;
        if(action==null||id==null||dialog==null||!dialog.isShowing()||!action.isAttachedToWindow()||app==null||content==null)return;
        Ayah a=content.ayah(id);if(a==null)return;
        boolean active=app.recitationActive&&app.recitationSurah==a.surah&&app.recitationAyah==a.number;
        boolean paused=active&&app.recitationPaused;
        String title=active?(paused?"Resume":"Pause"):"Listen";
        String description=(active?(paused?"Resume ayah ":"Pause ayah "):"Listen to ayah ")+a.number;
        action.setSelected(active&&!paused);action.setContentDescription(description);action.setTooltipText(description);
        if(action.getChildCount()>0&&action.getChildAt(0) instanceof Glass.Icon){
            Glass.Icon icon=(Glass.Icon)action.getChildAt(0);icon.setType(active&&!paused?"pause":"play");
        }
        if(action.getChildCount()>1&&action.getChildAt(1) instanceof TextView)((TextView)action.getChildAt(1)).setText(title);
    }
    private void refreshRecitationControlsUi(){
        Dialog dialog=recitationControlsDialog;LinearLayout transport=recitationControlsTransport;TextView status=recitationControlsStatus;
        if(dialog==null||transport==null||status==null||!dialog.isShowing()||app==null||content==null)return;
        boolean active=app.recitationActive;
        if(!active){
            Glass.playbackOutline(recitationControlsToggle,Glass.PlaybackState.IDLE,true,true);
            status.setVisibility(View.GONE);transport.setVisibility(View.GONE);return;
        }
        boolean reveal=transport.getVisibility()!=View.VISIBLE;
        status.setVisibility(View.VISIBLE);transport.setVisibility(View.VISIBLE);
        int surah=Math.max(1,Math.min(114,app.recitationSurah));
        int ayah=Math.max(1,Math.min(content.surah(surah).count,app.recitationAyah));
        Glass.PlaybackState state=recitationState(active);
        boolean paused=state==Glass.PlaybackState.PAUSED;
        String location=surah+":"+ayah+" · "+content.surah(surah).name;
        status.setText(state.label+" · "+location);status.setContentDescription(state.label+". "+location);
        boolean canPrevious=surah>1||ayah>1,canNext=surah<114||ayah<content.surah(surah).count;
        if(recitationControlsPrevious!=null){
            String description=canPrevious?"Previous ayah":"Start of Quran";
            recitationControlsPrevious.setEnabled(canPrevious);recitationControlsPrevious.setAlpha(canPrevious?1f:.42f);
            recitationControlsPrevious.setContentDescription(description);recitationControlsPrevious.setTooltipText(description);
        }
        if(recitationControlsToggle!=null&&recitationControlsToggle.getChildCount()>0&&recitationControlsToggle.getChildAt(0) instanceof Glass.Icon){
            Glass.Icon icon=(Glass.Icon)recitationControlsToggle.getChildAt(0);icon.setType(paused?"play":"pause");
            String description=paused?"Resume recitation":"Pause recitation";
            recitationControlsToggle.setContentDescription(description);recitationControlsToggle.setTooltipText(description);recitationControlsToggle.setSelected(!paused);
            Glass.playbackOutline(recitationControlsToggle,state,true,true);
        }
        if(recitationControlsNext!=null){
            String description=canNext?"Next ayah":"End of Quran";
            recitationControlsNext.setEnabled(canNext);recitationControlsNext.setAlpha(canNext?1f:.42f);
            recitationControlsNext.setContentDescription(description);recitationControlsNext.setTooltipText(description);
        }
        if(recitationControlsStop!=null){recitationControlsStop.setEnabled(true);recitationControlsStop.setAlpha(1f);}
        if(reveal){Glass.reveal(status);Glass.reveal(transport);}
    }

    private void refreshReaderPlaybackUi(){
        if(app==null)return;
        refreshReaderListenUi();
        if(readerPlayButtons.isEmpty())return;
        String currentId=app.recitationActive?"Q:"+app.recitationSurah+":"+app.recitationAyah:"";
        for(Map.Entry<String,FrameLayout> entry:readerPlayButtons.entrySet()){
            FrameLayout button=entry.getValue();
            if(button==null||!button.isAttachedToWindow())continue;
            String id=entry.getKey();
            boolean current=id.equals(currentId);
            Glass.PlaybackState state=recitationState(current);
            boolean paused=state==Glass.PlaybackState.PAUSED;
            Glass.playbackOutline(button,state,true,false);
            QuranText verse=readerVerses.get(id);
            if(verse!=null&&verse.getParent() instanceof View){
                Glass.playbackOutline((View)verse.getParent(),state,false,false);
            }
            if(Build.VERSION.SDK_INT>=30)button.setStateDescription(current?state.label:null);
            boolean offline=Boolean.TRUE.equals(button.getTag());
            View first=button.getChildCount()==0?null:button.getChildAt(0);
            if(first instanceof Glass.Icon){
                Glass.Icon icon=(Glass.Icon)first;
                icon.setType(current&&!paused?"pause":"play");
                icon.color=current?Appearance.readable(appearance.accent,appearance.buttonSurface()):appearance.buttonInk();
                icon.invalidate();
            }
            int split=id.lastIndexOf(':');
            String number=split>=0?id.substring(split+1):id;
            String action=current?(paused?"Resume":"Pause"):"Listen to";
            String description=action+" ayah "+number+(offline?" · Surah downloaded":"");
            button.setContentDescription(description);
            button.setTooltipText(description);
            button.setSelected(current&&!paused);
        }
    }

    private void verifyReaderRecitationState(String reciter,int surah,int ayahCount,String pageId,List<Ayah> ayahs,List<FrameLayout> playButtons){
        final RecitationDownloads downloads=app==null?null:app.recitationDownloads;
        if(downloads==null||ayahs==null||playButtons==null||ayahs.size()!=playButtons.size())return;
        try{
            app.recitationStatusWorker.execute(()->{
                boolean offline=downloads.ready(reciter,surah,ayahCount);
                ui.post(()->{
                    if(!offline||isDestroyed()||isFinishing()||app.recitationDownloads!=downloads||readerSurah!=surah||!pageId.equals(renderedPage))return;
                    String current=RecitationDownloads.valid(getSharedPreferences("recitation",0).getString("reciter",RecitationDownloads.IDS[0]));
                    if(!reciter.equals(current))return;
                    for(int i=0;i<playButtons.size();i++){
                        FrameLayout play=playButtons.get(i);
                        if(play==null||!play.isAttachedToWindow())continue;
                        setReaderOfflineBadge(play,true);
                    }
                    refreshReaderPlaybackUi();
                });
            });
        }catch(RejectedExecutionException ignored){}
    }

    private String wordAudioReaderLabel(int surah){
        QuranAudioDownloadManager downloads=app==null?null:app.audioDownloads;
        if(downloads!=null&&downloads.busy()&&downloads.activeSurah()==surah){
            int value=downloads.percent();return value>=0?"Word audio download · "+value+"%":"Downloading word audio";
        }
        QuranAudioStore store=app==null?null:app.wordAudio;
        if(store==null)return "Word audio";
        int state=store.installedState(surah);
        return state>0?"Word audio downloaded":state==0?"Download word audio":"Checking word audio";
    }
    private void updateWordAudioReaderButton(FrameLayout target,String label){
        if(target==null)return;
        boolean installed="Word audio downloaded".equals(label);
        boolean active=label.startsWith("Word audio download · ")||"Downloading word audio".equals(label)||"Checking word audio".equals(label);
        target.setContentDescription(label);target.setTooltipText(label);target.setSelected(installed||active);
        View first=target.getChildCount()==0?null:target.getChildAt(0);
        if(first instanceof Glass.Icon){
            Glass.Icon icon=(Glass.Icon)first;icon.setType(installed?"check":"download");
            icon.color=(installed||active)?Appearance.readable(appearance.accent,appearance.buttonSurface()):appearance.buttonInk();icon.invalidate();
        }
    }
    private void verifyWordAudioReaderState(int surah,FrameLayout target){
        QuranAudioStore store=app==null?null:app.wordAudio;
        if(store==null||target==null||store.installedState(surah)>=0)return;
        try{
            app.audioStatusWorker.execute(()->{
                store.installedSurah(surah);
                ui.post(()->{
                    if(isDestroyed()||isFinishing()||readerSurah!=surah||wordAudioReaderButton!=target||!target.isAttachedToWindow())return;
                    updateWordAudioReaderButton(target,wordAudioReaderLabel(surah));
                });
            });
        }catch(RejectedExecutionException rejected){
            if(wordAudioReaderButton==target)updateWordAudioReaderButton(target,"Download word audio");
        }
    }
    private void pauseRecitationDownload(){
        if(app!=null&&app.recitationDownloads!=null&&app.recitationDownloads.busy){app.recitationDownloads.cancelDownload();refreshOperationUi();}
    }
    private void pauseWordAudioDownload(){
        if(app!=null&&app.audioDownloads!=null&&app.audioDownloads.busy()){app.audioDownloads.cancel();refreshOperationUi();}
    }
    private void openOperationStatus(){
        boolean reciterBusy=app!=null&&app.recitationDownloads!=null&&app.recitationDownloads.busy;
        boolean wordBusy=app!=null&&app.audioDownloads!=null&&app.audioDownloads.busy();
        if(reciterBusy||wordBusy){
            Ayah current=content==null?null:content.ayah(readingPosition==null?"Q:"+readerSurah+":"+readerStart:readingPosition.anchorId);
            if(current==null&&content!=null)current=content.ayah("Q:"+readerSurah+":"+readerStart);
            if(current!=null)audioControls(current);return;
        }
        if(app!=null&&app.researchPdfBusy.get()){toast("Preparing research PDF on your phone…");return;}
        if(app!=null&&(app.exportPrepareBusy.get()||app.exportWriteBusy.get())){toast("Preparing or saving export on your phone…");return;}
        if(wordAudioSummaryPending)toast("Checking downloaded word audio…");
    }
    private void refreshOperationUi(){
        if(isDestroyed()||isFinishing()||app==null)return;
        QuranAudioDownloadManager words=app.audioDownloads;
        boolean reciterBusy=app.recitationDownloads!=null&&app.recitationDownloads.busy;
        boolean wordBusy=words!=null&&words.busy();
        boolean pdfBusy=app.researchPdfBusy.get(),exportBusy=app.exportPrepareBusy.get()||app.exportWriteBusy.get();
        int active=(reciterBusy?1:0)+(wordBusy?1:0)+(pdfBusy?1:0)+(exportBusy?1:0)+(wordAudioSummaryPending?1:0);
        String status="";
        if(active>1)status=active+" background tasks active · Tap for details";
        else if(reciterBusy)status=app.recitationDownloads.progress==null||app.recitationDownloads.progress.isEmpty()?"Preparing reciter audio…":app.recitationDownloads.progress;
        else if(wordBusy)status=words.progress()==null||words.progress().isEmpty()?"Preparing word audio…":words.progress();
        else if(pdfBusy)status="Preparing research PDF on your phone…";
        else if(exportBusy)status="Preparing or saving export on your phone…";
        else if(wordAudioSummaryPending)status="Checking downloaded word audio…";
        if(operationBanner!=null&&operationBanner.isAttachedToWindow()){
            operationBanner.setText(status);operationBanner.setContentDescription(status);
            operationBanner.setVisibility(active>0&&!quietReader?View.VISIBLE:View.GONE);
        }
        if(recitationDownloadStatus!=null&&recitationDownloadStatus.isAttachedToWindow()){
            String value=app.recitationDownloads==null?"":app.recitationDownloads.progress;
            recitationDownloadStatus.setText(value==null||value.isEmpty()?"Reciter downloads are ready.":value);
        }
        if(recitationPauseButton!=null&&recitationPauseButton.isAttachedToWindow())recitationPauseButton.setVisibility(reciterBusy?View.VISIBLE:View.GONE);
        if(wordAudioDownloadStatus!=null&&wordAudioDownloadStatus.isAttachedToWindow()){
            String value=wordAudioSummaryPending?"Checking downloaded word audio…":words==null?"Word audio downloads are unavailable.":words.progress();
            wordAudioDownloadStatus.setText(value==null||value.isEmpty()?"Word audio downloads are ready.":value);
        }
        if(wordAudioPauseButton!=null&&wordAudioPauseButton.isAttachedToWindow())wordAudioPauseButton.setVisibility(wordBusy?View.VISIBLE:View.GONE);
        if(wordAudioReaderButton!=null&&wordAudioReaderButton.isAttachedToWindow()){
            if(wordBusy&&words.activeSurah()==readerSurah){
                int value=words.percent();updateWordAudioReaderButton(wordAudioReaderButton,value>=0?"Word audio download · "+value+"%":"Downloading word audio");
            }else if(!wordBusy)updateWordAudioReaderButton(wordAudioReaderButton,wordAudioReaderLabel(readerSurah));
        }
    }
    private void playAyah(Ayah a){
        if(a==null)return;
        playAyah(a,++wordAudioPlayGeneration,null,null);
    }
    private void playAyah(Ayah a,int generation){
        playAyah(a,generation,null,null);
    }
    private void playAyah(Ayah a,int generation,String verifiedReciter,Boolean verifiedReciterOffline){
        if(a==null||generation!=wordAudioPlayGeneration)return;
        if(translationSpeech!=null)translationSpeech.stop();
        QuranAudioStore wordStore=app==null?null:app.wordAudio;
        if(wordStore!=null&&wordStore.installedState(a.surah)<0){
            try{
                app.audioStatusWorker.execute(()->{
                    wordStore.installedSurah(a.surah);
                    ui.post(()->{
                        if(!isDestroyed()&&!isFinishing()&&generation==wordAudioPlayGeneration&&app.wordAudio==wordStore)playAyah(a,generation);
                    });
                });
                toast("Checking offline audio…");
                return;
            }catch(RejectedExecutionException ignored){}
        }
        android.content.SharedPreferences preferences=getSharedPreferences("recitation",0);
        String reciter=RecitationDownloads.valid(preferences.getString("reciter",RecitationDownloads.IDS[0]));
        List<ContentStore.Word> words=content.words(a.id);
        boolean wordFallbackReady=app.audio!=null&&app.audio.canPlay(words);

        // Paused reciter downloads are verified with SHA-256 before reuse. That can read an MP3,
        // so never perform the verification from the play-button/UI thread. The generation and
        // reciter checks also prevent a stale result from winning after a newer tap or reciter change.
        if(wordFallbackReady&&(verifiedReciter==null||!reciter.equals(verifiedReciter))&&app.recitationDownloads!=null){
            RecitationDownloads downloads=app.recitationDownloads;
            int ayahCount=content.surah(a.surah).count;
            try{
                app.recitationStatusWorker.execute(()->{
                    boolean reciterOffline=downloads.ayahReady(reciter,a,ayahCount);
                    ui.post(()->{
                        if(isDestroyed()||isFinishing()||generation!=wordAudioPlayGeneration||app.recitationDownloads!=downloads)return;
                        String currentReciter=RecitationDownloads.valid(getSharedPreferences("recitation",0).getString("reciter",RecitationDownloads.IDS[0]));
                        if(!reciterOffline&&reciter.equals(currentReciter))clearReaderRecitationOfflineState(a.surah);
                        playAyah(a,generation,reciter,reciterOffline);
                    });
                });
                toast("Checking saved recitation…");
                return;
            }catch(RejectedExecutionException ignored){}
        }
        boolean reciterOffline=reciter.equals(verifiedReciter)&&Boolean.TRUE.equals(verifiedReciterOffline);

        // The large "Quran audio" download is the verified isolated-word pack. If it is present,
        // the ayah play button must actually work offline instead of failing on a remote reciter.
        if(!reciterOffline&&wordFallbackReady){
            stopService(new Intent(this,RecitationService.class));
            if(app.audio.playSequence(words)){toast("Playing downloaded word audio");return;}
        }

        if(!preferences.getBoolean("chosen",false)){audioControls(a);return;}
        if(app.audio!=null)app.audio.stop();
        RecitationService.command(this,RecitationService.PLAY,a.surah,a.number);
    }
    private void audioControls(Ayah a){
        if(a==null)return;LinearLayout page=sheet("Recitation & audio");Dialog dialog=activeDialog;recitationControlsDialog=dialog;
        dialog.setOnDismissListener(d->{recitationListGeneration++;if(recitationControlsDialog==dialog){recitationControlsDialog=null;recitationControlsTransport=null;recitationControlsStatus=null;recitationControlsToggle=null;recitationControlsPrevious=null;recitationControlsNext=null;recitationControlsStop=null;}if(activeDialog==dialog){activeDialog=null;if(tab==1&&reading&&!isFinishing()&&!isDestroyed())show();}});
        recitationControlsStatus=text(this,"",13,INK);
        recitationControlsStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        page.addView(recitationControlsStatus);
        LinearLayout transport=row(this);pad(transport,0,6);
        transport.setGravity(Gravity.CENTER);recitationControlsTransport=transport;
        recitationControlsPrevious=iconButton("skip-previous","Previous ayah",()->{if(app.recitationActive)RecitationService.command(this,RecitationService.PREVIOUS,app.recitationSurah,app.recitationAyah);});
        recitationControlsToggle=(FrameLayout)primaryIconButton("pause","Pause recitation",()->{if(app.recitationActive)RecitationService.command(this,RecitationService.PAUSE,app.recitationSurah,app.recitationAyah);});
        recitationControlsNext=iconButton("skip-next","Next ayah",()->{if(app.recitationActive)RecitationService.command(this,RecitationService.NEXT,app.recitationSurah,app.recitationAyah);});
        recitationControlsStop=iconButton("stop","Stop recitation",()->{if(app.recitationActive)stopService(new Intent(this,RecitationService.class));});
        LinearLayout.LayoutParams previousSize=new LinearLayout.LayoutParams(dp(this,52),dp(this,52));previousSize.setMarginEnd(dp(this,10));transport.addView(recitationControlsPrevious,previousSize);
        transport.addView(recitationControlsToggle,new LinearLayout.LayoutParams(dp(this,56),dp(this,56)));
        LinearLayout.LayoutParams nextSize=new LinearLayout.LayoutParams(dp(this,52),dp(this,52));nextSize.setMarginStart(dp(this,10));transport.addView(recitationControlsNext,nextSize);
        LinearLayout.LayoutParams stopSize=new LinearLayout.LayoutParams(dp(this,52),dp(this,52));stopSize.setMarginStart(dp(this,8));transport.addView(recitationControlsStop,stopSize);
        page.addView(transport);refreshRecitationControlsUi();
        android.content.SharedPreferences preferences=getSharedPreferences("recitation",0);
        String savedReciter=preferences.getString("reciter",RecitationDownloads.IDS[0]);
        String selected=RecitationDownloads.valid(savedReciter);
        if(!selected.equals(savedReciter))preferences.edit().putString("reciter",selected).apply();
        caption(page,"Choose a reciter. During playback, changing it restarts the current ayah; your choice is remembered.");gap(page,12);
        for(int i=0;i<RecitationDownloads.IDS.length;i++){
            String id=RecitationDownloads.IDS[i],name=RecitationDownloads.NAMES[i];boolean current=id.equals(selected);
            TextView choice=button((current?"✓ ":"")+name,()->{if(id.equals(selected))return;preferences.edit().putString("reciter",id).putBoolean("chosen",true).apply();if(app.recitationActive)RecitationService.command(this,RecitationService.PLAY,app.recitationSurah,app.recitationAyah);audioControls(a);});
            choice.setSelected(current);choice.setContentDescription(name+(current?", selected":""));page.addView(choice);gap(page,8);
        }
        Switch mode=new Switch(this);mode.setText("Continue to the end of this Surah");mode.setTextColor(INK);mode.setMinHeight(dp(this,48));mode.setChecked(preferences.getBoolean("continuous",true));mode.setOnCheckedChangeListener((b,v)->preferences.edit().putBoolean("continuous",v).apply());page.addView(mode);
        LinearLayout repeats=row(this);int[] repeatOptions={1,3,5};int selectedRepeat=preferences.getInt("repeat",1);
        for(int i=0;i<repeatOptions.length;i++){int n=repeatOptions[i];boolean current=selectedRepeat==n;TextView repeat=button("Repeat "+n+(current?" ✓":""),()->{preferences.edit().putInt("repeat",n).apply();audioControls(a);});repeat.setSelected(current);repeat.setContentDescription("Repeat "+n+(current?", selected":""));LinearLayout.LayoutParams repeatSize=new LinearLayout.LayoutParams(0,-2,1);if(i>0)repeatSize.setMarginStart(dp(this,6));repeats.addView(repeat,repeatSize);}page.addView(repeats);gap(page,12);
        page.addView(primary("Listen from "+a.surah+":"+a.number,()->{preferences.edit().putBoolean("chosen",true).apply();dialog.dismiss();playAyah(a);}));gap(page,8);
        gap(page,12);recitationDownloadStatus=text(this,app.recitationDownloads.progress,13,MUTED);page.addView(recitationDownloadStatus);
        recitationPauseButton=button("Pause reciter download",this::pauseRecitationDownload);page.addView(recitationPauseButton);
        int currentAyahCount=content.surah(a.surah).count;
        int offlineState=app.recitationDownloads.markedCompleteState(selected,a.surah,currentAyahCount);
        boolean offline=offlineState>0;
        TextView currentRecitationStatus=text(this,offlineState<0?"Checking saved recitation…":offline?"✓ This Surah is downloaded for the selected reciter":"Listening needs internet for ayahs not yet downloaded. Saved ayahs play offline.",12,MUTED);
        page.addView(currentRecitationStatus);

        LinearLayout surahDownloads=column(this);
        final TextView[] currentDownload={null};
        currentDownload[0]=button(offlineState<0?"Checking download status…":offline?"Downloaded ✓":"Download this Surah",()->{
            int state=app.recitationDownloads.markedCompleteState(selected,a.surah,currentAyahCount);
            if(state>0){toast(content.surah(a.surah).name+" is already downloaded");return;}
            if(state<0){toast("Checking saved recitation…");return;}
            downloadRecitation(selected,a.surah,a.surah,()->{
                boolean completed=app.recitationDownloads.markedCompleteState(selected,a.surah,currentAyahCount)>0;
                updateCurrentRecitationStatus(currentRecitationStatus,currentDownload[0],completed);
                if(surahDownloads.isAttachedToWindow())fillRecitationSurahDownloads(surahDownloads,selected);
            });
        });
        if(offlineState<0){currentDownload[0].setEnabled(false);currentDownload[0].setAlpha(.62f);}
        page.addView(currentDownload[0]);gap(page,8);
        if(offlineState<0)verifyCurrentRecitationState(selected,a.surah,currentAyahCount,dialog,currentRecitationStatus,currentDownload[0]);

        page.addView(button("Download all Surahs · "+RecitationDownloads.NAMES[RecitationDownloads.index(selected)],()->{
            new AlertDialog.Builder(this).setTitle("Download this reciter?").setMessage("All 114 Surahs will use significant data and storage. Completed ayahs are kept if you pause or reconnect.").setNegativeButton("Cancel",null).setPositiveButton("Download",(d,w)->downloadRecitation(selected,1,114,()->{
                boolean completed=app.recitationDownloads.markedCompleteState(selected,a.surah,currentAyahCount)>0;
                updateCurrentRecitationStatus(currentRecitationStatus,currentDownload[0],completed);
                if(surahDownloads.isAttachedToWindow())fillRecitationSurahDownloads(surahDownloads,selected);
            })).show();}));gap(page,12);

        page.addView(label("SURAHS"));gap(page,6);
        page.addView(surahDownloads);
        fillRecitationSurahDownloads(surahDownloads,selected);

        gap(page,12);caption(page,RecitationDownloads.ATTRIBUTION);
        page.addView(button("Word audio · This Surah",()->audioSurahPrompt(a.surah)));gap(page,8);
        page.addView(button("Word audio · Download All",this::downloadAllAudio));
        gap(page,8);wordAudioDownloadStatus=text(this,"",13,MUTED);page.addView(wordAudioDownloadStatus);
        wordAudioPauseButton=button("Pause word-audio download",this::pauseWordAudioDownload);page.addView(wordAudioPauseButton);
        refreshOperationUi();
    }
    private void updateCurrentRecitationStatus(TextView status,TextView download,boolean offline){
        if(status!=null&&status.isAttachedToWindow())status.setText(offline?"✓ This Surah is downloaded for the selected reciter":"Play needs internet for ayahs not yet downloaded. Saved ayahs play offline.");
        if(download!=null&&download.isAttachedToWindow()){download.setText(offline?"Downloaded ✓":"Download this Surah");download.setEnabled(true);download.setAlpha(1f);}
    }
    private void verifyCurrentRecitationState(String reciter,int surah,int ayahCount,Dialog dialog,TextView status,TextView download){
        final RecitationDownloads downloads=app==null?null:app.recitationDownloads;
        if(downloads==null)return;
        try{
            app.recitationStatusWorker.execute(()->{
                boolean offline=downloads.ready(reciter,surah,ayahCount);
                ui.post(()->{
                    if(isDestroyed()||isFinishing()||dialog==null||!dialog.isShowing()||app.recitationDownloads!=downloads)return;
                    String current=RecitationDownloads.valid(getSharedPreferences("recitation",0).getString("reciter",RecitationDownloads.IDS[0]));
                    if(!reciter.equals(current)||status==null||download==null||!status.isAttachedToWindow()||!download.isAttachedToWindow())return;
                    updateCurrentRecitationStatus(status,download,offline);
                });
            });
        }catch(RejectedExecutionException rejected){
            if(status!=null&&status.isAttachedToWindow())status.setText("Saved recitation status could not be checked. Reopen this panel to try again.");
        }
    }
    private void fillRecitationSurahDownloads(LinearLayout list,String reciter){
        int generation=++recitationListGeneration;list.removeAllViews();
        caption(list,"Checking saved Surahs…");
        try{
            app.recitationStatusWorker.execute(()->{
                boolean[] downloaded=new boolean[115];
                try{
                    for(int s=1;s<=114;s++){
                        if(Thread.currentThread().isInterrupted()||generation!=recitationListGeneration)return;
                        downloaded[s]=app.recitationDownloads.markedComplete(reciter,s,content.surah(s).count);
                    }
                }catch(RuntimeException error){
                    android.util.Log.w("AarisRecitation","Downloaded Surah status scan failed",error);
                    ui.post(()->{
                        if(isDestroyed()||isFinishing()||generation!=recitationListGeneration||!list.isAttachedToWindow())return;
                        list.removeAllViews();caption(list,"Downloaded Surah status could not be checked. Reopen this panel to try again.");
                    });return;
                }
                ui.post(()->{
                    if(isDestroyed()||isFinishing()||generation!=recitationListGeneration||!list.isAttachedToWindow())return;
                    list.removeAllViews();appendRecitationSurahDownloads(list,reciter,downloaded,1,generation);
                });
            });
        }catch(RejectedExecutionException rejected){
            list.removeAllViews();caption(list,"Downloaded Surah status could not be checked. Reopen this panel to try again.");
        }
    }
    private void appendRecitationSurahDownloads(LinearLayout list,String reciter,boolean[] downloadedStatus,int start,int generation){
        if(isDestroyed()||isFinishing()||generation!=recitationListGeneration||!list.isAttachedToWindow())return;
        int end=Math.min(114,start+17);
        for(int s=start;s<=end;s++){
            final int surah=s;ContentStore.Surah info=content.surah(surah);
            boolean downloaded=downloadedStatus[surah];

            LinearLayout item=row(this);pad(item,12,8);item.setMinimumHeight(dp(this,48));
            item.setBackground(Glass.touch(this,Surface.Kind.BUTTON,highContrast));

            TextView number=text(this,String.format(Locale.ROOT,"%03d",surah),11,MUTED);
            item.addView(number,new LinearLayout.LayoutParams(dp(this,42),-2));

            TextView name=text(this,info.name,15,INK);
            name.setSingleLine(true);name.setEllipsize(android.text.TextUtils.TruncateAt.END);
            item.addView(name,new LinearLayout.LayoutParams(0,-2,1));

            Glass.Icon status=new Glass.Icon(this,downloaded?"check":"download");
            status.color=appearance.buttonInk();
            item.addView(status,new LinearLayout.LayoutParams(dp(this,22),dp(this,22)));

            item.setFocusable(true);item.setClickable(true);
            item.setContentDescription(info.name+(downloaded?", downloaded":", download"));
            item.setOnClickListener(v->{
                v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
                if(downloadedStatus[surah]){toast(info.name+" is already downloaded");return;}
                downloadRecitation(reciter,surah,surah,()->{
                    if(list.isAttachedToWindow())fillRecitationSurahDownloads(list,reciter);
                });
            });
            Glass.motion(item);

            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(this,5);list.addView(item,lp);
        }
        if(end<114)list.postOnAnimation(()->appendRecitationSurahDownloads(list,reciter,downloadedStatus,end+1,generation));
    }
    private void downloadRecitation(String reciter,int first,int last){downloadRecitation(reciter,first,last,null);}
    private void downloadRecitation(String reciter,int first,int last,Runnable finished){
        final RecitationDownloads downloads=app.recitationDownloads;
        if(!downloads.reserveDownload()){toast("A download is already running");return;}
        final int token=++recitationDownloadGeneration;
        recitationDownloadCompletion=finished;app.notifyOperationChanged();
        final WeakReference<MainActivity> owner=new WeakReference<>(this);
        final ContentStore source=content;
        toast("Download started. Keep Aaris open for this download.");
        try{
            app.recitationDownloadWorker.execute(()->{
                try{
                    downloads.runReservedDownload(source,reciter,first,last,app::notifyOperationChanged);
                }catch(Exception ignored){}
                MainActivity activity=owner.get();
                if(activity==null||activity.isDestroyed()||activity.isFinishing())return;
                activity.ui.post(()->{
                    MainActivity current=owner.get();
                    if(current==null||current.isDestroyed()||current.isFinishing()||current.recitationDownloadGeneration!=token)return;
                    Runnable completion=current.recitationDownloadCompletion;current.recitationDownloadCompletion=null;
                    app.notifyOperationChanged();current.toast(downloads.progress);
                    if(completion!=null)completion.run();
                });
            });
        }catch(RejectedExecutionException rejected){
            downloads.releaseDownloadReservation();
            if(recitationDownloadGeneration==token)recitationDownloadCompletion=null;
            app.notifyOperationChanged();toast("Download could not start. Try again.");
        }
    }
    private void addTranslation(LinearLayout panel,Ayah ayah){
        renderTranslation(panel,app.translations==null?null:app.translations.get(translationId,ayah.id));
    }
    private void renderTranslation(LinearLayout panel,TranslationStore.Entry entry){
        if(app.translations==null){gap(panel,10);caption(panel,"Translation pack unavailable on this installation.");return;}
        if(entry==null){caption(panel,"The selected translation is not installed. Choose another in Translation settings.");return;}
        gap(panel,14);TextView translated=text(this,entry.text,appearance.translationSize,appearance.translationInk());
        boolean translationRtl="ur".equals(entry.edition.language);
        translated.setTextDirection(translationRtl?View.TEXT_DIRECTION_RTL:View.TEXT_DIRECTION_FIRST_STRONG);
        translated.setLayoutDirection(translationRtl?View.LAYOUT_DIRECTION_RTL:View.LAYOUT_DIRECTION_LTR);translated.setGravity(Gravity.START);translated.setTextIsSelectable(true);panel.addView(translated);gap(panel,8);
        TextView attribution=text(this,entry.edition.attribution(),11,MUTED);panel.addView(attribution);
        if(!entry.footnotes.isEmpty())panel.addView(button("Translation notes",()->{LinearLayout p=sheet("Translation notes");caption(p,entry.edition.attribution());TextView notes=text(this,entry.footnotes,17,INK);notes.setTextIsSelectable(true);notes.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG);p.addView(notes);}));
    }
    private void translationSettings(){
        LinearLayout page=sheet("Translation");Dialog dialog=activeDialog;dialog.setOnDismissListener(d->{if(activeDialog==dialog){activeDialog=null;show();}});
        caption(page,"Choose the translation shown below each ayah.");gap(page,12);
        if(readerSurah==1&&(app.translations==null||!app.translations.easyHindi.available())){
            page.addView(button((useFatihaHindi()?"✓ ":"")+"आसान हिंदी · अल-फ़ातिहा",()->{
                fatihaEasyHindi=true;translationId="hindi_omari";
                learning.set("fatiha_easy_hindi","true");learning.set("translation_edition",translationId);dialog.dismiss();
            }));
            gap(page,8);
        }
        if(app.translations==null){caption(page,"The archived translations could not be opened.");return;}
        for(TranslationStore.Edition e:app.translations.editions){
            boolean selected=translationId.equals(e.id)&&(EasyHindiStore.ID.equals(e.id)||!useFatihaHindi());
            page.addView(button((selected?"✓ ":"")+e.title,()->{
                if(readerSurah==1&&"hindi_omari".equals(e.id)){
                    fatihaEasyHindi=false;learning.set("fatiha_easy_hindi","false");
                }
                translationId=e.id;learning.set("translation_edition",e.id);dialog.dismiss();
            }));
            if(EasyHindiStore.ID.equals(e.id))caption(page,e.description);
            gap(page,8);
        }
        gap(page,8);
        page.addView(button("Translation voice · Hear sample",()->{stopService(new Intent(this,RecitationService.class));translationSpeech.chooseVoice(this,app.translations.get(translationId,"Q:1:1"));}));
        gap(page,12);caption(page,"Reading script · Hindi देवनागरी · Urdu اردو · English Roman");
    }
    private void captureReaderPosition(){
        if(readerScroll==null||readerScroll==restoringReader||!readerScroll.isAttachedToWindow()||readerVerses.isEmpty())return;
        if(readerScroll.getScrollY()==0){readingPosition=new ReadingPosition(renderedPage,renderedPage,0,0,true);return;}
        int[] viewport=new int[2];readerScroll.getLocationInWindow(viewport);
        Map.Entry<String,QuranText> anchor=null;int[] location=new int[2];
        for(Map.Entry<String,QuranText> entry:readerVerses.entrySet()){
            anchor=entry;entry.getValue().getLocationInWindow(location);
            if(location[1]+entry.getValue().getHeight()>viewport[1])break;
        }
        if(anchor==null)return;QuranText view=anchor.getValue();android.text.Layout textLayout=view.getLayout();if(textLayout==null)return;
        view.getLocationInWindow(location);int origin=location[1]+view.getTotalPaddingTop();
        int line=textLayout.getLineForVertical(Math.max(0,viewport[1]-origin));
        int cp=Character.codePointCount(view.getText(),0,textLayout.getLineStart(line));
        float offset=(origin+textLayout.getLineTop(line)-viewport[1])/getResources().getDisplayMetrics().density;
        readingPosition=new ReadingPosition(renderedPage,anchor.getKey(),cp,Math.max(-10000,Math.min(10000,offset)),false);
    }
    private void restoreReaderPosition(){
        ReadingPosition position=readingPosition;ScrollView scroll=readerScroll;
        if(position==null||!position.pageId.equals(renderedPage))return;
        restoringReader=scroll;
        // Wait for actual text layout. A posted Runnable can run before the first traversal.
        scroll.getViewTreeObserver().addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener(){
            @Override public boolean onPreDraw(){
                if(scroll.getViewTreeObserver().isAlive())scroll.getViewTreeObserver().removeOnPreDrawListener(this);
                if(readerScroll!=scroll)return true;
                try{
                    if(position.atTop){scroll.scrollTo(0,0);return true;}
                    QuranText view=readerVerses.get(position.anchorId);if(view==null||view.getLayout()==null)return true;
                    String value=view.getText().toString();int cp=Math.min(position.codePoint,value.codePointCount(0,value.length()));
                    int line=view.getLayout().getLineForOffset(value.offsetByCodePoints(0,cp));int[] v=new int[2],s=new int[2];view.getLocationInWindow(v);scroll.getLocationInWindow(s);
                    int y=scroll.getScrollY()+v[1]-s[1]+view.getTotalPaddingTop()+view.getLayout().getLineTop(line)-Math.round(position.lineOffsetDp*getResources().getDisplayMetrics().density);
                    scroll.scrollTo(0,Math.max(0,y));return true;
                }finally{if(restoringReader==scroll)restoringReader=null;}
            }
        });
    }
    private void selectLinkedWord(LinkedAyahTranslation owner,ContentStore.Word word,boolean fromArabic,boolean hold){
        if(activeLinkedTranslation!=owner){hidePeek();activeLinkedTranslation=owner;}
        if(owner.select(word,fromArabic,hold)){
            if(fromArabic&&!hold)playWordAudio(word,false);
            LinkedAyahTranslation.DetailsSelection selected=owner.detailsSelection();
            String target=selected!=null&&selected.words.size()>1&&selected.words.get(0).position>0
                ?RecallTarget.phrase(word.ayahId,selected.words.get(0).position,selected.words.get(selected.words.size()-1).position):word.id;
            learning.event(target,hold?Recall.Kind.DEEP:Recall.Kind.PEEK,word.ayahId);
        }
    }
    private void hidePeek(){
        if(activeLinkedTranslation!=null){activeLinkedTranslation.clearSelection();activeLinkedTranslation=null;}
        if(selectedWordId.isEmpty()&&selectedVerse==null&&(overlay==null||overlay.getChildCount()==0))return;
        selectedWordId="";
        if(selectedVerse!=null){selectedVerse.select(null);selectedVerse=null;}
        if(overlay!=null&&overlay.getChildCount()>0)overlay.removeAllViews();
    }
    private void tapWord(ContentStore.Word word,QuranText owner){
        if(word.id.equals(selectedWordId)){
            playWordAudio(word,false);wordDetails(word);return;
        }
        hidePeek();playWordAudio(word,false);selectedWordId=word.id;selectedVerse=owner;owner.select(word);learning.event(word.id,Recall.Kind.PEEK,word.ayahId);
        LinearLayout peek=column(this);pad(peek,20,16);peek.setBackground(new Surface(this,Surface.Kind.SHEET,true));
        LinearLayout top=row(this);TextView ar=arabic(word.arabic,30);ar.setGravity(Gravity.START);top.addView(ar,new LinearLayout.LayoutParams(0,-2,1));
        if(app.audio!=null&&app.audio.canPlay(word))top.addView(iconButton("speaker","Replay pronunciation",()->playWordAudio(word,true)));
        else if(app.audioDownloads!=null){top.addView(iconButton("download","Download word audio for this Surah",()->{int[] q=wordCoordinate(word);if(q!=null)audioSurahPrompt(q[0]);}),new LinearLayout.LayoutParams(dp(this,48),dp(this,48)));}
        top.addView(iconButton("close","Close meaning",this::hidePeek));peek.addView(top);
        TextView meaning=text(this,word.gloss(language),18,INK);boolean meaningRtl=language.equals("ur");meaning.setTextDirection(meaningRtl?View.TEXT_DIRECTION_RTL:View.TEXT_DIRECTION_FIRST_STRONG);meaning.setLayoutDirection(meaningRtl?View.LAYOUT_DIRECTION_RTL:View.LAYOUT_DIRECTION_LTR);meaning.setGravity(Gravity.START);peek.addView(meaning);
        if(word.transliteration!=null){gap(peek,4);caption(peek,word.transliteration);}
        gap(peek,10);LinearLayout actions=row(this);actions.addView(button("Understand More",()->wordDetails(word)),new LinearLayout.LayoutParams(0,-2,1));
        if(word.hasGloss(language)){TextView remember=button("Remember This",()->enroll(word.id,word.ayahId));LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMarginStart(dp(this,8));actions.addView(remember,p);}peek.addView(actions);
        TextView source=text(this,word.glossAttribution(language)+" · "+word.ayahId.replace("Q:",""),10,MUTED);peek.addView(source);
        Rect line=owner.wordLines(word);int[] viewport=new int[2],surface=new int[2];
        if(line==null||readerScroll==null){wordDetails(word);return;}
        readerScroll.getLocationInWindow(viewport);overlay.getLocationInWindow(surface);
        int viewportTop=Math.max(0,viewport[1]-surface[1]),viewportBottom=Math.min(overlay.getHeight(),viewportTop+readerScroll.getHeight()),space=dp(this,8);
        int above=Math.max(0,line.top-surface[1]-viewportTop-space),below=Math.max(0,viewportBottom-(line.bottom-surface[1])-space);
        boolean useBottom=below>=above;int available=useBottom?below:above;
        if(available<dp(this,100)){wordDetails(word);return;}
        ScrollView ribbon=new ScrollView(this);ribbon.setFillViewport(false);ribbon.addView(peek);
        int width=Math.max(1,overlay.getWidth()-dp(this,28));ribbon.measure(View.MeasureSpec.makeMeasureSpec(width,View.MeasureSpec.EXACTLY),View.MeasureSpec.makeMeasureSpec(available,View.MeasureSpec.AT_MOST));
        int height=Math.min(available,ribbon.getMeasuredHeight());
        FrameLayout.LayoutParams params=new FrameLayout.LayoutParams(width,height,Gravity.TOP|Gravity.START);
        params.setMarginStart(dp(this,14));params.topMargin=useBottom?viewportBottom-height:viewportTop;overlay.addView(ribbon,params);Glass.reveal(ribbon);
        peek.announceForAccessibility(word.gloss(language));
    }
    private void playWordAudio(ContentStore.Word word,boolean explicit){
        if(explicit&&app.recitationActive)stopService(new Intent(this,RecitationService.class));
        if(app.audio!=null&&app.audio.play(word))return;
        if(explicit)toast(app.wordAudioLoadError==null?"Download this Surah's audio first":app.wordAudioLoadError);
    }

    private int[] wordCoordinate(ContentStore.Word word){
        if(word==null||word.ayahId==null)return null;
        try{
            String[] p=word.ayahId.split(":");
            if(p.length!=3||!"Q".equals(p[0]))return null;
            return new int[]{Integer.parseInt(p[1]),Integer.parseInt(p[2])};
        }catch(RuntimeException invalid){return null;}
    }

    private void audioSurahPrompt(int surah){
        if(app.wordAudio==null||app.audioDownloads==null){toast(app.wordAudioLoadError==null?"Audio storage is not ready yet":app.wordAudioLoadError);return;}
        if(app.audioDownloads.busy()){toast(app.audioDownloads.progress());return;}
        int state=app.wordAudio.installedState(surah);
        if(state>=0){showAudioSurahPrompt(surah,state>0);return;}
        final QuranAudioStore store=app.wordAudio;
        final int generation=++wordAudioPromptGeneration;
        toast("Checking saved word audio…");
        try{
            app.audioStatusWorker.execute(()->{
                boolean installed=store.installedSurah(surah);
                ui.post(()->{
                    if(isDestroyed()||isFinishing()||generation!=wordAudioPromptGeneration||app.wordAudio!=store||app.audioDownloads==null)return;
                    if(app.audioDownloads.busy()){toast(app.audioDownloads.progress());return;}
                    showAudioSurahPrompt(surah,installed);
                });
            });
        }catch(RejectedExecutionException rejected){toast("Saved audio could not be checked. Try again.");}
    }
    private void showAudioSurahPrompt(int surah,boolean installed){
        ContentStore.Surah s=content.surah(surah);
        if(installed){
            new AlertDialog.Builder(this)
                .setTitle(s.name+" audio")
                .setMessage("Word-by-word pronunciation for this Surah is installed and ready offline.")
                .setPositiveButton("OK",null).show();
            return;
        }
        QuranAudioStore.PackMeta meta=app.wordAudio.meta(surah);
        String packSize=meta==null?"":String.format(Locale.ROOT," · %.1f MB",meta.bytes/(1024d*1024d));
        new AlertDialog.Builder(this)
            .setTitle(s.name+" audio download?")
            .setMessage("Word-by-word pronunciation for this Surah will be downloaded"+packSize+". Playback stays local after the download.")
            .setNegativeButton("Not now",null)
            .setPositiveButton("Download",(d,w)->startSurahAudioDownload(surah))
            .show();
    }

    private void startSurahAudioDownload(int surah){
        if(app.audioDownloads==null)return;
        if(app.audioDownloads.busy()){toast("A word-audio download is already running");return;}
        toast(content.surah(surah).name+" audio download started…");
        app.audioDownloads.downloadSurah(surah,new WordAudioDownloadUi(this,surah,false));
        refreshOperationUi();
    }

    private void downloadAllAudio(){
        if(app.wordAudio==null||app.audioDownloads==null){toast("Audio downloads are not available yet");return;}
        if(app.audioDownloads.busy()){toast("A word-audio download is already running");return;}
        if(wordAudioSummaryPending){toast("Checking offline audio…");return;}
        wordAudioSummaryPending=true;toast("Checking offline audio…");refreshOperationUi();
        final QuranAudioStore store=app.wordAudio;
        try{
            app.audioWorker.execute(()->{
                QuranAudioStore.InstallationSummary summary=null;RuntimeException failure=null;
                try{summary=store.installationSummary();}catch(RuntimeException e){failure=e;}
                final QuranAudioStore.InstallationSummary result=summary;final RuntimeException error=failure;
                ui.post(()->{
                    wordAudioSummaryPending=false;refreshOperationUi();
                    if(isDestroyed()||isFinishing())return;
                    if(error!=null){toast("Offline audio could not be checked");return;}
                    if(app.audioDownloads==null){toast("Audio downloads are not available yet");return;}
                    if(app.audioDownloads.busy()){toast("A word-audio download is already running");return;}
                    int installed=result.installed;
                    if(installed>=114){toast("All Quran audio is already installed offline ✓");return;}
                    double remainingMb=Math.max(0,store.totalBytes()-result.installedBytes)/(1024d*1024d);
                    new AlertDialog.Builder(this)
                        .setTitle("Download all Quran audio?")
                        .setMessage(String.format(Locale.ROOT,"Downloads word-by-word pronunciation for all 114 Surahs. About %.0f MB remains. Audio stays in private app storage. Wi‑Fi recommended.",remainingMb))
                        .setNegativeButton("Not now",null)
                        .setPositiveButton("Download All",(d,w)->{
                            if(app.audioDownloads.busy()){toast("A word-audio download is already running");return;}
                            toast("Download All started… "+installed+"/114 already offline");
                            app.audioDownloads.downloadAll(new WordAudioDownloadUi(this,0,true));
                            refreshOperationUi();
                        }).show();
                });
            });
        }catch(RejectedExecutionException rejected){
            wordAudioSummaryPending=false;refreshOperationUi();toast("Offline audio check could not start");
        }
    }

    private LinearLayout sheet(String title){return sheet(title,null);}
    private LinearLayout sheet(String title,Runnable back){return sheet(title,back,null);}
    private LinearLayout sheet(String title,Runnable back,String subtitle){
        wordAudioPromptGeneration++;
        hidePeek();
        Dialog previous=activeDialog;activeDialog=null;if(previous!=null)previous.dismiss();
        Dialog dialog=new Dialog(this);activeDialog=dialog;dialog.requestWindowFeature(Window.FEATURE_NO_TITLE);dialog.setOnDismissListener(d->{if(activeDialog==dialog)activeDialog=null;});
        LinearLayout outer=column(this);pad(outer,22,18);outer.setBackground(new Surface(this,Surface.Kind.SHEET,true));
        outer.setOnApplyWindowInsetsListener((view,insets)->{
            int left=0,right=0,bottom=0;
            if(Build.VERSION.SDK_INT>=30){android.graphics.Insets safe=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());left=safe.left;right=safe.right;bottom=safe.bottom;}
            else{left=insets.getSystemWindowInsetLeft();right=insets.getSystemWindowInsetRight();bottom=insets.getSystemWindowInsetBottom();}
            view.setPadding(dp(this,22)+left,dp(this,18),dp(this,22)+right,dp(this,18)+bottom);return insets;
        });
        LinearLayout bar=row(this);
        if(back!=null){
            View up=iconButton("back","Back",back);LinearLayout.LayoutParams upSize=new LinearLayout.LayoutParams(dp(this,48),dp(this,48));upSize.setMarginEnd(dp(this,8));bar.addView(up,upSize);
        }
        bar.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout titles=column(this);
        TextView heading=text(this,title,22,INK);
        heading.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        heading.setMaxLines(subtitle==null?1:2);heading.setEllipsize(TextUtils.TruncateAt.END);
        if(Build.VERSION.SDK_INT>=28)heading.setAccessibilityHeading(true);
        titles.addView(heading);
        if(subtitle!=null)titles.addView(text(this,subtitle,13,MUTED));
        bar.addView(titles,new LinearLayout.LayoutParams(0,-2,1));
        View close=iconButton("close","Close",dialog::dismiss);
        if(subtitle!=null)stylePaperIcon(close);
        bar.addView(close);outer.addView(bar);gap(outer,12);
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(false);LinearLayout inside=column(this);scroll.addView(inside);
        outer.addView(scroll,new LinearLayout.LayoutParams(-1,-2));
        dialog.setContentView(outer);Window w=dialog.getWindow();if(w!=null){w.setBackgroundDrawableResource(android.R.color.transparent);w.setDimAmount(.4f);w.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);w.setGravity(Gravity.BOTTOM);w.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);}
        dialog.show();Glass.revealSheet(outer);
        if(w!=null){
            int max=(int)(getResources().getDisplayMetrics().heightPixels*.82);
            w.setLayout(-1,-2);
            outer.post(()->{if(outer.getHeight()>max)w.setLayout(-1,max);});
        }
        return inside;
    }
    private void linkedWordDetails(LinkedAyahTranslation.DetailsSelection selection){
        if(selection.words.isEmpty())return;
        if(selection.words.size()==1){wordDetails(selection.words.get(0),"hi");return;}
        hidePeek();
        LinearLayout page=sheet("शब्द-समूह का अर्थ");
        StringBuilder phrase=new StringBuilder();
        for(ContentStore.Word member:selection.words){if(phrase.length()>0)phrase.append(' ');phrase.append(member.arabic);}
        page.addView(arabic(phrase.toString(),36));gap(page,10);
        page.addView(text(this,selection.contextMeaning,22,INK));caption(page,"आसान हिंदी · Aaris");
        if(!selection.teacherNote.isEmpty()){gap(page,12);page.addView(text(this,selection.teacherNote,16,INK));}
        gap(page,16);caption(page,"हर शब्द का अपना अर्थ देखें। Recall और निजी नोट के लिए नीचे शब्द चुनें।");
        for(ContentStore.Word member:selection.words){
            gap(page,10);
            LinearLayout item=column(this);pad(item,12,10);
            item.setBackground(Glass.touch(this,Surface.Kind.BUTTON,highContrast));
            item.addView(arabic(member.arabic,30));
            item.addView(text(this,member.gloss("hi"),18,INK));
            caption(item,"शब्द "+member.position+" · "+member.glossAttribution("hi"));
            item.setFocusable(true);
            item.setContentDescription("शब्द "+member.position+". "+member.arabic+". "+member.gloss("hi")+". इस शब्द का विवरण खोलें");
            item.setOnClickListener(v->wordDetails(member,"hi"));
            page.addView(item);
        }
    }
    private void wordDetails(ContentStore.Word word){wordDetails(word,language);}
    private void wordDetails(ContentStore.Word word,String meaningLanguage){
        learning.event(word.id,Recall.Kind.DEEP,word.ayahId);hidePeek();
        boolean hindi="hi".equals(meaningLanguage);
        LinearLayout page=sheet(hindi?"शब्द का अर्थ":"Word meaning");page.addView(arabic(word.arabic,40));gap(page,10);
        page.addView(text(this,word.gloss(meaningLanguage),22,INK));caption(page,word.glossAttribution(meaningLanguage));
        if(word.transliteration!=null)caption(page,word.transliteration);
        if(word.usesAuthoredHindi(meaningLanguage)){
            ReadingAlignment.WordMeaning authored=word.authoredHindi;
            if(!authored.baseMeaning.isEmpty()&&!authored.baseMeaning.equals(authored.contextMeaning)){
                gap(page,10);page.addView(text(this,"आम अर्थ: "+authored.baseMeaning,17,INK));
            }
            if(!authored.teacherNote.isEmpty()){gap(page,10);page.addView(text(this,authored.teacherNote,16,INK));}
        }
        for(ContentStore.SourceGlossSpan span:content.sourceGlossSpans(word,meaningLanguage)){
            gap(page,12);caption(page,(hindi?"पूरे पद का स्रोतार्थ · शब्द ":"Source phrase meaning · Words ")+span.firstWord+"–"+span.lastWord);
            page.addView(arabic(span.arabic,28));page.addView(text(this,span.gloss,18,INK));
            caption(page,"Data Quran / Quran.com");
        }
        gap(page,16);caption(page,"Quran "+word.ayahId.replace("Q:","")+" · "+(word.id.contains(":B:")?"Opening word "+word.id.substring(word.id.lastIndexOf(':')+1):"Word "+word.position));
        if(word.hasGloss(language)) {
            String recallLabel="Add word to Recall"+(meaningLanguage.equals(language)?"":" · "+languageName(language));
            gap(page,16);page.addView(button(recallLabel,()->enroll(word.id,word.ayahId)));
            if(!meaningLanguage.equals(language))caption(page,"Recall की चुनी हुई भाषा: "+languageName(language)+"।");
        }else if(!meaningLanguage.equals(language)){
            gap(page,12);caption(page,"Recall की चुनी हुई भाषा "+languageName(language)+" में इस शब्द का अलग अर्थ उपलब्ध नहीं है।");
        }
        if(word.hasGloss(meaningLanguage)) {
            int count=content.occurrences(word.surface);gap(page,16);page.addView(label("OTHER CONTEXTS"));caption(page,"Found in "+count+" places. Recall progress stays separate for each context.");
            for(ContentStore.Word other:content.related(word)) {
                gap(page,8);page.addView(button("Open "+other.ayahId.replace("Q:",""),()->{if(activeDialog!=null)activeDialog.dismiss();Ayah a=content.ayah(other.ayahId);open(a.surah,a.number);}));
            }
        }
        gap(page,16);page.addView(button("My note",()->editNote(word.id)));gap(page,12);
    }
    private void enroll(String target,String context){
        RecallTarget identity=RecallTarget.parse(target);
        if(identity!=null&&(identity.kind==RecallTarget.Kind.WORD||identity.kind==RecallTarget.Kind.PREFATORY_WORD)){
            ContentStore.Word word=content.word(target);
            if(word==null||!word.hasGloss(language)){toast("No individual meaning is available in "+languageName(language));return;}
        }
        Recall.State existing=learning.states(Collections.singleton(target)).get(target);
        if(existing==null||!existing.active)learning.event(target,Recall.Kind.ENROLL,context);
        toast("Saved to Recall");
    }
    private void ayahActions(Ayah a){
        ContentStore.Surah surah=content.surah(a.surah);
        LinearLayout page=sheet("Ayah "+a.surah+":"+a.number,null,surah.name);
        Dialog dialog=activeDialog;
        TextView preview=arabic(a.arabic,28);
        preview.setMaxLines(2);preview.setEllipsize(TextUtils.TruncateAt.END);
        preview.setLineSpacing(0,1f);
        page.addView(preview);gap(page,10);
        boolean saved=learning.bookmarked(a.id),evidenceSelected=selectedEvidence.contains(a.id);
        boolean activeAyah=app!=null&&app.recitationActive&&app.recitationSurah==a.surah&&app.recitationAyah==a.number;
        boolean pausedAyah=activeAyah&&app.recitationPaused;
        String listenTitle=activeAyah?(pausedAyah?"Resume":"Pause"):"Listen";
        String listenIcon=activeAyah&&!pausedAyah?"pause":"play";

        LinearLayout quick=row(this);quick.setGravity(Gravity.CENTER);
        LinearLayout listen=ayahShortcut(listenIcon,listenTitle,()->{if(dialog!=null)dialog.dismiss();toggleReaderPlayback(a);});
        emphasizeAction(listen);
        ayahActionDialog=dialog;ayahActionListen=listen;ayahActionListenId=a.id;
        dialog.setOnDismissListener(d->{if(activeDialog==dialog)activeDialog=null;if(ayahActionDialog==dialog){ayahActionDialog=null;ayahActionListen=null;ayahActionListenId=null;}});
        refreshAyahActionPlaybackUi();
        View bookmark=ayahShortcut(saved?"bookmark-filled":"bookmark",saved?"Saved":"Save",()->{
            boolean nowSaved=learning.toggleBookmark(a.id);updateReaderBookmarkUi(a.id,nowSaved);toast(nowSaved?"Bookmark saved":"Bookmark removed");if(dialog!=null)dialog.dismiss();
        });
        String bookmarkAction=saved?"Remove ayah bookmark":"Save ayah bookmark";
        bookmark.setContentDescription(bookmarkAction);bookmark.setTooltipText(bookmarkAction);
        View share=ayahShortcut("share","Share",()->{if(dialog!=null)dialog.dismiss();shareText(a.arabic+"\n["+a.id+"]\nTanzil Project · https://tanzil.net/");});
        LinearLayout.LayoutParams quickSize=new LinearLayout.LayoutParams(0,-2,1);
        quick.addView(listen,quickSize);
        LinearLayout.LayoutParams bookmarkSize=new LinearLayout.LayoutParams(0,-2,1);bookmarkSize.setMarginStart(dp(this,8));quick.addView(bookmark,bookmarkSize);
        LinearLayout.LayoutParams shareSize=new LinearLayout.LayoutParams(0,-2,1);shareSize.setMarginStart(dp(this,8));quick.addView(share,shareSize);
        page.addView(quick);gap(page,18);

        LinearLayout study=groupedRows(page,"Study",false);
        addGroupRow(study,settingsRow("book","Translations & compare",()->studyAyah(a)));
        addGroupRow(study,settingsRow("text","Word meanings",()->wordList(a)));
        addGroupRow(study,settingsRow("speaker","Reciter & audio",()->audioControls(a)));
        if(app.translations!=null){
            addGroupRow(study,actionRow("speaker","Listen to translation · Device voice",()->{
                stopService(new Intent(this,RecitationService.class));
                if(app.audio!=null)app.audio.stop();
                translationSpeech.speak(app.translations.get(translationId,a.id));
            }));
        }
        gap(page,16);

        LinearLayout practice=groupedRows(page,"Recall",false);
        addGroupRow(practice,actionRow("cards","Save the full ayah",()->{enroll(a.id,a.id);if(dialog!=null)dialog.dismiss();}));
        addGroupRow(practice,settingsRow("plus","Choose a passage",()->choosePhrase(a)));
        if(a.number<surah.count){
            addGroupRow(practice,settingsRow("repeat","Practice next-ayah transition",()->review(RecallTarget.transition(a.id,a.number+1))));
        }
        gap(page,16);

        LinearLayout more=groupedRows(page,"More",false);
        addGroupRow(more,settingsRow("text","My note",()->editNote(a.id)));
        addGroupRow(more,actionRow("copy","Copy ayah",()->{
            ((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText(a.id,a.arabic+"\n["+a.id+"]"));
            toast("Ayah copied");
        }));
        addGroupRow(more,actionRow(evidenceSelected?"check":"plus",evidenceSelected?"Evidence · Selected":"Add to evidence",()->{
            if(selectedEvidence.contains(a.id)){selectedEvidence.remove(a.id);selectionTrace.remove(a.id);toast("Removed from evidence");}
            else{if(selectedEvidence.size()>=50){toast("Select up to 50 ayahs per bundle");return;}selectedEvidence.add(a.id);selectionTrace.put(a.id,selectionOrigin("READER_SELECTION"));toast("Evidence selection: "+selectedEvidence.size());}
            if(dialog!=null)dialog.dismiss();
        }));
        addGroupRow(more,settingsRow("book","Continue from this ayah",()->{if(dialog!=null)dialog.dismiss();open(a.surah,a.number);}));
    }
    private void voiceSearch(){
        if(pendingVoiceScope>=0){toast("Voice search is already open");return;}
        String[] labels={"Arabic","Hindi","Urdu","English"},languages={"ar","hi-IN","ur","en"};
        new AlertDialog.Builder(this).setTitle("Voice search language").setItems(labels,(dialog,which)->{
            new AlertDialog.Builder(this).setTitle("Use your phone's speech service?")
                .setMessage("Your chosen Android speech provider may use internet. You can edit the recognized text before refining your search. This does not assess recitation or Tajweed.")
                .setNegativeButton("Cancel",null).setPositiveButton("Start",(d,w)->{
                    pendingVoiceScope=searchScope;
                    Intent intent=new Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                        .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL,android.speech.RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                        .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE,languages[which])
                        .putExtra(android.speech.RecognizerIntent.EXTRA_PREFER_OFFLINE,true)
                        .putExtra(android.speech.RecognizerIntent.EXTRA_MAX_RESULTS,1)
                        .putExtra(android.speech.RecognizerIntent.EXTRA_PROMPT,"Speak a search phrase");
                    try{startActivityForResult(intent,VOICE_SEARCH);}catch(ActivityNotFoundException|SecurityException e){pendingVoiceScope=-1;toast("No speech service is available. Typed search still works.");}
                }).show();
        }).show();
    }
    private void rememberSearch(boolean hadith,String query,String id){
        if(TextMatch.normalize(query).length()>256){toast("Use up to 256 characters for a saved shortcut");return;}
        new AlertDialog.Builder(this).setTitle("Remember this search match?")
            .setMessage("Save this exact query as your private shortcut to "+id+"? This does not verify the wording or change source text.")
            .setNegativeButton("Cancel",null).setPositiveButton("Remember",(d,w)->{
                try{learning.confirmSearch(hadith?"hadith":"quran",hadith?app.hadith.packHash:content.packHash,query,id);toast("Shortcut saved locally");}
                catch(IllegalArgumentException|IllegalStateException e){toast("This shortcut could not be saved");}
            }).show();
    }
    private void showSearchShortcut(LinearLayout list,boolean hadith,String query){
        String id=learning.confirmedSearch(hadith?"hadith":"quran",hadith?app.hadith.packHash:content.packHash,query);
        if(id.isEmpty())return;
        // Hadith shortcuts are namespaced by the immutable pack hash, so an extra SQLite existence
        // query here only adds UI-thread I/O. Quran coordinates are in-memory and remain cheap to validate.
        if(hadith){if(app.hadith==null)return;}else if(content.ayah(id)==null)return;
        LinearLayout saved=card(list,Surface.Kind.PANEL);saved.addView(label("YOUR CONFIRMED SHORTCUT"));
        caption(saved,"Previously chosen by you · separate from text-match ranking");
        saved.addView(button("Open "+id,()->{if(hadith)hadithRecord(id);else{Ayah a=content.ayah(id);open(a.surah,a.number);}}));
    }
    private static String quranMatchLabel(SearchEngine.Result result){
        return result.reference?"REFERENCE MATCH":result.match.band+(result.meaning?" MEANING MATCH":" TEXT MATCH")+" · "+result.match.matched+" / "+result.match.total+" words";
    }
    private static String quranMatchDescription(SearchEngine.Result result){
        return result.reference?"AYAH REFERENCE":result.match.band+(result.meaning?" MEANING MATCH":" TEXT MATCH")+" · "+result.match.explanation();
    }
    private static String languageName(String language){return "hi".equals(language)?"Hindi":"ur".equals(language)?"Urdu":"en".equals(language)?"English":"bn".equals(language)?"Bangla":"ar".equals(language)?"Arabic":language;}
    private String readingLanguage(){
        TranslationStore.Edition edition=app.translations==null?null:app.translations.edition(translationId);
        return edition==null?language:edition.language;
    }
    private void studyAyah(Ayah a){
        LinearLayout page=sheet("Study · "+a.surah+":"+a.number);
        QuranText original=new QuranText(this,arabicFont,a,content.words(a.id),arabicSize,(word,owner)->wordDetails(word));
        page.addView(original);addTranslation(page,a);gap(page,12);
        page.addView(button("Compare available translations",()->compareTranslations(a)));gap(page,8);
        page.addView(button(learning.pinnedAyahs().contains(a.id)?"Unpin from compare":"Pin for compare",()->{
            if(!learning.togglePin(a.id))toast("Compare up to 10 pinned ayahs");else studyAyah(a);
        }));gap(page,8);
        page.addView(button("Add to collection",()->collectionPicker(a)));gap(page,8);
        page.addView(button("Word-by-word meanings",()->wordList(a)));gap(page,8);
        page.addView(button("My note",()->editNote(a.id)));gap(page,8);
        page.addView(button("Hide · Recall · Reveal",()->review(a.id)));gap(page,8);
        page.addView(button("Copy Arabic + translation",()->{
            TranslationStore.Entry entry=app.translations==null?null:app.translations.get(translationId,a.id);
            String evidence=a.arabic+"\n["+a.id+"]\nTanzil Project · https://tanzil.net/";
            if(entry!=null)evidence+="\n\n"+entry.text+(entry.footnotes.isEmpty()?"":"\n"+entry.footnotes)+"\n"+entry.edition.attribution();
            ((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText(a.id,evidence));toast("Attributed text copied");
        }));gap(page,8);
        page.addView(button("Add to research PDF",()->{
            if(selectedEvidence.size()>=50&&!selectedEvidence.contains(a.id)){toast("Select up to 50 ayahs");return;}
            selectedEvidence.add(a.id);selectionTrace.put(a.id,selectionOrigin("STUDY_SELECTION"));shareResearch(false);
        }));gap(page,8);
        if(app.translations!=null)page.addView(button("Report translation issue · Local draft",()->translationIssue(a)));
    }
    private void compareTranslations(Ayah a){
        LinearLayout page=sheet("Compare translations · "+a.surah+":"+a.number);page.addView(arabic(a.arabic,28));
        if(app.translations==null){caption(page,"No translation pack is installed.");return;}
        for(TranslationStore.Edition edition:app.translations.editions){
            TranslationStore.Entry entry=app.translations.get(edition.id,a.id);
            if(entry==null||!entry.edition.id.equals(edition.id))continue;
            LinearLayout c=card(page,Surface.Kind.PANEL);c.addView(label(languageName(edition.language)));
            TextView text=text(this,entry.text,appearance.translationSize,appearance.translationInk());text.setTextIsSelectable(true);text.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG);c.addView(text);
            caption(c,edition.attribution());if(!entry.footnotes.isEmpty())caption(c,entry.footnotes);
        }
    }
    private void studyLibrary(){
        LinearLayout page=sheet("Study library");page.addView(button("Compare pinned ayahs · "+learning.pinnedAyahs().size(),this::comparePinned));gap(page,12);
        page.addView(label("MY COLLECTIONS"));Map<String,List<String>> collections=learning.collections();
        if(collections.isEmpty())caption(page,"Open an ayah → Study → Add to collection.");
        for(Map.Entry<String,List<String>> collection:collections.entrySet()){
            page.addView(button(collection.getKey()+" · "+collection.getValue().size()+" ayahs",()->{
                LinearLayout list=sheet(collection.getKey());
                for(String id:collection.getValue()){Ayah a=content.ayah(id);if(a==null)continue;
                    list.addView(button(content.surah(a.surah).name+" · "+a.number,()->studyAyah(a)));
                    list.addView(button("Remove "+a.surah+":"+a.number,()->{learning.collect(collection.getKey(),id,false);studyLibrary();}));gap(list,10);
                }
            }));gap(page,8);
        }
    }
    private void collectionPicker(Ayah a){
        LinearLayout page=sheet("Add to collection");
        for(String name:learning.collections().keySet()){page.addView(button(name,()->{try{learning.collect(name,a.id,true);toast("Added to "+name);studyAyah(a);}catch(IllegalArgumentException e){toast(e.getMessage());}}));gap(page,8);}
        EditText name=new EditText(this);name.setTextColor(INK);name.setHintTextColor(MUTED);name.setHint("New collection name");name.setSingleLine(true);name.setFilters(new InputFilter[]{new InputFilter.LengthFilter(64)});page.addView(name);
        page.addView(primary("Create & add ayah",()->{try{learning.collect(name.getText().toString(),a.id,true);hideKeyboard();studyAyah(a);}catch(IllegalArgumentException e){toast(e.getMessage());}}));
    }
    private void comparePinned(){
        LinearLayout page=sheet("Compare pinned ayahs");List<String> pins=learning.pinnedAyahs();
        if(pins.isEmpty()){caption(page,"Pin an ayah from Study to keep it here across app restarts.");return;}
        for(String id:pins){Ayah a=content.ayah(id);if(a==null)continue;LinearLayout c=card(page,Surface.Kind.PANEL);c.addView(label(content.surah(a.surah).name+" · "+a.surah+":"+a.number));c.addView(arabic(a.arabic,28));addTranslation(c,a);c.addView(button("Open study",()->studyAyah(a)));}
        page.addView(button("Clear pins",()->{learning.set("study_pins_v1","[]");comparePinned();}));
    }
    private void translationIssue(Ayah a){
        TranslationStore.Entry entry=app.translations.get(translationId,a.id);if(entry==null)return;
        LinearLayout page=sheet("Translation issue · "+a.surah+":"+a.number);caption(page,entry.edition.attribution());
        caption(page,"Private feedback draft. Saving does not edit the translation or send a message.");
        EditText note=new EditText(this);note.setTextColor(INK);note.setMinLines(3);note.setMaxLines(6);note.setFilters(new InputFilter[]{new InputFilter.LengthFilter(2000)});page.addView(note);
        page.addView(primary("Save local draft",()->{
            try{learning.translationIssue(a.id,entry.edition.id,entry.edition.version,app.translations.packHash,note.getText().toString());hideKeyboard();translationDrafts();}
            catch(IllegalArgumentException e){toast(e.getMessage());}
        }));
    }
    private void translationDrafts(){
        LinearLayout page=sheet("Translation issue drafts");
        try{JSONArray drafts=new JSONArray(learning.get("translation_issues_v1","[]"));if(drafts.length()==0)caption(page,"No local drafts.");
            for(int i=drafts.length()-1;i>=0;i--){JSONObject item=drafts.getJSONObject(i);String text="Translation feedback draft\n"+item.getString("ayah")+" · "+item.getString("edition")+" · v"+item.getString("version")+"\nPack: "+item.getString("pack")+"\n\n"+item.getString("text");
                LinearLayout c=card(page,Surface.Kind.PANEL);caption(c,text);c.addView(button("Share this draft",()->shareText(text)));
            }
        }catch(JSONException e){caption(page,"Drafts could not be read.");}
    }
    private void wordList(Ayah a){
        LinearLayout page=sheet("Word by word · "+a.surah+":"+a.number);
        caption(page,"hi".equals(language)?"हर शब्द के साथ उसके अर्थ का स्रोत दिया है। पूरी आयत का अर्थ अनुवाद में पढ़ें।":"Each word meaning names its source. Read the ayah translation for the complete sentence.");gap(page,12);
        for(ContentStore.Word word:content.words(a.id)) {
            LinearLayout row=Glass.row(this);pad(row,8,10);row.setBackground(Glass.touch(this,Surface.Kind.BUTTON,highContrast));TextView ar=arabic(word.arabic,28);row.addView(ar,new LinearLayout.LayoutParams(0,-2,1));String meaning=word.gloss(language);LinearLayout definition=column(this);definition.addView(text(this,meaning,16,INK));caption(definition,word.glossAttribution(language));row.addView(definition,new LinearLayout.LayoutParams(0,-2,1));row.setContentDescription(word.arabic+". "+meaning+". "+word.glossAttribution(language)+". Open word details");row.setFocusable(true);row.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);wordDetails(word);});Glass.motion(row);page.addView(row);
        }
    }
    private void editNote(String target){
        LinearLayout page=sheet("My note");caption(page,"Private note. It does not change the Quran source text.");
        EditText edit=new EditText(this);edit.setTextColor(INK);edit.setHintTextColor(MUTED);edit.setHint("Write a note or question…");edit.setText(learning.note(target));edit.setMinLines(4);edit.setMaxLines(8);edit.setFilters(new InputFilter[]{new InputFilter.LengthFilter(8000)});page.addView(edit);gap(page,12);
        page.addView(button("Save note",()->{learning.note(target,edit.getText().toString());hideKeyboard();activeDialog.dismiss();toast("Note saved");}));
    }
    private void bookmarks(){
        LinearLayout page=sheet("Bookmarks");List<String> ids=learning.bookmarks();
        if(ids.isEmpty())caption(page,"Tap the bookmark icon on any ayah to save it here.");
        for(String id:ids){Ayah a=content.ayah(id);if(a==null)continue;page.addView(settingsRow("bookmark",content.surah(a.surah).name+" · Ayah "+a.number,()->{activeDialog.dismiss();open(a.surah,a.number);}));gap(page,10);}
    }
    private void map(){
        mainTabHeading("Recall");
        LinearLayout page=scrollBody();pad(page,16,4);
        Map<String,Recall.State> states=learning.states();
        int savedCount=0;
        for(Recall.State state:states.values())if(state.active)savedCount++;
        List<Recall.State> queue=dueQueue();
        LinearLayout summary=card(page,Surface.Kind.HERO);pad(summary,18,17);
        String headline=savedCount==0?"Add your first item":queue.isEmpty()?"Nothing due right now":"Ready to review";
        TextView heading=text(this,headline,23,INK);
        heading.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        summary.addView(heading);gap(summary,5);
        if(savedCount==0){
            caption(summary,"Save a word or ayah from your reading to practice it here.");gap(summary,14);
            LinearLayout add=(LinearLayout)primaryActionChip("plus","Add to Recall",()->chooseRecallItems(false));
            emphasizeAction(add);summary.addView(add,new LinearLayout.LayoutParams(-1,-2));
        }else if(!queue.isEmpty()){
            int ready=queue.size();
            caption(summary,ready+(ready==1?" item":" items")+" in this session");gap(summary,14);
            LinearLayout review=(LinearLayout)primaryActionChip("repeat","Start review",()->{
                List<Recall.State> current=dueQueue();
                if(current.isEmpty())show();else review(current.get(0).target);
            });
            emphasizeAction(review);summary.addView(review,new LinearLayout.LayoutParams(-1,-2));
        }else{
            caption(summary,"You can review any of your saved items below.");
        }

        String timer=app.ambientRunning?AmbientSettings.minutes(this)+" min":"Off";
        if(savedCount==0){
            addGroupRow(groupedRows(page,null,true),settingsRow("clock","Timer · "+timer,this::ambientSettings));
            return;
        }
        LinearLayout controls=row(this);controls.setGravity(Gravity.CENTER_VERTICAL);
        controls.addView(actionChip("plus","Add item",()->chooseRecallItems(false)),new LinearLayout.LayoutParams(0,-2,1));
        LinearLayout.LayoutParams timerSize=new LinearLayout.LayoutParams(0,-2,1);
        timerSize.setMarginStart(dp(this,8));
        controls.addView(actionChip("clock","Timer · "+timer,this::ambientSettings),timerSize);
        page.addView(controls);gap(page,16);

        TextView saved=text(this,"Saved items · "+savedCount,15,INK);
        saved.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        if(Build.VERSION.SDK_INT>=28)saved.setAccessibilityHeading(true);
        page.addView(saved);gap(page,7);
        for(Recall.State state:states.values())if(state.active){
            ContentStore.Word w=content.word(state.target);Ayah a=content.contextFor(state.target);
            if(a==null||!content.hasRecallTarget(state.target))continue;
            LinearLayout c=card(page,Surface.Kind.PANEL);pad(c,16,12);
            AyahTransition transition=content.transition(state.target);
            String reference=content.surah(a.surah).name+" · "+a.number+(transition==null?"":" → "+transition.to.number+" · Transition");
            c.addView(text(this,reference,13,GOLD));
            TextView preview=arabic(transition!=null?transition.ending.text:w==null?firstWords(content.recallText(state.target),5):w.arabic,28);
            preview.setGravity(Gravity.START);preview.setLineSpacing(dp(this,3),.92f);
            c.addView(preview);
            caption(c,state.label()+" · "+dueLabel(state.due));gap(c,10);
            LinearLayout buttons=row(this);buttons.setGravity(Gravity.CENTER_VERTICAL);
            buttons.addView(actionChip("repeat","Review",()->review(state.target)),new LinearLayout.LayoutParams(0,-2,1));
            LinearLayout.LayoutParams pauseSize=new LinearLayout.LayoutParams(dp(this,48),dp(this,48));
            pauseSize.setMarginStart(dp(this,8));
            buttons.addView(iconButton("pause","Pause Recall item · "+reference,()->{
                learning.event(state.target,Recall.Kind.PAUSE,a.id);show();
            }),pauseSize);
            c.addView(buttons);
        }
    }
    private String dueLabel(long due){long delta=due-System.currentTimeMillis(),days=delta/Recall.DAY;return due<=System.currentTimeMillis()?"Due now":delta<Recall.DAY?"Later today":days+" day"+(days==1?"":"s");}
    private String firstWords(String text,int n){String[] a=text.split("\\s+");return String.join(" ",Arrays.copyOfRange(a,0,Math.min(n,a.length)));}
    private List<Recall.State> dueQueue(){
        captureReaderPosition();
        Map<String,Recall.State> states=learning.states();
        String from=readingPosition==null?"Q:"+readerSurah+":"+readerStart:readingPosition.anchorId;
        return Recall.queue(states.values(),content.upcoming(states.values(),from),System.currentTimeMillis(),5);
    }
    private void choosePhrase(Ayah a){
        List<ContentStore.Word> words=new ArrayList<>();for(ContentStore.Word w:content.words(a.id))if(w.position>0)words.add(w);
        if(words.size()<2){toast("Add the full ayah instead");return;}
        LinearLayout page=sheet("Select a passage");caption(page,"Choose the first and last word of the passage you want to practice.");gap(page,16);
        List<String> names=new ArrayList<>();for(ContentStore.Word w:words)names.add(w.position+" · "+w.arabic);
        ArrayAdapter<String> adapter=new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,names);
        page.addView(label("FIRST WORD"));Spinner first=new Spinner(this);first.setAdapter(adapter);page.addView(first);gap(page,12);
        page.addView(label("LAST WORD"));Spinner last=new Spinner(this);last.setAdapter(adapter);last.setSelection(Math.min(2,words.size()-1));page.addView(last);gap(page,18);
        TextView preview=arabic("",32);page.addView(preview);gap(page,16);
        Runnable update=()->{int from=first.getSelectedItemPosition(),to=last.getSelectedItemPosition();
            preview.setText(to>from?content.recallText(RecallTarget.phrase(a.id,words.get(from).position,words.get(to).position)):"Choose at least two consecutive words");};
        AdapterView.OnItemSelectedListener listener=new AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> p,View v,int pos,long id){update.run();}public void onNothingSelected(AdapterView<?> p){}};
        first.setOnItemSelectedListener(listener);last.setOnItemSelectedListener(listener);update.run();
        page.addView(button("Add passage to Recall",()->{
            int from=first.getSelectedItemPosition(),to=last.getSelectedItemPosition();if(to<=from){toast("Choose an end word after the first word");return;}
            String target=RecallTarget.phrase(a.id,words.get(from).position,words.get(to).position);enroll(target,a.id);review(target);
        }));caption(page,"This is a selected passage from the source ayah.");
    }
    private void review(String target){
        RecallTarget identity=RecallTarget.parse(target);if(identity==null)return;
        if(identity.kind==RecallTarget.Kind.TRANSITION){reviewTransition(content.transition(target));return;}
        ContentStore.Word word=content.word(target);Ayah a=content.contextFor(target);String source=content.recallText(target);
        if(a==null||source==null)return;if(word!=null&&!word.hasGloss(language)){toast("hi".equals(language)?"इस शब्द का अलग हिंदी अर्थ अभी उपलब्ध नहीं है।":"An individual meaning is not available yet");return;}
        Recall.State state=learning.states(Collections.singleton(target)).get(target);if(state==null||!state.active){enroll(target,a.id);state=learning.states(Collections.singleton(target)).get(target);}
        boolean phrase=identity.kind==RecallTarget.Kind.PHRASE;
        LinearLayout page=sheet(phrase?"Practice passage":"Recall");caption(page,content.surah(a.surah).name+" · Ayah "+a.number+(phrase?" · Selected passage":""));gap(page,12);
        boolean encoding=word==null&&state.reviews==0;
        String cue=word!=null?source:state.successes>=3?"Recall from memory":firstWords(source,state.successes>=2?1:2)+" …";
        TextView prompt=arabic(encoding?source:cue,word==null?28:40);page.addView(prompt);gap(page,12);
        caption(page,word!=null?"Recall this word meaning in the ayah context.":encoding?"Read once, then hide the text and recall it.":"Use the cue, then reveal the source text.");
        LinearLayout answer=column(this);answer.setVisibility(View.GONE);page.addView(answer);gap(page,14);
        TextView reveal=button(word==null?"Reveal text":"Reveal meaning",()->{});page.addView(reveal);
        if(encoding){reveal.setVisibility(View.GONE);TextView hide=button("Hide & recall",()->{});page.addView(hide);hide.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);prompt.setText(cue);hide.setVisibility(View.GONE);reveal.setVisibility(View.VISIBLE);});}
        reveal.setOnClickListener(v->{
            if(answer.getVisibility()==View.VISIBLE)return;
            v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
            learning.event(target,Recall.Kind.REVEAL,a.id);answer.setVisibility(View.VISIBLE);reveal.setVisibility(View.GONE);
            if(word==null)answer.addView(arabic(source,arabicSize));else{answer.addView(text(this,word.gloss(language),24,INK));caption(answer,word.glossAttribution(language));gap(answer,12);answer.addView(arabic(a.arabic,23));}
            recallRatings(answer,target,a.id);
        });
    }
    private void reviewTransition(AyahTransition edge){
        if(edge==null){toast("This ayah transition is unavailable");return;}
        Recall.State state=learning.states(Collections.singleton(edge.id)).get(edge.id);
        if(state==null||!state.active){enroll(edge.id,edge.from.id);state=learning.states(Collections.singleton(edge.id)).get(edge.id);}
        boolean first=state.reviews==0;
        LinearLayout page=sheet("Ayah transition");
        caption(page,"Recall how the next ayah begins after this ending.");gap(page,16);
        page.addView(label(edge.from.surah+":"+edge.from.number+" · ENDING"));
        page.addView(arabic(edge.ending.text,arabicSize));gap(page,18);
        page.addView(label(edge.to.surah+":"+edge.to.number+" · NEXT AYAH"));
        TextView opening=arabic(edge.opening.text,arabicSize);page.addView(opening);
        opening.setVisibility(first?View.VISIBLE:View.GONE);
        TextView instruction=text(this,first?"Read both once, then hide the next ayah.":"How does the next ayah begin?",15,MUTED);page.addView(instruction);gap(page,14);
        LinearLayout answer=column(this);page.addView(answer);
        TextView reveal=button("Reveal next ayah",()->{});page.addView(reveal);
        if(first){reveal.setVisibility(View.GONE);TextView hide=button("Hide & recall",()->{});page.addView(hide);
            hide.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);opening.setVisibility(View.GONE);hide.setVisibility(View.GONE);reveal.setVisibility(View.VISIBLE);instruction.setText("How does the next ayah begin?");});}
        reveal.setOnClickListener(v->{
            if(reveal.getVisibility()!=View.VISIBLE)return;
            v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
            learning.event(edge.id,Recall.Kind.REVEAL,edge.from.id);opening.setVisibility(View.VISIBLE);reveal.setVisibility(View.GONE);instruction.setVisibility(View.GONE);
            recallRatings(answer,edge.id,edge.from.id);gap(answer,12);
            answer.addView(button("Show both ayahs",()->{
                LinearLayout context=sheet("Both ayahs");
                for(Ayah ayah:new Ayah[]{edge.from,edge.to}){context.addView(label(ayah.surah+":"+ayah.number));context.addView(arabic(ayah.arabic,arabicSize));gap(context,20);}
                context.addView(button("Back to transition",()->review(edge.id)));
            }));
        });
    }
    private void recallRatings(LinearLayout answer,String target,String context){
        gap(answer,16);caption(answer,"How well did you remember before revealing the answer?");gap(answer,14);
        String ratingId=UUID.randomUUID().toString();boolean[] rated={false};Dialog reviewDialog=activeDialog;
        String[] labels={"Again","Hard","Good","Easy"};Recall.Kind[] ratings={Recall.Kind.AGAIN,Recall.Kind.HARD,Recall.Kind.GOOD,Recall.Kind.EASY};
        for(int i=0;i<labels.length;i++){Recall.Kind rating=ratings[i];answer.addView(button(labels[i],()->{
            if(rated[0])return;rated[0]=true;learning.event(ratingId,target,rating,context);reviewDialog.dismiss();
            List<Recall.State> q=dueQueue();
            if(q.isEmpty()){toast("All caught up");show();}else review(q.get(0).target);
        }));gap(answer,8);}
    }

    private TextWatcher watcher(Runnable action){return new TextWatcher(){public void beforeTextChanged(CharSequence s,int start,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){action.run();}public void afterTextChanged(Editable e){}};}
    private void searchScreen(){
        captureReaderPosition();readerScroll=null;restoringReader=null;readerListenButton=null;readerVerses.clear();readerPlayButtons.clear();readerBookmarkButtons.clear();evidenceControls.clear();hidePeek();searching=true;layout.removeAllViews();operationBanner=null;wordAudioReaderButton=null;
        header=row(this);pad(header,16,10);layout.addView(header);header.addView(iconButton("back","Back",this::show));
        TextView title=text(this,"Search Quran & Hadith",20,INK);header.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        header.addView(iconButton("share","Share search results as PDF",()->{
            if(quranHits.isEmpty()&&hadithHits.isEmpty()){toast("Search first, then share results");return;}
            if(quranHits.isEmpty())shareResearch(true);else if(hadithHits.isEmpty())shareResearch(false);
            else new AlertDialog.Builder(this).setTitle("Share results").setItems(new String[]{"Quran results","Hadith results"},(dialog,index)->shareResearch(index==1)).show();
        }));
        operationBanner=button("",this::openOperationStatus);layout.addView(operationBanner);refreshOperationUi();
        LinearLayout fieldContainer=column(this);pad(fieldContainer,20,0);layout.addView(fieldContainer);
        EditText query=new EditText(this);query.setTextColor(INK);query.setHintTextColor(MUTED);query.setTextSize(17);
        query.setHint(searchScope==UnifiedQuery.HADITH?(app.hadith==null?"Arabic Hadith text or collection/reference":app.hadith.searchHint()):"Paste any remembered text · Arabic, Hindi, Hinglish, English or reference");query.setMinLines(1);query.setMaxLines(4);
        query.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE);query.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG);
        // Do not truncate pasted remembered text. LongQuery keeps retrieval work bounded instead.
        pad(query,16,8);query.setBackground(new Surface(this,Surface.Kind.PANEL,highContrast));fieldContainer.addView(query,new LinearLayout.LayoutParams(-1,-2));
        gap(fieldContainer,8);LinearLayout chips=row(this);String[] scopes={"All","Quran","Hadith"};
        final TextView[] scopeChips=new TextView[scopes.length];final Runnable[] rerunSearch={null};
        for(int i=0;i<scopes.length;i++){
            final int scope=i;TextView chip=button((searchScope==i?"✓ ":"")+scopes[i],()->{
                if(searchScope==scope)return;
                searchScope=scope;
                query.setHint(searchScope==UnifiedQuery.HADITH?(app.hadith==null?"Arabic Hadith text or collection/reference":app.hadith.searchHint()):"Paste any remembered text · Arabic, Hindi, Hinglish, English or reference");
                for(int j=0;j<scopeChips.length;j++)if(scopeChips[j]!=null){
                    boolean selected=searchScope==j;scopeChips[j].setText((selected?"✓ ":"")+scopes[j]);
                    scopeChips[j].setSelected(selected);scopeChips[j].setContentDescription(scopes[j]+(selected?", selected":""));
                }
                Runnable rerun=rerunSearch[0];if(rerun!=null)rerun.run();
            });
            boolean selected=searchScope==i;chip.setSelected(selected);chip.setContentDescription(scopes[i]+(selected?", selected":""));
            scopeChips[i]=chip;chips.addView(chip,new LinearLayout.LayoutParams(0,-2,1));
        }
        fieldContainer.addView(chips);gap(fieldContainer,8);View voice=actionChip("mic","Voice search",this::voiceSearch);fieldContainer.addView(voice,new LinearLayout.LayoutParams(-1,-2));
        body=column(this);layout.addView(body,new LinearLayout.LayoutParams(-1,0,1));LinearLayout results=scrollBody();
        LinearLayout searchState=row(this);searchProgress=premiumSpinner();searchProgress.setVisibility(View.GONE);
        LinearLayout.LayoutParams progressSize=new LinearLayout.LayoutParams(dp(this,22),dp(this,22));progressSize.setMarginEnd(dp(this,10));searchState.addView(searchProgress,progressSize);
        TextView status=text(this,"Search offline, with or without Arabic vowel marks.",14,MUTED);searchState.addView(status,new LinearLayout.LayoutParams(0,-2,1));
        results.addView(searchState);gap(results,12);
        LinearLayout list=column(this);results.addView(list);
        Runnable run=()->{
            String nextQuery=query.getText().toString();boolean sameHadithQuery=nextQuery.equals(hadithQuery);
            searchQuery=nextQuery;if(!sameHadithQuery)selectedHadith.clear();hadithQuery=searchQuery;quranHits.clear();hadithHits.clear();hadithTotal=0;
            evidenceControls.clear();list.removeAllViews();
            int generation=searchGeneration.incrementAndGet();cancelSearchWork();if(debounce!=null)ui.removeCallbacks(debounce);
            String q=searchQuery.trim();if(q.isEmpty()){setSearchBusy(false);status.setText("Search offline, with or without Arabic vowel marks.");return;}
            setSearchBusy(true);status.setText("Searching offline…");
            debounce=()->{
                if(searchGeneration.get()!=generation||isDestroyed()||!searching)return;
                UnifiedQuery intent=UnifiedQuery.parse(q,searchScope);
                String scope=intent.hadithQuery.collectionId!=null||intent.hadithQuery.sahihCollections?" · "+intent.hadithQuery.scopeLabel():"";
                String correction=intent.hadithQuery.corrected?" · Book-name spelling adjusted":"";
                status.setText("Searching offline"+scope+"…");
                LinearLayout quranList=column(this),hadithList=column(this);list.addView(quranList);list.addView(hadithList);
                final CancellationSignal signal=beginSearch(generation,status);
                final String resultTranslationId=translationId;
                pendingCorpora=(intent.quran?1:0)+(intent.hadith?1:0);pendingSearchJobs=pendingCorpora;
                Runnable finished=()->{
                    if(searchGeneration.get()!=generation||signal.isCanceled())return;
                    if(--pendingSearchJobs==0)finishSearch(signal);
                    if(--pendingCorpora==0){status.setText("Offline results"+scope+correction);}
                    else status.setText("Results arriving · Searching remaining collection…");
                };
                if(intent.hadith)searchTask=app.searchWorker.submit(()->{
                    try {
                        HadithStore.SearchPage result=app.hadith==null?null:app.hadith.searchPage(q,50,0,signal);
                        Map<String,HadithCardMeta> metadata=result==null?Collections.emptyMap():prepareHadithCards(result,signal);
                        ui.post(()->{if(isDestroyed()||!searching||signal.isCanceled()||searchGeneration.get()!=generation)return;
                            hadithList.addView(label("HADITH"));
                            if(result==null){
                                if(app.hadithLoading)hadithList.addView(premiumLoading("Opening Hadith Library","Search will continue automatically."));
                                else if(app.hadithLoadError!=null)caption(hadithList,"The local Hadith pack could not be opened. Restart the app and try again.");
                                else caption(hadithList,"A local Hadith pack is not installed.");
                            }
                            else {TextView hs=text(this,"",13,MUTED);hadithList.addView(hs);gap(hadithList,8);
                                LinearLayout matches=column(this);hadithList.addView(matches);appendHadithResults(q,result,metadata,generation,matches,hs);}
                            finished.run();
                        });
                    }catch(CancellationException|OperationCanceledException ignored){}catch(Exception error){
                        android.util.Log.w("AarisSearch","Hadith search failed",error);
                        ui.post(()->{if(!isDestroyed()&&searching&&!signal.isCanceled()&&searchGeneration.get()==generation){caption(hadithList,"Hadith search could not finish. Please try again.");finished.run();}});
                    }
                });
                if(intent.quran)quranSearchTask=app.quranSearchWorker.submit(()->{
                    try {
                        final SearchEngine.Response result=app.searchIndex().search(intent.quranText,6236);
                        int firstEnd=Math.min(50,result.results.size());
                        Map<String,TranslationStore.Entry> displayTranslations=prepareQuranTranslations(result,0,firstEnd,resultTranslationId);
                        ui.post(()->{if(isDestroyed()||!searching||signal.isCanceled()||searchGeneration.get()!=generation)return;
                            quranList.addView(label("QURAN"));TextView qs=text(this,result.results.isEmpty()?"No Quran match in the installed evidence. Try another wording or a reference.":"",13,MUTED);quranList.addView(qs);gap(quranList,8);
                            showSearchShortcut(quranList,false,q);
                            if(result.fragments!=null)showFragments(quranList,result,query);
                            appendQuranResults(quranList,result,0,qs,displayTranslations,generation);finished.run();
                        });
                    }catch(CancellationException ignored){}catch(Exception error){
                        android.util.Log.w("AarisSearch","Quran search failed",error);
                        ui.post(()->{if(!isDestroyed()&&searching&&!signal.isCanceled()&&searchGeneration.get()==generation){caption(quranList,"Quran search could not finish. Please try again.");finished.run();}});
                    }
                });
            };ui.postDelayed(debounce,220);
        };
        rerunSearch[0]=run;activeSearchRefresh=run;
        query.addTextChangedListener(watcher(run));query.setText(searchQuery);query.setSelection(query.length());
    }
    private Map<String,TranslationStore.Entry> prepareQuranTranslations(SearchEngine.Response response,int offset,int end,String edition){
        if(app.translations==null||offset>=end)return Collections.emptyMap();
        List<String> ids=new ArrayList<>();for(SearchEngine.Result result:response.results.subList(offset,end))ids.add(result.ayah.id);
        return app.translations.get(edition,ids);
    }
    private void loadQuranResults(LinearLayout list,SearchEngine.Response response,int offset,TextView status,int generation,TextView more){
        if(searchGeneration.get()!=generation||offset>=response.results.size())return;
        final int end=Math.min(offset+50,response.results.size());final String edition=translationId;
        setSearchBusy(true);status.setText("Loading more Quran matches…");
        if(more!=null&&more.isAttachedToWindow()){more.setEnabled(false);more.setText("Loading 50 more Quran matches…");}
        quranSearchTask=app.quranSearchWorker.submit(()->{
            try{
                Map<String,TranslationStore.Entry> translations=prepareQuranTranslations(response,offset,end,edition);
                ui.post(()->{if(isDestroyed()||!searching||searchGeneration.get()!=generation)return;
                    if(more!=null&&more.getParent() instanceof ViewGroup)((ViewGroup)more.getParent()).removeView(more);
                    appendQuranResults(list,response,offset,status,translations,generation);
                });
            }catch(CancellationException ignored){ui.post(()->{
                if(!isDestroyed()&&searching&&searchGeneration.get()==generation&&more!=null&&more.isAttachedToWindow()){
                    more.setEnabled(true);more.setText("Show 50 more matches");
                }
            });}catch(Exception error){
                android.util.Log.w("AarisSearch","Quran result page could not load",error);
                ui.post(()->{if(!isDestroyed()&&searching&&searchGeneration.get()==generation){
                    setSearchBusy(false);
                    if(more!=null&&more.isAttachedToWindow()){more.setEnabled(true);more.setText("Show 50 more matches");}
                    status.setText("Could not load more Quran matches. Retry below.");
                }});
            }
        });
    }
    private void appendQuranResults(LinearLayout list,SearchEngine.Response response,int offset,TextView status,Map<String,TranslationStore.Entry> translations,int generation){
        int end=Math.min(offset+50,response.results.size());
        if(offset<end)quranHits.addAll(response.results.subList(offset,end));
        appendQuranBatch(list,response,offset,end,status,translations,generation);
    }
    private void appendQuranBatch(LinearLayout list,SearchEngine.Response response,int cursor,int end,TextView status,Map<String,TranslationStore.Entry> translations,int generation){
        if(isDestroyed()||!searching||searchGeneration.get()!=generation)return;
        int batchEnd=Math.min(cursor+SEARCH_RENDER_BATCH,end);
        for(SearchEngine.Result result:response.results.subList(cursor,batchEnd)){
            LinearLayout c=card(list,Surface.Kind.PANEL);c.addView(label(quranMatchLabel(result)));gap(c,8);
            Ayah a=result.ayah;c.addView(text(this,content.surah(a.surah).name+" · "+a.surah+":"+a.number,18,INK));gap(c,10);c.addView(arabic(a.arabic,25));gap(c,12);
            renderTranslation(c,translations.get(a.id));caption(c,String.join(" · ",result.reasons));gap(c,14);c.addView(evidenceActions(a,retrievalTrace(response,result)));
            c.addView(button("Remember this match",()->rememberSearch(false,response.query,a.id)));
        }
        if(batchEnd<end){status.setText("Showing "+batchEnd+" of "+response.results.size()+"…");list.postOnAnimation(()->appendQuranBatch(list,response,batchEnd,end,status,translations,generation));return;}
        if(pendingSearchJobs==0)setSearchBusy(false);
        if(!response.results.isEmpty())status.setText("COORDINATE".equals(response.intent)?end+" reference result":end+" of "+response.results.size()+" matches · High → Medium → Low");
        if(end<response.results.size()){TextView more=button("Show 50 more matches",()->{});list.addView(more);more.setOnClickListener(v->{v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);loadQuranResults(list,response,end,status,generation,more);});}
    }
    private LinearLayout evidenceActions(Ayah ayah,JSONObject trace){
        LinearLayout actions=row(this);actions.addView(button("Open Ayah",()->open(ayah.surah,ayah.number)),new LinearLayout.LayoutParams(0,-2,1));
        TextView select=button(selectedEvidence.contains(ayah.id)?"Selected ✓":"Evidence +",()->{});
        evidenceControls.computeIfAbsent(ayah.id,k->new ArrayList<>()).add(select);
        select.setOnClickListener(v->{
            v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
            if(selectedEvidence.contains(ayah.id)){selectedEvidence.remove(ayah.id);selectionTrace.remove(ayah.id);select.setText("Evidence +");}
            else if(selectedEvidence.size()<50){selectedEvidence.add(ayah.id);selectionTrace.put(ayah.id,trace);select.setText("Selected ✓");}
            else toast("Select up to 50 ayahs per bundle");
            refreshEvidenceControls();
        });
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMarginStart(dp(this,8));actions.addView(select,p);return actions;
    }
    private void refreshEvidenceControls(){for(Map.Entry<String,List<TextView>> entry:evidenceControls.entrySet())for(TextView view:entry.getValue())view.setText(selectedEvidence.contains(entry.getKey())?"Selected ✓":"Evidence +");}
    private void showFragments(LinearLayout list,SearchEngine.Response response,EditText query){
        FragmentSearch.Report report=response.fragments;LinearLayout summary=card(list,Surface.Kind.HERO);
        summary.addView(label("SOURCES FOR SEPARATE FRAGMENTS"));gap(summary,10);
        caption(summary,report.matchedTokens+" / "+report.totalTokens+" words were found in consecutive source fragments. Do not combine them into one ayah or treat them as one verified quote.");
        if(!report.unmatched.isEmpty()){
            gap(summary,14);summary.addView(label("THIS FRAGMENT WAS NOT FOUND"));
            for(SourceText.Range gap:report.unmatched)summary.addView(arabic(gap.text,24));
            caption(summary,"These words were not removed or silently corrected during matching.");
        }
        int number=0;
        for(FragmentSearch.Fragment fragment:report.fragments){
            LinearLayout c=card(list,Surface.Kind.PANEL);c.addView(label("FRAGMENT "+(++number)+" · YOU ENTERED"));c.addView(arabic(fragment.query.text,24));gap(c,10);
            caption(c,"Found at "+fragment.totalOccurrences+" source locations · Text match ignores reading marks");gap(c,12);
            for(FragmentSearch.Hit hit:fragment.alternatives){
                c.addView(label(content.surah(hit.ayah.surah).name+" · "+hit.ayah.surah+":"+hit.ayah.number));
                c.addView(arabic(hit.source.text,27));caption(c,"Exact source fragment; open the full ayah for context.");gap(c,10);
                c.addView(evidenceActions(hit.ayah,fragmentTrace(response,fragment,hit)));gap(c,18);
            }
            if(fragment.totalOccurrences>fragment.alternatives.size())caption(c,"Showing the first "+fragment.alternatives.size()+" source locations; none is assumed to be the intended original source.");
            c.addView(button("Search only this fragment",()->{query.setText(fragment.query.text);query.setSelection(query.length());}));
        }
        if(!response.results.isEmpty()){list.addView(label("RELATED RESULTS FOR THE FULL QUERY"));gap(list,12);}
    }
    private void settings(){
        LinearLayout page=sheet("Reading settings");Dialog settingsDialog=activeDialog;
        settingsDialog.setOnDismissListener(d->{if(activeDialog==settingsDialog){activeDialog=null;show();}});

        page.addView(settingsRow("settings","Appearance",this::appearanceStudio));gap(page,9);
        page.addView(settingsRow("text","Translation",this::translationSettings));gap(page,12);

        page.addView(label("ARABIC SIZE"));gap(page,6);
        ArabicText sample=arabic(content.ayah("Q:1:1").arabic,arabicSize);page.addView(sample);
        SeekBar slider=new SeekBar(this);slider.setMax(22);slider.setProgress((int)arabicSize-24);page.addView(slider);
        slider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onProgressChanged(SeekBar s,int p,boolean user){arabicSize=24+p;sample.setTextSize(arabicSize);}
            public void onStartTrackingTouch(SeekBar s){}
            public void onStopTrackingTouch(SeekBar s){learning.set("arabic_size",""+arabicSize);appearance.arabicSize=(int)arabicSize;appearance.save(MainActivity.this);}
        });
        gap(page,12);page.addView(label("WORD MEANING LANGUAGE"));gap(page,8);
        LinearLayout langs=row(this);
        for(String lang:new String[]{"hi","ur","en"}){
            String name=lang.equals("hi")?"हिन्दी":lang.equals("ur")?"اردو":"English";boolean current=language.equals(lang);
            TextView b=button(name+(current?" ✓":""),()->{language=lang;learning.set("language",lang);settings();});
            b.setSelected(current);b.setContentDescription(name+(current?", selected":""));langs.addView(b,new LinearLayout.LayoutParams(0,-2,1));
        }
        page.addView(langs);gap(page,14);

        Switch contrast=new Switch(this);contrast.setText("High contrast");contrast.setTextColor(INK);contrast.setChecked(highContrast);contrast.setMinHeight(dp(this,48));page.addView(contrast);
        contrast.setOnCheckedChangeListener((b,v)->updateHighContrast(v));
        gap(page,12);

        page.addView(settingsRow("moon","Focus mode",()->{quietReader=true;tab=1;reading=true;settingsDialog.dismiss();}));gap(page,9);
        page.addView(settingsRow("speaker","Quran audio",()->{
            Ayah current=content.ayah(readingPosition==null?"Q:"+readerSurah+":"+readerStart:readingPosition.anchorId);
            if(current==null)current=content.ayah("Q:"+readerSurah+":"+readerStart);
            audioControls(current);
        }));gap(page,9);
        page.addView(settingsRow("clock","Set timer",this::ambientSettings));gap(page,9);
        page.addView(settingsRow("share","Open in other apps",()->{if(app.ambientRunning){settingsDialog.dismiss();openOtherApps();}else ambientSettings();}));gap(page,12);

        page.addView(settingsRow("book","Sources & licenses",this::sources));gap(page,9);
        page.addView(settingsRow("download","Export backup",this::backup));gap(page,9);
        page.addView(settingsRow("cards","Restore backup",this::restorePicker));gap(page,9);
        page.addView(settingsRow("bookmark","Study & collections",this::studyLibrary));gap(page,9);
        page.addView(settingsRow("copy","Translation drafts",this::translationDrafts));gap(page,9);
        page.addView(actionRow("close","Clear search history",()->new AlertDialog.Builder(this).setTitle("Clear search history?")
            .setMessage("Only your confirmed search shortcuts will be removed.").setNegativeButton("Cancel",null)
            .setPositiveButton("Clear",(d,w)->{learning.clearSearchShortcuts();toast("Search history cleared");}).show()));gap(page,12);

        page.addView(primary("Done",settingsDialog::dismiss));
    }
    private void sources(){
        LinearLayout page=sheet("Sources & integrity");caption(page,content.sources());gap(page,16);
        String alignmentStatus=content.unmappedAyahCount==0?"All ayahs have source-aligned word or phrase records.":"Imported word meanings are withheld for "+content.unmappedAyahCount+" ayahs where source alignment could not be verified.";
        caption(page,"Quran: 114 surahs / 6,236 ayahs. Original text checksum verified. Word meanings identify authored Aaris Hindi or the imported source; source phrase meanings keep their full Arabic scope. Independent scholarly review is still pending. "+alignmentStatus);gap(page,12);
        if(content.audioDeferredTextAlignedWords>0){caption(page,content.audioDeferredTextAlignedWords+" source-aligned words are intentionally excluded from the pinned word-audio v1 identity until replacement audio is published.");gap(page,12);}
        if(app.wordAudio!=null){
            final QuranAudioStore audioStore=app.wordAudio;
            TextView audioStatus=text(this,"Checking local word-audio status…",12,MUTED);page.addView(audioStatus);
            try{
                app.audioStatusWorker.execute(()->{
                    QuranAudioStore.InstallationSummary summary=null;RuntimeException failure=null;
                    try{summary=audioStore.installationSummary();}catch(RuntimeException e){failure=e;}
                    final QuranAudioStore.InstallationSummary result=summary;final RuntimeException error=failure;
                    ui.post(()->{
                        if(isDestroyed()||isFinishing()||!audioStatus.isAttachedToWindow())return;
                        if(error!=null){audioStatus.setText("Word pronunciation status could not be checked.");return;}
                        audioStatus.setText("Word pronunciation: "+result.installed+"/114 Surahs locally installed · "+audioStore.attribution()+". Audio is fetched only after your Download action; installed Surahs replay without network access.");
                    });
                });
            }catch(RejectedExecutionException rejected){audioStatus.setText("Word pronunciation status could not be checked.");}
        }else caption(page,"Word pronunciation storage is not available yet.");
        gap(page,12);
        caption(page,"This is a non-commercial preview. Imported gloss data is not cleared for a paid app, subscription, or advertising.");gap(page,14);
        for(String[] item:new String[][]{{"Tanzil notice","licenses/TANZIL.txt"},{"Word meanings license","licenses/DATA-QURAN.txt"},{"Amiri Quran font license","licenses/AMIRI-OFL.txt"},{"Amiri Naskh font license","licenses/AMIRI-TEXT-OFL.txt"},{"Extra Arabic fonts license","licenses/EXTRA-ARABIC-FONTS-OFL.txt"},{"Extra Arabic fonts sources","licenses/EXTRA-ARABIC-FONTS-SOURCES.txt"}}){page.addView(button(item[0],()->{LinearLayout p=sheet(item[0]);try{TextView v=text(this,ContentStore.asset(this,item[1]),12,MUTED);v.setTextIsSelectable(true);p.addView(v);}catch(IOException e){caption(p,"License file unavailable");}}));gap(page,8);}
        page.addView(button("Tanzil source website",()->openWebsite(Uri.parse("https://tanzil.net/"))));gap(page,10);
        if(app.translations!=null){for(TranslationStore.Edition edition:app.translations.editions)caption(page,edition.attribution()+"\n"+edition.description);caption(page,app.translations.notice);}
        caption(page,RecitationDownloads.ATTRIBUTION);
        caption(page,"Pack SHA-256\n"+content.packHash+"\nScheduler: "+Recall.VERSION+"\nSearch: "+SearchEngine.VERSION);
    }
    private void hideKeyboard(){View view=getCurrentFocus();if(view!=null)((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(view.getWindowToken(),0);}
    private void shareText(String text){Intent share=new Intent(Intent.ACTION_SEND);share.setType("text/plain");share.putExtra(Intent.EXTRA_TEXT,text);startActivity(Intent.createChooser(share,"Share"));}
    private static String exportFailure(String prefix,Exception error){
        String detail=error==null?null:error.getMessage();
        return detail==null||detail.trim().isEmpty()?prefix:prefix+": "+detail;
    }
    private void stagePreparedExport(String name,String type,byte[] bytes,String failurePrefix){
        try{String token=app.exports.stage(bytes);app.publishPreparedExport(token,name,type);}
        catch(Exception error){app.publishPreparedExportFailure(exportFailure(failurePrefix,error));}
    }
    private void deliverPreparedExportResult(){
        if(!resumed||app==null||isDestroyed()||isFinishing())return;
        QuranApp.PreparedExportResult result=app.takePreparedExportResult();if(result==null)return;
        if(result.error!=null){toast(result.error);return;}
        if(!ExportStaging.validToken(result.token)||result.name==null||result.type==null){
            if(ExportStaging.validToken(result.token))app.io.execute(()->discardExport(result.token));
            toast("Export could not be prepared. Try again.");return;
        }
        pendingExport=result.token;
        Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType(result.type);intent.putExtra(Intent.EXTRA_TITLE,result.name);
        try{startActivityForResult(intent,EXPORT);}
        catch(ActivityNotFoundException e){String token=pendingExport;pendingExport=null;app.io.execute(()->discardExport(token));toast("No document picker is available to save this file");}
    }
    private void discardExport(String token){if(token!=null)try{app.exports.discard(token);}catch(IOException ignored){}}
    private boolean beginExport(){
        if(pendingExport!=null||app.exportWriteBusy.get()||!app.exportPrepareBusy.compareAndSet(false,true)){toast("Finish the current export first");return false;}
        app.notifyOperationChanged();return true;
    }
    private void backup(){
        if(!beginExport())return;
        try{app.io.execute(()->{
            try{byte[] data=learning.backup().toString(2).getBytes(StandardCharsets.UTF_8);stagePreparedExport("Aaris-Quran-learning.json","application/json",data,"Backup could not be prepared");}
            catch(Exception error){app.publishPreparedExportFailure(exportFailure("Backup could not be created",error));}
        });}catch(RejectedExecutionException rejected){app.publishPreparedExportFailure("Backup could not start. Try again.");}
    }
    private static String restoreFailure(Exception error){
        String detail=error==null?null:error.getMessage();
        return detail==null||detail.trim().isEmpty()?"Backup is not valid":"Backup is not valid: "+detail;
    }
    private void deliverRestoreImportResult(){
        if(!resumed||app==null||content==null||isDestroyed()||isFinishing())return;
        QuranApp.RestoreImportResult result=app.peekRestoreImportResult();if(result==null)return;
        if(result.error!=null){if(app.clearRestoreImportResult(result))toast(result.error);return;}
        if(result.backup==null){if(app.clearRestoreImportResult(result))toast("Backup could not be prepared. Try again.");return;}
        Dialog current=restorePrompt;if(current!=null&&current.isShowing())return;
        AlertDialog prompt=new AlertDialog.Builder(this).setTitle("Restore learning history?")
            .setMessage(result.count+" history events will be merged. Existing history and notes will not be deleted.")
            .setNegativeButton("Not now",(d,w)->app.clearRestoreImportResult(result))
            .setPositiveButton("Merge",(d,w)->{
                if(!app.clearRestoreImportResult(result))return;
                try{app.io.execute(()->{try{
                    app.learning.restore(result.backup,app.content);
                    ui.post(()->{if(!isDestroyed()&&!isFinishing()){toast("Learning history restored");show();}});
                }catch(Exception error){ui.post(()->{if(!isDestroyed()&&!isFinishing())toast("Restore failed; existing data is safe");});}});}
                catch(RejectedExecutionException rejected){toast("Restore could not start. Try again.");}
            }).create();
        restorePrompt=prompt;prompt.setOnDismissListener(d->{if(restorePrompt==prompt)restorePrompt=null;});prompt.show();
    }
    private void restorePicker(){Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType("application/json");try{startActivityForResult(intent,IMPORT);}catch(ActivityNotFoundException e){toast("No document picker is available to open the backup");}}
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(request==VOICE_SEARCH){
            int scope=pendingVoiceScope;pendingVoiceScope=-1;
            if(result!=RESULT_OK||data==null||scope<UnifiedQuery.ALL||scope>UnifiedQuery.HADITH)return;
            ArrayList<String> candidates=data.getStringArrayListExtra(android.speech.RecognizerIntent.EXTRA_RESULTS);
            if(candidates==null||candidates.isEmpty())return;
            String heard=candidates.get(0);if(heard==null||heard.trim().isEmpty())return;
            app.ready(()->{if(isDestroyed()||isFinishing()||content==null)return;
                searchScope=scope;searchQuery=heard;searchScreen();
            });
            return;
        }
        if(request==OVERLAY_PERMISSION){if(pendingAmbient&&Settings.canDrawOverlays(this))beginAmbient();else {pendingAmbient=false;openOtherAppsAfterAmbientStart=false;toast("Overlay permission is needed for cards over other apps");}return;}
        if(result!=RESULT_OK||data==null||data.getData()==null){if(request==EXPORT){String token=pendingExport;pendingExport=null;app.io.execute(()->discardExport(token));}return;}Uri uri=data.getData();
        if(request==EXPORT){String token=pendingExport;pendingExport=null;if(token==null){toast("Start the export again");return;}app.exportWriteBusy.set(true);app.notifyOperationChanged();app.io.execute(()->{
            String message="File was not saved; start the export again";
            try{
                try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null)throw new IOException();app.exports.copyTo(token,out);}
                message="File saved";
            }catch(Exception ignored){}
            finally{discardExport(token);app.exportWriteBusy.set(false);app.notifyOperationChanged();}
            String resultMessage=message;ui.post(()->{if(!isDestroyed()&&!isFinishing())toast(resultMessage);});
        });}
        if(request==IMPORT){
            try{app.io.execute(()->{try{
                ByteArrayOutputStream out=new ByteArrayOutputStream();try(InputStream in=app.getContentResolver().openInputStream(uri)){if(in==null)throw new IOException();byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1){if(out.size()+n>ExportStaging.MAX_BYTES)throw new IOException("Backup is larger than 64 MiB");out.write(b,0,n);}}
                JSONObject backup=new JSONObject(out.toString("UTF-8"));int count=app.learning.validateBackup(backup,app.content);
                app.publishRestoreImport(backup,count);
            }catch(Exception error){app.publishRestoreImportFailure(restoreFailure(error));}});}
            catch(RejectedExecutionException rejected){app.publishRestoreImportFailure("Backup could not be read. Try again.");}
        }
    }
    @Override public void onBackPressed(){if((activeLinkedTranslation!=null&&activeLinkedTranslation.hasSelection())||overlay.getChildCount()>0){hidePeek();return;}if(searching){searchGeneration.incrementAndGet();cancelSearchWork();show();return;}if(quietReader){quietReader=false;show();return;}if(tab==1&&reading){reading=false;show();return;}if(tab!=1){tab=1;reading=true;show();return;}super.onBackPressed();}

    private JSONObject selectionOrigin(String origin){
        try{return new JSONObject().put("selection_origin",origin);}catch(JSONException e){throw new IllegalStateException(e);}
    }
    private JSONObject retrievalTrace(SearchEngine.Response response,SearchEngine.Result result){
        try{
            JSONArray variants=new JSONArray();for(SearchEngine.Variant v:response.variants)variants.put(new JSONObject()
                .put("original",v.original).put("safe",v.safe).put("tolerant",v.tolerant).put("origin",v.origin.name()).put("normalization_cost",v.normalizationCost));
            JSONObject trace=new JSONObject().put("selection_origin","SEARCH").put("engine",SearchEngine.VERSION)
                .put("query",response.query).put("intent",response.intent).put("query_variants",variants)
                .put("matched_variants",new JSONArray(result.matchedVariants)).put("strength",result.strength.name())
                .put("reference_lookup",result.reference).put("reasons",new JSONArray(result.reasons)).put("transformation_cost",result.transformationCost);
            if(!result.reference)trace.put("match_band",result.match.band.name()).put("matched_words",result.match.matched).put("query_words",result.match.total);
            return trace.put("counts",new JSONObject(response.trace));
        }catch(JSONException e){throw new IllegalStateException(e);}
    }
    private JSONObject sourceRange(SourceText.Range range)throws JSONException{
        return new JSONObject().put("start_cp",range.start).put("end_cp",range.end).put("text",range.text);
    }
    private JSONObject fragmentTrace(SearchEngine.Response response,FragmentSearch.Fragment fragment,FragmentSearch.Hit hit){
        try{
            JSONArray unmatched=new JSONArray();for(SourceText.Range range:response.fragments.unmatched)unmatched.put(sourceRange(range));
            return new JSONObject().put("selection_origin","SEARCH_FRAGMENT").put("engine",SearchEngine.VERSION)
                .put("query",response.query).put("fragment_query",response.fragments.query).put("query_origin","USER")
                .put("strength","EXACT_FRAGMENT_ONLY").put("whole_query_matched",false)
                .put("query_range",sourceRange(fragment.query)).put("source_range",sourceRange(hit.source))
                .put("source_id",hit.ayah.id).put("source_sha256",hit.ayah.sha256)
                .put("total_occurrences",fragment.totalOccurrences).put("unmatched",unmatched)
                .put("normalization","safe; reading marks ignored; original spans preserved").put("counts",new JSONObject(response.trace));
        }catch(JSONException e){throw new IllegalStateException(e);}
    }

    private void deliverResearchPdfResult(){
        if(!resumed||app==null||isDestroyed()||isFinishing())return;
        QuranApp.ResearchPdfResult result=app.takeResearchPdfResult();if(result==null)return;
        if(result.error!=null){toast(result.error);return;}
        if(result.uri==null){toast("PDF could not be prepared. Try again.");return;}
        Intent intent=new Intent(Intent.ACTION_SEND).setType("application/pdf").putExtra(Intent.EXTRA_STREAM,result.uri).putExtra(Intent.EXTRA_TEXT,result.prompt);
        intent.setClipData(ClipData.newRawUri("Aaris research PDF",result.uri));intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try{startActivity(Intent.createChooser(intent,"Share research PDF"));}
        catch(ActivityNotFoundException e){ResearchFiles.discard(getApplicationContext(),result.uri);toast("No PDF receiving app is installed");}
    }
    private void resolveHadithResearchSelection(List<HadithStore.Hit> loaded){
        HadithStore store=app.hadith;if(store==null){toast("Hadith Library is not available");return;}
        LinkedHashSet<String> selected=new LinkedHashSet<>(selectedHadith);if(selected.isEmpty()){shareResearch(true,loaded);return;}
        LinkedHashMap<String,HadithStore.Hit> loadedById=new LinkedHashMap<>();
        for(HadithStore.Hit hit:loaded)if(selected.contains(hit.record.id))loadedById.put(hit.record.id,hit);
        List<String> missing=new ArrayList<>();for(String id:selected)if(!loadedById.containsKey(id))missing.add(id);
        if(missing.isEmpty()){List<HadithStore.Hit> ordered=new ArrayList<>();for(String id:selected)ordered.add(loadedById.get(id));shareResearch(true,ordered);return;}

        int generation=beginHadithBrowse();LinearLayout loading=sheet("Share research PDF");
        loading.addView(premiumLoading("Restoring selected Hadith","Loading selected source records from the verified local pack…"));
        try{
            hadithBrowseTask=app.hadithBrowseWorker.submit(()->{
                try{
                    List<HadithStore.Record> records=store.records(missing);
                    LinkedHashMap<String,HadithStore.Record> restored=new LinkedHashMap<>();for(HadithStore.Record record:records)restored.put(record.id,record);
                    List<HadithStore.Hit> resolved=new ArrayList<>();LinkedHashSet<String> available=new LinkedHashSet<>();
                    for(String id:selected){
                        HadithStore.Hit hit=loadedById.get(id);
                        if(hit==null){HadithStore.Record record=restored.get(id);if(record!=null)hit=HadithStore.Hit.selected(record);}
                        if(hit!=null){resolved.add(hit);available.add(id);}
                    }
                    ui.post(()->{
                        if(!liveHadithBrowse(generation,loading))return;
                        if(available.size()!=selected.size()){
                            selectedHadith.retainAll(available);
                            toast((selected.size()-available.size())+" selected Hadith record(s) are not in the installed edition");
                        }
                        if(resolved.isEmpty()){loading.removeAllViews();caption(loading,"The selected Hadith records are not available in the installed edition.");return;}
                        shareResearch(true,resolved);
                    });
                }catch(CancellationException ignored){}catch(Exception error){
                    android.util.Log.w("AarisHadith","Selected Hadith records could not be restored",error);
                    ui.post(()->{if(liveHadithBrowse(generation,loading)){loading.removeAllViews();caption(loading,"Selected Hadith records could not be loaded. Please try again.");}});
                }
            });
        }catch(RejectedExecutionException rejected){loading.removeAllViews();caption(loading,"Selected Hadith records could not start loading. Please try again.");}
    }
    private void shareResearch(boolean hadith){shareResearch(hadith,null);}
    private void shareResearch(boolean hadith,List<HadithStore.Hit> resolvedHadithHits){
        if(app.researchPdfBusy.get()){toast("PDF is being prepared…");return;}
        List<HadithStore.Hit> hits=new ArrayList<>();List<Ayah> ayahs=new ArrayList<>();Map<String,String> matches=new LinkedHashMap<>();
        if(hadith){
            if(resolvedHadithHits!=null)hits.addAll(resolvedHadithHits);
            else{
                for(HadithStore.Hit h:hadithHits)if(selectedHadith.isEmpty()||selectedHadith.contains(h.record.id))hits.add(h);
                if(!selectedHadith.isEmpty()&&hits.size()<selectedHadith.size()){resolveHadithResearchSelection(new ArrayList<>(hits));return;}
            }
        }
        else{for(SearchEngine.Result r:quranHits){matches.put(r.ayah.id,quranMatchDescription(r));if(selectedEvidence.isEmpty())ayahs.add(r.ayah);}if(!selectedEvidence.isEmpty())for(String id:selectedEvidence){Ayah a=content.ayah(id);if(a!=null)ayahs.add(a);}}
        int count=hadith?hits.size():ayahs.size();if(count==0){toast("Search or select records first");return;}
        if(count>ResearchExport.MAX_RECORDS){toast("Select up to "+ResearchExport.MAX_RECORDS+" records for one PDF");return;}
        LinearLayout page=sheet("Share research PDF");Dialog dialog=activeDialog;
        caption(page,count+" complete source records will be exported. "+(hadith&&count<hadithTotal?"There are "+hadithTotal+" matches in total; this PDF includes selected or loaded results.":"Selected records, or the currently displayed results, are included."));gap(page,14);
        caption(page,"Research question");Spinner template=new Spinner(this);
        template.setAdapter(new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,ResearchExport.TEMPLATES));
        template.setContentDescription("Research prompt template");template.setMinimumHeight(dp(this,48));page.addView(template);
        EditText custom=new EditText(this);custom.setTextColor(INK);custom.setHintTextColor(MUTED);custom.setHint("Your research question");
        custom.setMinLines(2);custom.setMaxLines(5);custom.setFilters(new InputFilter[]{new InputFilter.LengthFilter(2000)});custom.setVisibility(View.GONE);page.addView(custom);
        template.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){public void onNothingSelected(AdapterView<?> parent){}public void onItemSelected(AdapterView<?> parent,View v,int position,long id){custom.setVisibility(position==ResearchExport.TEMPLATES.length-1?View.VISIBLE:View.GONE);}});
        LinearLayout comparison=column(this);comparison.setVisibility(View.GONE);
        page.addView(button("Preview & compare selected records",()->{
            if(count<2||count>10){toast("Select 2–10 search results to compare here. PDF export can include more.");return;}
            if(comparison.getChildCount()==0&&hadith){
                int generation=beginHadithBrowse();comparison.addView(premiumLoading("Preparing comparison","Loading Arabic source evidence and grades…"));comparison.setVisibility(View.VISIBLE);
                try{
                    hadithBrowseTask=app.hadithBrowseWorker.submit(()->{
                        try{
                            LinkedHashMap<String,HadithCardMeta> metadata=new LinkedHashMap<>();
                            for(HadithStore.Hit hit:hits){
                                if(Thread.currentThread().isInterrupted())throw new CancellationException();
                                metadata.put(hit.record.id,new HadithCardMeta(app.hadith.grades(hit.record.id)));
                            }
                            ui.post(()->{
                                if(!liveHadithBrowse(generation,comparison)||dialog==null||!dialog.isShowing())return;
                                comparison.removeAllViews();
                                caption(comparison,"Selected source records for comparison. Search-match details are shown only where still available; similar wording alone does not establish a shared narration or religious relationship.");
                                for(HadithStore.Hit hit:hits){
                                    HadithStore.Record r=hit.record;HadithStore.CollectionInfo info=app.hadith.collection(r.collectionId);HadithCardMeta meta=metadata.get(r.id);
                                    LinearLayout card=card(comparison,Surface.Kind.PANEL);card.addView(label((info==null?r.collectionId:info.nameEn)+" · "+r.number+" ["+r.id+"]"));
                                    caption(card,ResearchExport.hadithRetrievalLabel(hit));card.addView(hadithArabic(r.arabic,25));
                                    List<String> grades=meta==null?Collections.emptyList():meta.grades;caption(card,grades.isEmpty()?"No individual grading is recorded in this pack.":String.join("\n",grades));
                                }
                            });
                        }catch(Exception error){
                            android.util.Log.w("AarisHadith","Hadith comparison could not load",error);
                            ui.post(()->{if(liveHadithBrowse(generation,comparison)){comparison.removeAllViews();caption(comparison,"Comparison could not be prepared. Please try again.");}});
                        }
                    });
                }catch(RejectedExecutionException rejected){comparison.removeAllViews();caption(comparison,"Comparison could not start. Please try again.");}
                return;
            }
            if(comparison.getChildCount()==0){
                caption(comparison,"Search matches for comparison. Similar wording alone does not establish a shared narration or religious relationship.");
                for(Ayah a:ayahs){LinearLayout card=card(comparison,Surface.Kind.PANEL);card.addView(label(a.id+" · "+content.surah(a.surah).name));card.addView(arabic(a.arabic,28));addTranslation(card,a);}
            }
            comparison.setVisibility(comparison.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE);
        }));page.addView(comparison);gap(page,12);
        page.addView(primary("Share PDF · "+count+" records",()->{
            if(template.getSelectedItemPosition()==ResearchExport.TEMPLATES.length-1&&custom.getText().toString().trim().isEmpty()){toast("Write a research question first");return;}
            if(!app.researchPdfBusy.compareAndSet(false,true)){toast("PDF is being prepared…");return;}
            app.notifyOperationChanged();
            final String researchPrompt=ResearchExport.prompt(template.getSelectedItemPosition(),custom.getText().toString());
            final String query=hadith?hadithQuery:searchQuery,edition=translationId;
            final Context appContext=getApplicationContext();final QuranApp application=app;final ContentStore source=content;
            final TranslationStore translationStore=app.translations;final HadithStore hadithStore=app.hadith;
            dialog.dismiss();toast("Preparing PDF on your phone…");
            try{application.io.execute(()->{
                try{
                    byte[] bytes=hadith?ResearchExport.hadith(appContext,hadithStore,hits,query,researchPrompt):ResearchExport.quran(appContext,source,translationStore,edition,ayahs,matches,query,researchPrompt);
                    Uri uri=ResearchFiles.write(appContext,bytes);application.publishResearchPdf(uri,researchPrompt);
                }catch(Exception e){application.publishResearchPdfFailure("PDF could not be created. Try fewer records.");}
                finally{application.researchPdfBusy.set(false);application.notifyOperationChanged();}
            });}catch(RejectedExecutionException rejected){application.researchPdfBusy.set(false);application.notifyOperationChanged();toast("PDF could not start. Try again.");}
        }));gap(page,10);
        page.addView(button("Copy AI research prompt",()->{((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Research prompt",ResearchExport.prompt(template.getSelectedItemPosition(),custom.getText().toString())));toast("Prompt copied");}));
        if(!hadith){gap(page,10);page.addView(button("Evidence tools · ZIP & reference check",this::research));}
    }
    private void research(){
        LinearLayout page=sheet("Evidence & research");caption(page,"Select ayahs from search results. The export includes original Quran text, references, and the source checksum.");gap(page,12);
        page.addView(text(this,selectedEvidence.size()+" ayahs selected",21,INK));gap(page,14);
        TextView export=button("PDF + TXT + JSON export",()->{
            if(selectedEvidence.isEmpty()){toast("Select ayahs from search results first");return;}
            if(!beginExport())return;
            List<String> selection=new ArrayList<>(selectedEvidence);Map<String,JSONObject> traces=new LinkedHashMap<>(selectionTrace);String query=searchQuery;
            toast("Preparing evidence bundle…");final Context appContext=getApplicationContext();
            try{app.io.execute(()->{try{
                EvidenceExporter.Bundle b=EvidenceExporter.build(appContext,content,selection,query,traces);learning.saveBundle(b.id,b.json);
                stagePreparedExport("Aaris-Quran-evidence.zip","application/zip",b.zip,"Export could not be prepared");
            }catch(Exception error){app.publishPreparedExportFailure(exportFailure("Export failed",error));}});}
            catch(RejectedExecutionException rejected){app.publishPreparedExportFailure("Export could not start. Try again.");}
        });page.addView(export);gap(page,10);
        page.addView(button("Clear selection",()->{selectedEvidence.clear();selectionTrace.clear();refreshEvidenceControls();research();}));gap(page,20);
        page.addView(label("WITH ANOTHER AI"));gap(page,8);caption(page,"After you tap Share, you choose the destination. The app does not send your query or learning history by itself.");gap(page,12);
        page.addView(button("Share search-query prompt",()->shareText(References.queryPrompt(searchQuery))));gap(page,10);
        page.addView(button("Share evidence-reading prompt",()->shareText(References.reasoningPrompt())));gap(page,10);
        page.addView(button("Check references in an AI answer",this::verifyAnswer));gap(page,10);
    }
    private void verifyAnswer(){
        String saved=learning.lastBundle();if(saved==null){toast("Export an evidence bundle first");return;}
        LinearLayout page=sheet("Check references");caption(page,"Checks against the last exported snapshot. Format: \"exact Arabic quote\" [Q:2:255]. This verifies citations, not the AI's reasoning or a religious conclusion.");
        EditText answer=new EditText(this);answer.setTextColor(INK);answer.setHintTextColor(MUTED);answer.setHint("Paste the AI answer here…");answer.setMinLines(5);answer.setMaxLines(10);answer.setFilters(new InputFilter[]{new InputFilter.LengthFilter(100000)});page.addView(answer);gap(page,14);
        TextView report=text(this,"",15,INK);page.addView(report);
        page.addView(button("View references",()->{
            try{Map<String,String> snapshot=BackupValidator.validateBundle(new JSONObject(saved),content);
                References.Check c=References.verify(answer.getText().toString(),snapshot);
                report.setText((c.passed()?"Reference IDs match.":"Reference check is incomplete or mismatched.")+"\nFound: "+c.found.size()+" · Missing: "+c.missing.size()+"\nExact quotes checked: "+c.checkedQuotes+" · Mismatch: "+c.badQuotes.size()+" · Quotes without citations: "+c.uncheckedQuotes+"\n"+(c.missing.isEmpty()?"":String.join(", ",c.missing))+"\nOnly double-quoted text immediately followed by a citation is checked. The conclusion itself is not verified.");hideKeyboard();
            }catch(Exception e){report.setText("Evidence snapshot could not be checked.");}
        }));
    }
}

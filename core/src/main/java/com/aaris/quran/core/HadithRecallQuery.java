package com.aaris.quran.core;

import java.util.*;

/**
 * Bounded planner for imperfect Hadith memory.
 *
 * Normal short queries stay on the fast exact/fuzzy path. Medium remembered passages are split
 * into overlapping token windows so one wrong or forgotten stretch cannot suppress a correct
 * fragment elsewhere in the query. This is retrieval-only; no text is rewritten for display.
 */
public final class HadithRecallQuery {
    private HadithRecallQuery() {}

    public static final int DIRECT_TOKENS=12;
    private static final int WINDOW_TOKENS=10;
    private static final int WINDOW_STEP=5;
    private static final int MAX_PROBES=8;

    public static final class Plan {
        public final List<String> probes;
        public final boolean segmented;
        public final int sourceTokens;
        Plan(List<String> probes,boolean segmented,int sourceTokens){
            this.probes=Collections.unmodifiableList(new ArrayList<>(probes));
            this.segmented=segmented;this.sourceTokens=sourceTokens;
        }
    }

    public static Plan plan(String text){
        List<String> tokens=TextMatch.tokens(text);
        if(tokens.isEmpty())return new Plan(Collections.emptyList(),false,0);
        if(tokens.size()<=DIRECT_TOKENS)
            return new Plan(Collections.singletonList(String.join(" ",tokens)),false,tokens.size());

        int windows=1+(Math.max(0,tokens.size()-1))/WINDOW_STEP;
        LinkedHashSet<Integer> starts=new LinkedHashSet<>();
        // Reserve beginning, middle and end coverage before filling the remaining bounded slots.
        starts.add(0);
        starts.add(Math.max(0,(tokens.size()-WINDOW_TOKENS)/2));
        starts.add(Math.max(0,tokens.size()-WINDOW_TOKENS));
        for(int i=0;i<windows&&starts.size()<MAX_PROBES;i++)
            starts.add(Math.min(Math.max(0,tokens.size()-WINDOW_TOKENS),i*WINDOW_STEP));

        List<Integer> ordered=new ArrayList<>(starts);
        Collections.sort(ordered);
        List<String> probes=new ArrayList<>();
        for(int start:ordered){
            int end=Math.min(tokens.size(),start+WINDOW_TOKENS);
            if(end-start<3)continue;
            String probe=String.join(" ",tokens.subList(start,end));
            if(!probe.isEmpty()&&!probes.contains(probe))probes.add(probe);
        }
        return new Plan(probes,true,tokens.size());
    }
}

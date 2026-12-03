package com.aaris.quran;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import org.json.JSONObject;
import java.util.HashMap;
import java.util.Map;

/** One persisted visual model for the reader, sheets, navigation and recall surfaces. */
final class Appearance {
    static final int TEXT_PLAIN=0,TEXT_SOFT=1,TEXT_GLASS=2,TEXT_FOIL=3;
    static final String[] TEXT_FINISHES={"Plain","Soft","Glass","Foil"};
    private static final int IVORY_PAPER = 12;
    static final String[] PRESETS={
        "Moonlit Emerald","Light Parchment","Rose Dusk","Ivory Mint","Moonlit Sapphire",
        "Amethyst Night","Copper Noir","Arctic Teal","Pearl Lilac","Sandstone Olive",
        "Graphite Cyan","Plum Rose","Ivory Paper"
    };
    static final String[] FONTS={"Amiri Quran","Amiri Naskh","Amiri Naskh Bold","Scheherazade New","Lateef","Harmattan","Noto Naskh Arabic","Noto Kufi Arabic"};
    private static final String[] FONT_FILES={"AmiriQuran.ttf","Amiri-Regular.ttf","Amiri-Bold.ttf","ScheherazadeNew-Regular.ttf","Lateef-Regular.ttf","Harmattan-Regular.ttf","NotoNaskhArabic.ttf","NotoKufiArabic.ttf"};
    int background=0xff101915,surface=0xff19261f,accent=0xffdac08a,arabic=0xfffff2dc,translation=0xffe9dfcd,appText=0xfff3eadb;
    int font=0,arabicSize=38,translationSize=18,spacing=8,opacity=100,corners=22;
    int arabicOpacity=100,translationOpacity=100,glassStrength=24,borderStrength=53,glow=0,gradientEnd=0xff1d2b22;
    int textDepth=0,shadowSoftness=2,shadowStrength=0,textSheen=10,buttonColor=0xff25372d;
    int textFinish=TEXT_PLAIN,shadowAngle=45,shadowDistance=0,shadowColor=0xff000000,gradientAngle=45;
    int scene=0,sceneStrength=100;
    boolean customButtons=true,autoShadowColor=true,autoBalance=true;
    boolean glass=true,textGlass=false,gradient=true,reducedEffects=false;
    String name=PRESETS[0];
    private static final Map<Integer,Typeface> fonts=new HashMap<>();
    static Appearance load(Context context) {
        String saved = context.getSharedPreferences("appearance", 0).getString("current", null);
        if (saved != null) return decode(saved);
        Appearance appearance = new Appearance();
        appearance.preset(IVORY_PAPER);
        return appearance;
    }
    boolean isIvoryPaper() { return PRESETS[IVORY_PAPER].equals(name) && luminance(surface) > .6; }
    static Appearance decode(String raw){
        Appearance a=new Appearance();try{JSONObject j=new JSONObject(raw);
            a.background=j.optInt("background",a.background)|0xff000000;a.surface=j.optInt("surface",a.surface)|0xff000000;
            a.accent=j.optInt("accent",a.accent)|0xff000000;a.arabic=j.optInt("arabic",a.arabic)|0xff000000;a.translation=j.optInt("translation",a.translation)|0xff000000;
            a.font=bound(j.optInt("font",a.font),0,FONTS.length-1);a.arabicSize=bound(j.optInt("size",a.arabicSize),24,54);a.translationSize=bound(j.optInt("translationSize",a.translationSize),14,28);
            a.spacing=bound(j.optInt("spacing",a.spacing),2,24);a.opacity=bound(j.optInt("opacity",a.opacity),25,100);a.corners=bound(j.optInt("corners",a.corners),0,36);
            a.arabicOpacity=bound(j.optInt("arabicOpacity",a.arabicOpacity),20,100);a.translationOpacity=bound(j.optInt("translationOpacity",a.translationOpacity),20,100);
            a.glassStrength=bound(j.optInt("glassStrength",a.glassStrength),0,100);a.borderStrength=bound(j.optInt("borderStrength",a.borderStrength),0,100);a.glow=bound(j.optInt("glow",a.glow),0,30);
            a.textDepth=bound(j.optInt("textDepth",a.textDepth),0,12);a.shadowSoftness=bound(j.optInt("shadowSoftness",a.shadowSoftness),0,16);
            a.scene=bound(j.optInt("scene",a.scene),0,5);a.sceneStrength=bound(j.optInt("sceneStrength",a.sceneStrength),0,100);
            a.shadowStrength=bound(j.optInt("shadowStrength",a.shadowStrength),0,70);a.textSheen=bound(j.optInt("textSheen",a.textSheen),0,100);
            a.textFinish=j.has("textFinish")?bound(j.optInt("textFinish",a.textFinish),TEXT_PLAIN,TEXT_FOIL):(j.optBoolean("textGlass",a.textGlass)?TEXT_GLASS:TEXT_PLAIN);
            a.shadowAngle=bound(j.optInt("shadowAngle",a.shadowAngle),0,359);a.shadowDistance=bound(j.optInt("shadowDistance",a.shadowDistance),0,20);
            a.shadowColor=j.optInt("shadowColor",a.shadowColor)|0xff000000;a.autoShadowColor=j.optBoolean("autoShadowColor",a.autoShadowColor);
            a.gradientAngle=bound(j.optInt("gradientAngle",a.gradientAngle),0,359);a.autoBalance=j.optBoolean("autoBalance",a.autoBalance);
            a.buttonColor=j.optInt("buttonColor",a.buttonColor)|0xff000000;a.customButtons=j.optBoolean("customButtons",a.customButtons);
            a.gradientEnd=j.optInt("gradientEnd",a.gradientEnd)|0xff000000;a.gradient=j.optBoolean("gradient",a.gradient);a.reducedEffects=j.optBoolean("reducedEffects",a.reducedEffects);
            a.glass=j.optBoolean("glass",a.glass);a.textGlass=a.textFinish==TEXT_GLASS;a.name=j.optString("name",a.name);
            a.appText=j.has("appText")?(j.optInt("appText",a.appText)|0xff000000):a.autoAppText();
        }catch(Exception ignored){}return a;
    }
    String encode(){try{return new JSONObject().put("version",9).put("background",background).put("surface",surface).put("accent",accent).put("arabic",arabic).put("translation",translation).put("appText",appText)
        .put("font",font).put("size",arabicSize).put("translationSize",translationSize).put("spacing",spacing).put("opacity",opacity).put("corners",corners)
        .put("arabicOpacity",arabicOpacity).put("translationOpacity",translationOpacity).put("glassStrength",glassStrength).put("borderStrength",borderStrength).put("glow",glow)
        .put("textDepth",textDepth).put("shadowSoftness",shadowSoftness).put("shadowStrength",shadowStrength).put("textSheen",textSheen).put("textFinish",textFinish)
        .put("shadowAngle",shadowAngle).put("shadowDistance",shadowDistance).put("shadowColor",shadowColor).put("autoShadowColor",autoShadowColor)
        .put("gradientAngle",gradientAngle).put("autoBalance",autoBalance).put("buttonColor",buttonColor).put("customButtons",customButtons)
        .put("gradient",gradient).put("gradientEnd",gradientEnd).put("reducedEffects",reducedEffects).put("glass",glass).put("textGlass",textFinish==TEXT_GLASS)
        .put("scene",scene).put("sceneStrength",sceneStrength).put("name",name).toString();}catch(Exception e){throw new IllegalStateException(e);}}
    void save(Context c){c.getSharedPreferences("appearance",0).edit().putString("current",encode()).apply();}
    Appearance copy(){return decode(encode());}
    void preset(int index){
        int i=bound(index,0,PRESETS.length-1);
        font=0;arabicSize=36;translationSize=18;spacing=11;opacity=92;corners=28;
        arabicOpacity=100;translationOpacity=100;glassStrength=86;borderStrength=72;glow=0;
        textDepth=1;shadowSoftness=6;shadowStrength=10;textSheen=30;customButtons=true;
        textFinish=TEXT_GLASS;shadowAngle=45;shadowDistance=0;shadowColor=0xff000000;autoShadowColor=true;gradientAngle=45;autoBalance=true;
        reducedEffects=false;sceneStrength=100;
        switch(i){
            case 0: // Moonlit Emerald: warm paper-colored ink over a quiet forest green.
                Appearance defaults=new Appearance();
                palette(defaults.background,defaults.surface,defaults.accent,defaults.arabic,defaults.translation,defaults.gradientEnd);
                appText=defaults.appText;buttonColor=defaults.buttonColor;
                arabicSize=defaults.arabicSize;spacing=defaults.spacing;opacity=defaults.opacity;corners=defaults.corners;
                glass=true;textGlass=false;gradient=true;scene=defaults.scene;
                glassStrength=defaults.glassStrength;borderStrength=defaults.borderStrength;glow=0;textSheen=defaults.textSheen;
                textFinish=TEXT_PLAIN;textDepth=0;shadowStrength=0;shadowSoftness=defaults.shadowSoftness;
                break;
            case 1: // Light Parchment: warm paper with dark emerald Quran text.
                palette(0xffe8c991,0xffffefd0,0xffb9852e,0xff123b2c,0xff39412d,0xfff6e3b5);
                appText=0xff17372f;buttonColor=0xfff4dfb7;
                font=0;arabicSize=38;translationSize=18;spacing=11;
                glass=false;textGlass=false;gradient=true;scene=1;opacity=97;
                glassStrength=12;borderStrength=46;glow=0;textSheen=0;
                textDepth=0;shadowStrength=0;shadowSoftness=3;corners=28;
                break;
            case 2: // Rose Dusk: burgundy sunset with warm cream scripture.
                palette(0xff210d14,0xff4a202d,0xffff9b80,0xffffefd9,0xffffe8df,0xff6f273a);
                appText=0xffffeee5;buttonColor=0xff552532;
                font=0;arabicSize=38;translationSize=18;spacing=11;
                glass=true;textGlass=true;gradient=true;scene=3;opacity=83;
                glassStrength=90;borderStrength=66;glow=1;textSheen=26;
                textDepth=1;shadowStrength=14;shadowSoftness=6;corners=30;
                break;
            case 3: // Ivory Mint: airy daylight with botanical calm.
                palette(0xfff3f2e8,0xfffbfaf2,0xff2c8b6f,0xff07483b,0xff445c52,0xffe6eee3);
                appText=0xff123f35;buttonColor=0xffedf3e9;
                font=0;arabicSize=38;translationSize=18;spacing=12;
                glass=false;textGlass=false;gradient=true;scene=4;opacity=97;
                glassStrength=10;borderStrength=30;glow=0;textSheen=0;
                textDepth=0;shadowStrength=0;shadowSoftness=3;corners=28;
                break;
            case 4: // Moonlit Sapphire: luminous blue glass with clean white scripture.
                palette(0xff03162f,0xff0b3f7a,0xff58b8ff,0xffffffff,0xffe7f3ff,0xff062656);
                appText=0xfff5fbff;buttonColor=0xff0b4a8f;
                font=0;arabicSize=39;translationSize=18;spacing=12;
                glass=true;textGlass=true;gradient=true;scene=5;opacity=79;
                glassStrength=94;borderStrength=86;glow=2;textSheen=28;
                textDepth=1;shadowStrength=16;shadowSoftness=7;corners=30;
                break;
            case 5: // Amethyst Night: low-glare violet-black with soft pearl text.
                palette(0xff120d24,0xff2b1c4f,0xffb99cff,0xfffff6eb,0xffe9defa,0xff1d123c);
                appText=0xfff9f5ff;buttonColor=0xff332358;
                font=0;arabicSize=39;translationSize=18;spacing=12;
                glass=true;textGlass=true;gradient=true;scene=5;opacity=82;
                glassStrength=92;borderStrength=78;glow=1;textSheen=24;
                textDepth=1;shadowStrength=15;shadowSoftness=7;corners=30;
                break;
            case 6: // Copper Noir: charcoal-brown night with restrained copper warmth.
                palette(0xff130d0a,0xff2b1b14,0xffe7a66b,0xfffff0df,0xfff0d7c4,0xff40251a);
                appText=0xfffff2e8;buttonColor=0xff332017;
                font=0;arabicSize=38;translationSize=18;spacing=11;
                glass=true;textGlass=true;gradient=true;scene=3;opacity=87;
                glassStrength=82;borderStrength=64;glow=0;textSheen=20;
                textDepth=1;shadowStrength=13;shadowSoftness=6;corners=28;
                break;
            case 7: // Arctic Teal: cool deep teal with icy mint highlights.
                palette(0xff061b20,0xff103941,0xff70e1d1,0xfff6ffff,0xffd9f1ef,0xff0a2930);
                appText=0xfff1ffff;buttonColor=0xff164951;
                font=0;arabicSize=39;translationSize=18;spacing=12;
                glass=true;textGlass=true;gradient=true;scene=2;opacity=84;
                glassStrength=90;borderStrength=74;glow=1;textSheen=22;
                textDepth=1;shadowStrength=14;shadowSoftness=7;corners=30;
                break;
            case 8: // Pearl Lilac: calm pale lilac daylight with deep plum ink.
                palette(0xfff0edf7,0xfffaf8ff,0xff7757b7,0xff261a3d,0xff4e4461,0xffe5e0f1);
                appText=0xff241b32;buttonColor=0xffeee9f7;
                font=0;arabicSize=38;translationSize=18;spacing=12;
                glass=false;textGlass=false;gradient=true;scene=4;opacity=98;
                glassStrength=8;borderStrength=28;glow=0;textSheen=0;
                textDepth=0;shadowStrength=0;shadowSoftness=3;corners=28;
                break;
            case 9: // Sandstone Olive: warm neutral paper with olive-brown Quran ink.
                palette(0xffeee5cf,0xfff9f3e4,0xff7f7338,0xff2f351d,0xff55523d,0xffe4d8bd);
                appText=0xff303122;buttonColor=0xfff1e7d2;
                font=0;arabicSize=38;translationSize=18;spacing=12;
                glass=false;textGlass=false;gradient=true;scene=1;opacity=98;
                glassStrength=6;borderStrength=32;glow=0;textSheen=0;
                textDepth=0;shadowStrength=0;shadowSoftness=3;corners=26;
                break;
            case 10: // Graphite Cyan: neutral graphite night with crisp cyan accents.
                palette(0xff0b1014,0xff1c272d,0xff64c9e7,0xfff3fbff,0xffd2e3ea,0xff12232b);
                appText=0xffeff8fc;buttonColor=0xff22323a;
                font=0;arabicSize=39;translationSize=18;spacing=12;
                glass=true;textGlass=true;gradient=true;scene=5;opacity=88;
                glassStrength=84;borderStrength=70;glow=1;textSheen=18;
                textDepth=1;shadowStrength=14;shadowSoftness=6;corners=28;
                break;
            case 11: // Plum Rose: rich plum with rose accent and soft ivory scripture.
                palette(0xff1b0c18,0xff3b1a35,0xfff08bb9,0xfffff0f8,0xfff2d7e7,0xff501f45);
                appText=0xffffedf7;buttonColor=0xff48203f;
                font=0;arabicSize=38;translationSize=18;spacing=11;
                glass=true;textGlass=true;gradient=true;scene=3;opacity=84;
                glassStrength=88;borderStrength=72;glow=1;textSheen=24;
                textDepth=1;shadowStrength=14;shadowSoftness=7;corners=30;
                break;
            default: // Ivory Paper
                palette(0xfff7f2e8, 0xfffffcf5, 0xff145a49, 0xff152c23, 0xff253a31, 0xfff7f2e8);
                appText=0xff163129;buttonColor=0xfffbf7ed;
                arabicSize=36;translationSize=18;spacing=7;opacity=100;corners=19;
                glass=false;textGlass=false;gradient=false;scene=0;
                glassStrength=0;borderStrength=68;glow=0;textSheen=0;
                textDepth=0;shadowStrength=0;shadowSoftness=0;
                break;
        }
        textFinish=textGlass?TEXT_GLASS:TEXT_PLAIN;
        name=PRESETS[i];
    }
    private void palette(int bg,int card,int highlight,int arabicInk,int translationInk,int end){
        background=bg;surface=card;buttonColor=card;accent=highlight;arabic=arabicInk;translation=translationInk;gradientEnd=end;
    }
    int buttonSurface(){return customButtons?(autoBalance?mix(background,buttonColor,opacity/100f):buttonColor):effectiveSurface();}
    boolean rendersGradient(){return gradient&&!reducedEffects;}
    int effectiveCardOpacity(){
        if(!autoBalance||!rendersGradient())return opacity;
        double spread=contrast(background,gradientEnd);
        int floor=spread>=4.0?62:spread>=2.5?48:25;
        return Math.max(opacity,floor);
    }
    int effectiveBorderStrength(){
        if(!autoBalance||!glass)return borderStrength;
        int transparency=100-effectiveCardOpacity();
        return Math.max(borderStrength,bound(28+(transparency/2),28,68));
    }
    int effectiveShadowStrength(){
        if(!autoBalance)return shadowStrength;
        int cap=textFinish==TEXT_PLAIN?28:textFinish==TEXT_SOFT?36:52;
        return Math.min(shadowStrength,cap);
    }
    int effectiveShadowSoftness(){return autoBalance?Math.min(shadowSoftness,12):shadowSoftness;}
    int resolvedShadowColor(){
        if(!autoShadowColor)return shadowColor;
        int base=effectiveSurface();
        return luminance(base)>.46?0xff000000:mix(0xff000000,accent,.12f);
    }
    float shadowDx(float density){return (float)(Math.cos(Math.toRadians(shadowAngle))*shadowDistance*density);}
    float shadowDy(float density){return (float)(Math.sin(Math.toRadians(shadowAngle))*shadowDistance*density);}
    void autoBalanceEffects(){
        if(glass)borderStrength=Math.max(borderStrength,bound(28+(100-opacity)/2,28,68));
        shadowStrength=bound(shadowStrength,0,textFinish==TEXT_PLAIN?28:52);shadowSoftness=bound(shadowSoftness,0,12);
        if(shadowStrength>0&&shadowDistance==0)shadowDistance=1;
        if(textFinish==TEXT_FOIL)textSheen=Math.max(textSheen,48);
        if(textFinish==TEXT_SOFT)textSheen=bound(textSheen,12,55);
    }
    int buttonInk(){
        if(!autoBalance)return appText;
        int base=buttonSurface(),primary=mix(base,accent,.15f),highlight=mix(primary,accent,.06f*glassStrength/100f);
        return readableAcross(appText,base,highlight);
    }
    int glassInk(float amount){return textInk(mix(arabicInk(),Color.WHITE,amount),100);}
    int foilInk(float amount){
        int requested=mix(arabicInk(),accent,amount);
        return autoBalance?readableAcross(requested,effectiveSurface(),surfaceHighlight(),effectiveSurfaceAtGradientEnd(),surfaceHighlightAtGradientEnd()):requested;
    }
    int effectiveSurface(){return effectiveSurfaceOn(background);}
    int effectiveSurfaceAtGradientEnd(){return rendersGradient()?effectiveSurfaceOn(gradientEnd):effectiveSurface();}
    private int effectiveSurfaceOn(int backdrop){return mix(backdrop,surface,effectiveCardOpacity()/100f);}
    int surfaceHighlight(){return surfaceHighlightOn(background);}
    int surfaceHighlightAtGradientEnd(){return rendersGradient()?surfaceHighlightOn(gradientEnd):surfaceHighlight();}
    private int surfaceHighlightOn(int backdrop){
        if(!glass||reducedEffects)return effectiveSurfaceOn(backdrop);
        int tinted=Appearance.mix(surface,accent,.06f*glassStrength/100f);
        return mix(backdrop,tinted,effectiveCardOpacity()/100f);
    }
    int arabicInk(){return textInk(arabic,arabicOpacity);}
    int translationInk(){return textInk(translation,translationOpacity);}
    private int textInk(int color,int alpha){
        int on=effectiveSurface(),end=surfaceHighlight(),gradientSurface=effectiveSurfaceAtGradientEnd(),gradientHighlight=surfaceHighlightAtGradientEnd(),requested=mix(on,color,alpha/100f);
        if(!autoBalance)return requested;
        if(contrast(requested,on)>=4.5&&contrast(requested,end)>=4.5&&contrast(requested,gradientSurface)>=4.5&&contrast(requested,gradientHighlight)>=4.5)return requested;
        double white=Math.min(Math.min(contrast(Color.WHITE,on),contrast(Color.WHITE,end)),Math.min(contrast(Color.WHITE,gradientSurface),contrast(Color.WHITE,gradientHighlight)));
        double black=Math.min(Math.min(contrast(Color.BLACK,on),contrast(Color.BLACK,end)),Math.min(contrast(Color.BLACK,gradientSurface),contrast(Color.BLACK,gradientHighlight)));
        int target=white>black?Color.WHITE:Color.BLACK;
        for(int n=1;n<=40;n++){int fixed=mix(requested,target,n/40f);if(contrast(fixed,on)>=4.5&&contrast(fixed,end)>=4.5&&contrast(fixed,gradientSurface)>=4.5&&contrast(fixed,gradientHighlight)>=4.5)return fixed;}return target;
    }
    boolean adjustedText(){return arabicInk()!=mix(effectiveSurface(),arabic,arabicOpacity/100f)||translationInk()!=mix(effectiveSurface(),translation,translationOpacity/100f)||appInk()!=appText;}
    String readabilitySummary(){
        double arabicScore=minContrast(arabicInk()),translationScore=minContrast(translationInk()),uiScore=uiMinContrast(appInk());
        return "Arabic "+grade(arabicScore)+" · Translation "+grade(translationScore)+" · UI "+grade(uiScore)+(autoBalance?(adjustedText()?" · Auto-adjusted":""):" · Exact controls");
    }
    private double minContrast(int ink){return Math.min(Math.min(contrast(ink,effectiveSurface()),contrast(ink,surfaceHighlight())),Math.min(contrast(ink,effectiveSurfaceAtGradientEnd()),contrast(ink,surfaceHighlightAtGradientEnd())));}
    private double uiMinContrast(int ink){return Math.min(minContrast(ink),Math.min(contrast(ink,background),contrast(ink,rendersGradient()?gradientEnd:background)));}
    private static String grade(double ratio){return ratio>=7.0?"AAA":ratio>=4.5?"AA":"Protected";}
    private int autoAppText(){
        int on=effectiveSurface();
        return luminance(on)>.38?0xff16202a:0xffedf1ed;
    }
    int appInk(){return autoBalance?readableAcross(appText,background,rendersGradient()?gradientEnd:background,effectiveSurface(),effectiveSurfaceAtGradientEnd(),surfaceHighlight(),surfaceHighlightAtGradientEnd()):appText;}
    int ink(){return appInk();}
    int muted(){
        int requested=mix(appInk(),effectiveSurface(),.30f);
        return autoBalance?readableAcross(requested,background,rendersGradient()?gradientEnd:background,effectiveSurface(),effectiveSurfaceAtGradientEnd(),surfaceHighlight(),surfaceHighlightAtGradientEnd()):requested;
    }
    static int bound(int x,int lo,int hi){return Math.max(lo,Math.min(hi,x));}
    static int mix(int a,int b,float t){return Color.rgb(Math.round(Color.red(a)*(1-t)+Color.red(b)*t),Math.round(Color.green(a)*(1-t)+Color.green(b)*t),Math.round(Color.blue(a)*(1-t)+Color.blue(b)*t));}
    static double luminance(int c){double v=0;double[] weights={.2126,.7152,.0722};int[] rgb={Color.red(c),Color.green(c),Color.blue(c)};for(int i=0;i<3;i++){double x=rgb[i]/255.;v+=weights[i]*(x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4));}return v;}
    static double contrast(int a,int b){double x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
    static int readable(int color,int on){if(contrast(color,on)>=4.5)return color;int target=contrast(Color.WHITE,on)>contrast(Color.BLACK,on)?Color.WHITE:Color.BLACK;for(int n=1;n<=20;n++){int fixed=mix(color,target,n/20f);if(contrast(fixed,on)>=4.5)return fixed;}return target;}
    static int readableAcross(int color,int... surfaces){
        if(surfaces==null||surfaces.length==0)return color;
        boolean ok=true;for(int on:surfaces)if(contrast(color,on)<4.5){ok=false;break;}if(ok)return color;
        double white=Double.MAX_VALUE,black=Double.MAX_VALUE;
        for(int on:surfaces){white=Math.min(white,contrast(Color.WHITE,on));black=Math.min(black,contrast(Color.BLACK,on));}
        int target=white>=black?Color.WHITE:Color.BLACK;
        for(int n=1;n<=40;n++){
            int fixed=mix(color,target,n/40f);boolean readable=true;
            for(int on:surfaces)if(contrast(fixed,on)<4.5){readable=false;break;}
            if(readable)return fixed;
        }
        return target;
    }
    Typeface hadithTypeface(Context c){return typeface(c);}
    Typeface typeface(Context c){return typeface(c,font);}
    private static Typeface typeface(Context c,int font){
        int index=bound(font,0,FONT_FILES.length-1);
        synchronized(fonts){
            Typeface type=fonts.get(index);
            if(type==null){
                type=Typeface.createFromAsset(c.getAssets(),"fonts/"+FONT_FILES[index]);
                fonts.put(index,type);
            }
            return type;
        }
    }
}

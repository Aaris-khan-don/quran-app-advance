# सूरह अस-सज्दा (32:1–30) focused audit — 2026-12-05

यह AI समीक्षा पूरी सूरह अस-सज्दा की 30 आयतों और 372 body Arabic words पर की गई। मूल अरबी के लिए bundled Tanzil Uthmani 1.1, शब्द-स्तर की cross-checking के लिए repo में रखे Quran.com Hindi/English word data, और आयत के अर्थ की तुलना के लिए QuranEnc Hindi Omari व English Saheeh snapshots देखे गए। 32:9 के مَا और कुछ مِن constructions के लिए targeted Arabic grammar cross-check भी किया गया। Human scholar review अभी नहीं हुआ है।

## क्या मिला और क्या बदला

- सभी 30 आयतों का मूल अरबी के सामने आसान हिंदी पाठ पढ़ा गया। कोई ऐसा full-ayah semantic mistranslation नहीं मिला जिसे अर्थ बदलकर rewrite करना ज़रूरी हो।
- 32:26 में प्राकृतिक हिंदी spelling/spacing bug **“इस में”** मिला। इसे **“इसमें”** किया गया, लेकिन अंदर के दो अलग reverse-tap targets सुरक्षित रखे गए: **“इस” → ذَٰلِكَ** और **“में” → فِى**।
- सूरह में 14 multi-word alignment groups और उनके 33 Arabic member words हैं। Audit से पहले 31 members के पास अपना अलग reviewed wordMeaning नहीं था; इसलिए Arabic member पर tap करने पर phrase-level meaning/underline मिलने की गुंजाइश थी। अब सभी 33 members के लिए base meaning, context meaning और group-aware teaching note मौजूद है।
- 32:9 के **قَلِيلًا مَّا** में **مَا** को generic “जो / क्या / नहीं” दिखाना इस जगह भ्रामक था। अब उसका अपना grammatical काम “ज़ोर देने वाला कण / कम पर ज़ोर” बताया गया है और पूरे phrase का भाव **“कितना कम”** note में रखा गया है।
- 32:7 के **كُلَّ شَىْءٍ خَلَقَهُۥ**, 32:17 के **مِّن قُرَّةِ أَعْيُنٍ**, 32:23 के **لِّبَنِىٓ إِسْرَٰٓءِيلَ** और दूसरे grouped phrases में हर Arabic member अब अपना अर्थ खोलता है, जबकि पूरे मुहावरे/phrase का छोटा संदर्भ note साथ रहता है।
- precise Hindi single-tap routing अब focused review के लिए Surah 32 तक बढ़ाई गई है; 33:1 अभी पुराने route पर रहता है।

## मशीन-जाँच

नए regression checks यह सुनिश्चित करते हैं कि:

- Surah 32 के सभी 14 multi-word groups के सभी 33 members के base/context/note खाली न हों।
- 32:26 में rendered text “इसमें” ही हो और “इस”/“में” के source targets अलग रहें।
- 32:9 में مَا का reviewed grammatical meaning generic pronoun/question/negation meaning में वापस न लौटे।
- 32:7 के grouped Arabic member पर tap करने से केवल वही Arabic word underline हो और उसी member का meaning खुले।
- precise Hindi touch scope 32:1–30 तक पहुँचे, लेकिन 33:1 तक अनजाने में न फैले।
- मौजूदा full Juz 20–30 reader traversal 360 px और 510 px पर Surah 32 के production tap/highlight behavior को regression-test करता रहे।

Merge से पहले PR checks और merge के बाद main checks अनिवार्य हैं।

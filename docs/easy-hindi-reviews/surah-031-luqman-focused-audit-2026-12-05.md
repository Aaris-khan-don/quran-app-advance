# सूरह लुक़मान (31:1–34) focused audit — 2026-12-05

यह AI समीक्षा पूरी सूरह लुक़मान की 34 आयतों और 546 body Arabic words पर की गई। मूल अरबी के लिए bundled Tanzil Uthmani 1.1, शब्द-स्तर की cross-checking के लिए repo में रखे Quran.com Hindi/English word data, और आयत के अर्थ की तुलना के लिए QuranEnc Hindi Omari व English Saheeh snapshots देखे गए। Human scholar review अभी नहीं हुआ है।

## क्या मिला और क्या बदला

- सभी 34 आयतों का अरबी के सामने आसान हिंदी पाठ पढ़ा गया। कोई ऐसा full-ayah semantic mistranslation नहीं मिला जिसे अर्थ बदलकर rewrite करना ज़रूरी हो।
- 31:31 में प्राकृतिक हिंदी spelling bug **“इस में”** मिला। इसे **“इसमें”** किया गया, लेकिन अंदर के दो अलग targets सुरक्षित रखे गए: **“इस” → ذَٰلِكَ** और **“में” → فِى**।
- सूरह में 22 multi-word alignment groups थे। इनके 55 Arabic member words में phrase-level meaning दिख रहा था; अब हर member को अपना base meaning, context meaning और पूरे phrase का छोटा teaching note मिला है।
- उदाहरण: 31:6 में **لَهْوَ** अब “मन बहलाने वाली चीज़ / व्यर्थ मनोरंजन” और **ٱلْحَدِيثِ** “बात / कथन” खोलते हैं, जबकि group meaning “बहलाने वाली बातें” बना रहता है।
- 31:32 के **وَمَا … إِلَّا** में negative-exception grammar अलग समझाई गई है; **كُلُّ / خَتَّارٍ / كَفُورٍ** के अपने अर्थ भी अलग हैं और पूरे वाक्यांश का भाव भी note में रखा गया है।
- reader logic बदला गया ताकि reviewed multi-word group के Arabic member पर tap करने पर वही member underline हो और उसी का context meaning popup में दिखे। Phrase note साथ रहता है।
- precise Hindi single-tap routing केवल इस focused review के लिए Surah 31 तक बढ़ाई गई; पड़ोसी 30:60 और 32:1 पुराने route पर ही रहते हैं।

## मशीन-जाँच

नए regression checks यह सुनिश्चित करते हैं कि:

- Surah 31 के सभी 22 multi-word groups के 55 member words के base/context/note खाली न हों।
- 31:31 में rendered text “इसमें” ही हो और “इस”/“में” के source targets अलग रहें।
- 31:6 में grouped Arabic member पर tap करने से केवल वही Arabic word underline हो और उसी member का meaning खुले।
- Surah 31 Hindi precise-touch scope 31:1–34 तक सीमित रहे।
- मौजूदा full-reader traversal और generated-data validation suite regression पकड़ते रहें।

Merge से पहले PR checks और merge के बाद main checks अनिवार्य हैं।

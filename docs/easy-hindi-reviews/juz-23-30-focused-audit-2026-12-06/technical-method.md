# तकनीकी जाँच की विधि और कवरेज

## इस दस्तावेज़ का दर्ज चरण

अंतिम स्थिर डेटा पर नए harness में सभी **82 methods PASS** हैं: **0 failures, 0 errors, 0 skipped**, 737.192 seconds। उसी रन में अंतिम आठ पारों का पूरा traversal, पुराने पारा 1–22 के regressions, सभी independent fixtures और बिस्मिल्लाह जाँच शामिल हैं। पारा 30 का अलग तीन-method रन भी 153.161 seconds में पास हुआ। [अंतिम receipt](native/final-reader-attempt-2-verification.json), [log](native/final-reader-attempt-2.log), [XML](native/final-reader-attempt-2.xml), [130 pre/post inputs](native/final-reader-attempt-2-input-hashes.json) और [30 production copies/test/POM proof](native/final-reader-attempt-2-executed-copies.json) सुरक्षित हैं।

मूल baseline के 61 methods और पारा अनुसार पुराने focused runs ऐतिहासिक प्रमाण के रूप में अलग रखे गए हैं। उनके आँकड़ों को जोड़कर अंतिम रन नहीं बनाया गया। अंतिम रन ने वर्तमान 82 अलग method names को ठीक एक-एक बार चलाया है। GitHub के APK/AAB/Lint तथा PR/main checks के वास्तविक revision-specific परिणाम workflow run में दर्ज होते हैं। नवीनतम स्थानीय परिणामों का [aggregate receipt](native/verification-summary.json) उपलब्ध है.

पारा 26 के पहले प्रयास में एक स्वतंत्र reverse anchor दो clauses की सीमा पार करने के कारण expanded layout में नहीं मिला। उसी clause के भीतर unique anchor रखने के बाद नए harness में तीनों methods पास हुए; अपेक्षित शब्द और test assertions नहीं बदले। दोनों प्रयासों का अलग विवरण aggregate receipt में है और [anchor सुधार का प्रमाण](native/juz-26-reverse-anchor-check.json) सुरक्षित है।

पारा 28 के पहले प्रयास में 66:1 का छोटा reverse anchor शुरुआती बिस्मिल्लाह में भी मिला। मुख्य आयत के विशिष्ट बड़े anchor से वही “है” और वही अरबी शब्द 14 रखने के बाद दूसरा रन पास हुआ। [पहली कोशिश](native/juz-28-attempt-1-failed/failure.json), [opening-aware preflight](native/juz-28-reverse-anchor-check.json) और सफल rerun अलग दर्ज हैं। पारा 29 की शुरुआत में साझा बिस्मिल्लाह सुधार के दो संबंधित methods भी अलग frozen run में पास हुए हैं। पारा 29 की मुख्य आयतों का पूरा traversal बाद के [तीन-method रन](native/juz-29-verification.json) में दर्ज है: 431 आयतें, प्रत्येक चौड़ाई पर 2,661 body और 44 opening Arabic targets, दोनों layouts में 5,877 हिंदी targets, 2,213 संचित note cases और 3,020 स्वतंत्र reverse cases। उसके [122 pre/post input hashes](native/juz-29-input-hashes.json) समान रहे।

पारा 29 की वास्तविक पढ़ाई में इसी कार्य के draft 69:33 पर छूटा reviewer marker दिखा, जिसे पुरानी संरचनात्मक जाँच स्वीकार करती थी। अब user-visible text में ऐसे संख्यात्मक markers रुकते हैं; पुराने validator पर उसी draft तथा compact/expanded negative controls का प्रमाण [marker regression receipt](native/juz-29-review-marker-check.json) में है। 71:4 और 73:10 के बड़े समूह अलग होने पर पुराने regression की group-metadata अपेक्षाएँ भी बदली गईं। उसी method में अलग शब्दार्थ, नोट और primary/shared IDs की निश्चित अपेक्षाएँ रखी गईं; गलत min तथा hajran अर्थों के नियंत्रित negative controls [अलग receipt](native/juz-29-phrase-regression-check.json) में हैं।

## Incoming PR113 और पुराने literal regressions

पहला पूरा pre-integration रन **78 tests / 2 failures / 0 errors / 0 skipped** था; [उसका मूल receipt](native/final-reader-verification.json) और logs/XML सुरक्षित हैं। 41:5 का authored anchor expanded clause के दो newline से टूट रहा था। Upstream के `readerLiteral()` matcher को अपनाकर literal spaces के लिए केवल space या दो newline स्वीकार किए गए; expected fragment के वास्तविक rendered offsets और exact selected-character assertion बने रहे।

दूसरी failure43:57 में पुराने बड़े phrase expectation की थी। पहले से लिखे स्वतंत्र fixtures में verb2 के लिए “दी गई” और noun5 के लिए “मिसाल” अलग थे। उस legacy method के सभी संबंधित targets को अरबी, context, actual popups और पूर्व handwritten fixtures से दोबारा पढ़ा गया। [A](legacy-literal-reconciliation-a.json), [B](legacy-literal-reconciliation-b.json) और [root](legacy-literal-reconciliation-root.json) के निष्कर्षों से **13 पुराने targets** ठीक हुए और **20 partner-word cases** जुड़े; method35 से55 cases हुआ। नकार, tense, noun और relative pronoun का पुराना पूरा phrase coverage अलग शब्दों के साथ बचा है। Quran source और cumulative fixtures नहीं बदले। [दो failed methods का fresh recheck](native/upstream113-failure-recheck-verification.json) और बाद का पूरा82 run वास्तविक अलग परिणाम हैं।

Incoming main के सभी72 native names और मौजूदा78 names का union82 है; Python suite66 है। सभी12 बाहरी fixture files सहित130 runtime/fixture inputs तथा30 production copies/test/POM frozen रहे। पहले78/62 snapshots ऐतिहासिक हैं; अंतिम वर्तमान82/66 के परिणाम अलग links में हैं।

## वातावरण और वास्तविक touch events

[ReaderHitTest.java](../native-reader/ReaderHitTest.java) में Android **API 35**, **Robolectric 4.16.1** और **native graphics** का प्रयोग होता है। [prepare.py](../native-reader/prepare.py) production reader की Java classes को harness में लाता है। परीक्षण checkout के packaged offline Hindi assets, Tanzil अरबी पाठ और bundled `AmiriQuran.ttf` पढ़ता है।

View को `MeasureSpec.EXACTLY` से सीधे **360 px** और **510 px** पर measure तथा layout किया जाता है। ये simulated Android view के pixel coordinates हैं; इनका अर्थ किसी खास वास्तविक फ़ोन की स्क्रीन या घनत्व का परीक्षण नहीं है।

- **अरबी:** हर body और opening word की code-point सीमाएँ Android text offsets में बदली जाती हैं। वास्तविक Android `Layout` और production highlight geometry से उस शब्द का दिखाई देने वाला क्षेत्र निकाला जाता है। उसके केंद्र पर `ACTION_DOWN` और `ACTION_UP` पहुँचाए जाते हैं। सही Arabic word ID, चयनित हिंदी हिस्से, दिखाई देने वाला अर्थ और note जाँचे जाते हैं।
- **हिंदी:** हर linked segment में अक्षर, मात्रा और अंक वाली token इकाइयाँ पहचानी जाती हैं। token की दिखाई देने वाली पंक्ति के केंद्र पर वास्तविक `MotionEvent` भेजा जाता है। soft wrap होने पर coordinate उसी पंक्ति के दिखाई देने वाले हिस्से से लिया जाता है। रिक्त स्थान और विरामचिह्न word targets की गिनती में नहीं आते।
- **Fresh callback:** हर हिंदी gesture से पहले callback counter दर्ज होता है। परीक्षण नई selection callback, अपेक्षित word ID, tap/hold प्रकार और pin state माँगता है। पिछले चयन का बचा रहना सफलता नहीं बन सकता।

**दोनों तरफ़ का वास्तविक highlight:** हर forward Arabic और reverse Hindi traversal के बाद Arabic word की canonical code-point boundaries से निकले सही UTF-16 अक्षर-स्थानों का exact set जाँचा जाता है। एक जैसी वर्तनी के दूसरे occurrence का underline स्वीकार नहीं होता। वैध समूह में प्रत्येक सदस्य की अलग सीमा ली जाती है; बीच के standalone pause marks को शब्द नहीं माना जाता। Reverse Hindi के बाद मुख्य link के सभी अपेक्षित हिंदी fragments के actual draw state भी जाँचे जाते हैं। सही callback/ID/popup रखते हुए गलत whole-clause Arabic highlight लगाने वाला isolated negative control इस नए assertion पर विफल हुआ; वास्तविक production counterpart पास हुआ।

पूरे traversal का expected ownership packaged alignment से आता है। यह runtime और डेटा की संगति जाँचता है; अर्थ की स्वतंत्र पुष्टि के लिए नीचे के authored fixtures अलग भूमिका निभाते हैं।

## पारा 23–30 का पूरा traversal

हर पारे की सीमा ऐप के [Tanzil metadata](../../../source-vault/tanzil/quran-data.js) से निकलती है और canonical अरबी rows से आयत/शब्द संख्या सत्यापित होती है। हर पारे का अलग method दोनों चौड़ाइयों पर चलता है। वर्तमान harness में हर हिंदी target **collapsed** और **expanded clause** दोनों layouts में जाँचा जाता है; साथ में हर अरबी body/opening target भी tap होता है।

इस scope में meaningful unlinked Hindi text स्वीकार नहीं किया जाता। हर Arabic link को दिखाई देने वाले हिंदी अर्थ-अक्षर रखने होते हैं। बचा हुआ multiword link अपने प्रत्येक अरबी सदस्य का अलग, भरा हुआ base meaning, context meaning और teaching note रखता है। दिखाई देने वाला popup और note भी जाँचा जाता है।

**ऐतिहासिक प्रमाण की सीमा:** पारा 23 का पहला focused receipt पूरे हिंदी traversal के collapsed layout का है। बाद में upstream integration के साथ पूरा expanded traversal जुड़ा। पारा 24, 25, 26, 27, 28 और 29 के दर्ज focused runs दोनों layouts चलाते हैं; पारा 23 सहित सभी आठों पारों का expanded traversal अब अंतिम 82-method रन में भी पास है।

## स्वतंत्र अर्थ और प्राथमिक चयन के fixtures

| Fixture | स्वतंत्र अपेक्षा | Native जाँच |
|---|---|---|
| [literal-cases.json](literal-cases.json) | अरबी शब्द के लिए reviewer द्वारा चुने हिंदी anchor और सटीक हिस्से | वास्तविक Arabic tap के बाद highlighted अर्थ-अक्षरों का exact set; गलत अतिरिक्त हिस्सा भी विफलता है। अंतिम method सभी आठ पारों का प्रतिनिधित्व माँगता है। |
| [note-cases.json](note-cases.json) | अलग base, context और note का अपेक्षित अंश | वास्तविक Arabic tap, सही ID, exact base, popup में context और दिखाई देने वाला note। base/context अलग हों तो अलग `आम अर्थ:` पंक्ति भी आवश्यक है। |
| [reverse-cases.json](reverse-cases.json) | `{ref, anchor, text, word}` में स्वतंत्र रूप से लिखा मुख्य अरबी शब्द | हर चयनित हिंदी token पर tap और hold, दोनों layouts और दोनों चौड़ाइयाँ; अपेक्षित word runtime span owners या forward highlight से नहीं निकाला जाता। |

Reverse anchor एक ही clause के भीतर और शुरुआती बिस्मिल्लाह सहित पूरे दिखाए गए हिंदी पाठ में unique रखा जाता है, ताकि expanded layout का line break या opening में दोहराया पाठ उसे न बदले। Reverse fixture का हर gesture selection साफ़ करके शुरू होता है; expanded रूप के लिए clauses फिर खोले जाते हैं। इसके बाद भी नई callback आवश्यक है। Hold के लिए Android के long-press और tap timeout से आगे simulated main looper बढ़ाया जाता है; सही word, note visibility और pinned state जाँची जाती है। Fixtures की संख्या उनका कवरेज बताती है—उसे पूरे अरबी व्याकरण की सभी संभावित व्याख्याओं का प्रमाण नहीं माना गया है।

## बिस्मिल्लाह और सिद्ध reader regression

`shortSurahBismillahKeepsFourExactWordMeaningsAtBothWidths` सूरह **67–114 की सभी 48 शुरुआतों** में बिस्मिल्लाह के चारों शब्द जाँचता है। साझा template में केवल “जो” और अंतिम “है” के span owners सुधारे गए हैं; पूरा वाक्य और popup की भाषा अपरिवर्तित है। “जो” का primary शब्द 3/shared शब्द 4 है; “है” का primary शब्द 4/shared शब्द 3 है। स्वतंत्र forward expectations में दोनों शब्दों के गैर-सन्निहित हिंदी हिस्सों का exact character set लिया जाता है; reverse targets अलग तय हैं।

सुधरे method का [वास्तविक targeted run](native/bismillah-shared-verification.json) दोनों चौड़ाइयों और collapsed/expanded दोनों layouts में **192 opening instances**, **768 Arabic taps**, **3,264 fresh Hindi tap/hold checks**, और इनमें **768 स्पष्ट “जो”/“है” checks** पास करता है। हर हिंदी token पर tap, हर पुराने पहले token पर hold और अंतिम “है” पर अतिरिक्त hold है। Expanded तैयारी में पहले अलग अरबी शब्द चुना जाता है; नई Hindi callback, exact `:B:` identity, pin state, दोनों तरफ़ का सटीक highlight, meaning और note जाँचे जाते हैं। इसी run में प्रभावित पुराने literal method के **39 Arabic selections, 510 px पर**, पास हुए। पहले का 96-instance receipt ऐतिहासिक रूप में सुरक्षित है। पारे के पूरे traversal में opening targets भी शामिल होते हैं।

पुराने reader route पर **36:28 में “आसमान से” का “से”** word 9 के बजाय पड़ोसी word 10 चुनता था। मूल code का विफल negative control और fixed code का tap/hold, दोनों layouts तथा दोनों चौड़ाइयों वाला प्रमाण [native/reader-route-verification.json](native/reader-route-verification.json) में है।

## पुराने पारा 1–22 की regression सीमा

[native/prior-juz-coverage.json](native/prior-juz-coverage.json) और [native/coverage-map.json](native/coverage-map.json) के अनुसार **19 dedicated traversal methods** दोनों चौड़ाइयों पर निम्न unique scope रखते हैं:

| प्रति चौड़ाई का scope | दर्ज संख्या |
|---|---:|
| आयतें | 3,732 |
| Arabic body words | 56,890 |
| Opening words | 136 |
| मौजूदा linked Hindi token targets, collapsed | 122,539 |
| पारा 17–20 के अतिरिक्त expanded Hindi targets | 21,485 |

पिछले सुधारों के चुने हुए literal, note, boundary, hold और shared-owner regressions अतिरिक्त हैं। पुराने broad `OneToTen`, `TenToTwenty` और `TwentyToThirty` traversal methods Arabic coverage बढ़ाते हैं; उन्हें पूरे हिंदी reverse traversal का प्रमाण नहीं गिना जाता।

इस पुराने scope में **256 meaningful unlinked Hindi segments** की read-only inventory है, जिसमें अलग फ़ातिहा asset के पाँच हिस्से भी शामिल हैं। पुराने reverse traversal उन्हें छोड़ते हैं। वे इस दर्ज चरण में **सुधारे या नए सिरे से अर्थ-जाँचे हुए नहीं हैं**; उनकी गिनती successful Hindi tap targets में नहीं जोड़ी गई है। यह पिछले सुधारों का regression है, पारा 1–22 की नई संपूर्ण semantic audit नहीं।

## प्रमाण और निष्कर्ष की सीमा

Focused runs से पहले input hashes लिए जाते हैं; बाद में assets, fixtures, font और metadata के hashes मिलाए जाते हैं। Executed test और prepared production source copies भी checkout से मिलती हैं। Receipt, Maven log और Surefire XML साथ रखे जाते हैं। XML से environment-properties हटाए गए हैं; test cases, परिणाम और output सुरक्षित हैं।

यह native Android simulation, token-center gestures, चुने हुए boundary regressions और independently authored expectations का प्रमाण है। यह हर pixel, हर glyph position, हर font/device configuration, सभी व्याख्याओं या मानव विद्वान द्वारा की गई scholarly review का दावा नहीं करता। अंतिम frozen inputs पर स्थानीय पूरा suite पास है। GitHub/build तथा merge का परिणाम संबंधित PR और main revision के checks में अलग दर्ज होता है।

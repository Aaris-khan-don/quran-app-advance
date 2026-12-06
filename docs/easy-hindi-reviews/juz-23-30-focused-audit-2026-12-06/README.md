# पारा 23–30: अंतिम अर्थ, शब्द और रीडर समीक्षा

आसान हिंदी संस्करण **1.3.20** में पारा 23 से 30 की **2,504 आयतें**, **20,543 मुख्य अरबी शब्द** और **312 शुरुआती बिस्मिल्लाह शब्द** क्रम से पढ़े और जाँचे गए हैं। इस समीक्षा में **2,142 आयतों का डेटा सुधरा**, जिनमें **476 पूरे हिंदी तर्जुमों का पाठ बदला**। तंज़ील का मूल अरबी पाठ अपरिवर्तित है।

## पारा अनुसार परिणाम

सीमाएँ ऐप की [तंज़ील पारा-सूची](../../../source-vault/tanzil/quran-data.js) और [canonical अरबी डेटा](../../../source-vault/tanzil/quran-uthmani.txt) से ली गई हैं।

| पारा | पहली–आख़िरी आयत | कुल आयतें | मुख्य अरबी शब्द | शुरुआती शब्द | सुधारी गई आयतें | बदले पूरे तर्जुमे |
|---|---|---:|---:|---:|---:|---:|
| [23](juz-23-summary.json) | 36:28–39:31 | 357 | 2,628 | 12 | 189 | 32 |
| [24](juz-24-summary.json) | 39:32–41:46 | 175 | 2,520 | 8 | 132 | 27 |
| [25](juz-25-summary.json) | 41:47–45:37 | 246 | 2,668 | 16 | 194 | 37 |
| [26](juz-26-summary.json) | 46:1–51:30 | 195 | 2,612 | 24 | 168 | 52 |
| [27](juz-27-summary.json) | 51:31–57:29 | 399 | 2,528 | 24 | 329 | 85 |
| [28](juz-28-summary.json) | 58:1–66:12 | 137 | 2,618 | 36 | 137 | 80 |
| [29](juz-29-summary.json) | 67:1–77:50 | 431 | 2,661 | 44 | 429 | 84 |
| [30](juz-30-summary.json) | 78:1–114:6 | 564 | 2,308 | 148 | 564 | 79 |
| **कुल** | **36:28–114:6** | **2,504** | **20,543** | **312** | **2,142** | **476** |

“सुधारी गई आयत” का अर्थ source row में तर्जुमा, सारांश, शब्दार्थ, व्याख्या या alignment का बदलाव है। “बदला पूरा तर्जुमा” `fullAyahEasy` के पाठ का कोई बदलाव है; इसमें विरामचिह्न भी गिने हैं। उदाहरण के लिए पारा 26 की 52 ऐसी आयतों में 46:7 का एक बदलाव केवल comma का है। तुलना प्रारंभिक main `1a24e8dc3a32a5a464f758a5626360f59cb5d537` से है; बीच में मिले पारा 17–20 के सुधार `a3eca8bb56d9e4b74e98eca3863b1ba4926708d9` से समाहित किए गए हैं।

[स्वतंत्र अंतिम गिनती](final-independent-counts.json) ने दोनों baselines, सभी आठ summaries और changed-reference सूचियों का मिलान किया है। इन दोनों baselines के बीच अंतिम आठ पारों के scoped source rows समान हैं।

## बीच में आए main सुधार

इस कार्य के दौरान [PR #113](https://github.com/sundamunda299-rok/quran-app-advance/pull/113) main में आया। उसकी पारा 23–24 की सभी **532 source rows**, **443/83/2 fixtures** और आठ review ledgers हमारे जाँचे हुए संस्करण से समान निकले। उसके सभी 11 दस्तावेज़, newline-aware literal matcher, सूरह 37–41 का स्वतंत्र बिस्मिल्लाह test, चार अतिरिक्त native test names और चार अतिरिक्त Python tests सुरक्षित रखे गए हैं। अंतिम suite में main के सभी **72 native methods** समेत **82 methods** हैं। [Source](upstream113-source-review.json), [fixtures](upstream113-fixture-review.json), [तकनीकी तुलना](upstream113-technical-review.json) और [integration record](upstream113-integration.json) उपलब्ध हैं।

तालिका पूरे कार्य के प्रारंभिक baseline की गिनती है। PR #113 के 321 सुधरे source rows और 59 बदले तर्जुमे इसमें शामिल हैं; उसके बाद वाले नए PR का source delta **1,821 आयतें और 417 पूरे तर्जुमे** है।

## पढ़ने और अर्थ तय करने की विधि

हर पारा अलग लिया गया। प्रत्येक आयत में अरबी शब्द, वाक्य का संदर्भ, हिंदी तर्जुमा, सारांश, सभी वास्तविक word popups, अतिरिक्त glossary notes तथा हिंदी के primary/shared owners पढ़े गए। संबंधित जालंधरी अनुवाद को आयतों के छोटे हिस्सों में खोला गया। शब्द और व्याकरण की शंकाओं के लिए Quranic Arabic Corpus और इब्न कसीर, तबरी, क़ुर्तुबी, सअदी तथा बग़वी के प्राथमिक पाठ खोले गए; प्रत्येक reviewer के ledger में इस्तेमाल किए गए URLs और वास्तविक निष्कर्ष दर्ज हैं।

जहाँ अलग व्याख्याएँ हैं, नोट चुने हुए हिंदी अर्थ और दूसरे प्रमाणित अर्थ का भेद बताता है। किसी दूसरे पाठभेद को ऐप के canonical अरबी शब्द की जगह नहीं रखा गया। क्रिया, सर्वनाम, नकार, कारक-संबंध और हिंदी में आवश्यक जोड़े गए शब्दों का संबंध अलग समझाया गया है। कई शब्दों का संयुक्त भाव होने पर प्रत्येक अरबी सदस्य का अपना मूल अर्थ और स्पष्ट छोटा contextual note सुरक्षित है।

पारा 29 की [सभी 431 आयतों](juz-29-independent-secondary-coverage.json) और पारा 30 की [सभी 564 आयतों](juz-30-independent-secondary-coverage.json) का स्वतंत्र दूसरा पठन भी पूरा है। पारा 30 में पाँच अलग secondary scopes मिलकर ठीक 564 unique आयतें और सभी 148 opening words कवर करते हैं; अंतिम पढ़े गए सभी row hashes वर्तमान source से मेल खाते हैं और कोई unresolved finding नहीं है। पहले पारों के प्राथमिक तथा स्वतंत्र जाँच रिकॉर्ड इसी फ़ोल्डर में अलग सुरक्षित हैं।

Scripts ने पढ़ने के लिए सीमित अंश दिखाए, handwritten अपेक्षाएँ जाँचीं, डेटा तैयार किया और touch events चलाए। अर्थ स्वीकार करने के निर्णय संबंधित वास्तविक पढ़ाई के निष्कर्ष हैं।

## प्रमुख सुधार

| स्थान | सुधार और उसका असर |
|---|---|
| **36:28** | “आसमान से” के छोटे “से” पर पुराने route में पास का अरबी शब्द चुना जा सकता था। अब पूरे क़ुरआन में वही सटीक glyph-bound route चलता है। मूल विफलता और सही tap/hold का अलग नियंत्रण प्रमाण उपलब्ध है। |
| **71:4** | “वह तुम्हारे गुनाह माफ़ कर देगा” में कर्ता स्पष्ट करके “अल्लाह तुम्हारे गुनाह माफ़ कर देगा” किया। पहले चार शब्दों का बड़ा समूह अलग हुआ; `मिन` का मूल “से/में से” और माफ़ी के वाक्य में उसका संबंध समझाया गया। |
| **73:10** | तीन शब्दों का पूरा समूह अलग किया। `हज्रन` का अलग होना और `जमीलन` का अच्छा/सुंदर ढंग अलग अर्थों तथा चयन से जुड़े; पूरा स्वाभाविक हिंदी वाक्य सुरक्षित रहा। |
| **81:19** | संदेश पहुँचाने वाले रसूल के कथन और संदेश के स्रोत का अंतर स्पष्ट हुआ; “कलाम” की जगह सामान्य पाठक के लिए “संदेश” रखा गया। |
| **98:5** | `ٱلْقَيِّمَةِ` का popup गलत “क़यामत” और हिसाब के दिन की व्याख्या दिखाता था। अब “सीधी/सही” तथा यहाँ सीधे, सही दीन का नोट मिलता है। |
| **107:5** | “नमाज़ से ग़ाफ़िल रहते हैं” को सहज “अपनी नमाज़ की परवाह नहीं करते” किया; `साहून` का संदर्भ और उससे जुड़े पुराने glossary label भी ठीक हुए। |
| **112:2** | “मोहताज” वाला वाक्य अब “अल्लाह को किसी की ज़रूरत नहीं; सबको उसी की ज़रूरत है।” है। `अस-समद` का पूरा संयुक्त भाव और शब्दार्थ नोट साथ रहते हैं। |
| **95:6, 97:1, 101:6/8, 103:3** | अपवाद-संबंध के “के”, “हमने” के “हम/ने”, और “जिसके/उनके” के कारक हिस्सों के लिए अलग primary/shared owners रखे गए। केवल वाक्य में पास होने से किसी पड़ोसी अरबी शब्द को owner नहीं माना गया। |

इन्हें और अन्य चयनित सुधारों को **6,021 literal-selection**, **3,406 base/context/note** और **4,714 स्वतंत्र Hindi reverse** cases में दर्ज किया गया है। पूर्ण traversal प्रत्येक अरबी target और प्रत्येक linked हिंदी token को जाँचता है; ये अतिरिक्त handwritten fixtures अर्थ तथा मुख्य reverse owner की स्वतंत्र अपेक्षाएँ देते हैं।

## बिस्मिल्लाह और तकनीकी सुधार

सूरह **67–114 की सभी 48 शुरुआतों** में चारों बिस्मिल्लाह शब्दों के लिए अलग test है। साझा template में “जो” अब अरबी शब्द 3 के साथ शब्द 4 से भी जुड़ता है; अंतिम “है” शब्द 4 के साथ शब्द 3 से भी। पूरा हिंदी वाक्य और popup wording सुरक्षित है। दोनों layouts तथा दोनों चौड़ाइयों में exact forward highlights, अलग reverse targets, नए callbacks, tap/hold, अर्थ, note और pin state जाँचे जाते हैं। विवरण [साझा बिस्मिल्लाह प्रमाण](native/bismillah-shared-verification.json) में है।

पूरे traversal में सही word ID के साथ **अरबी में सही अक्षर-स्थानों और हिंदी में सही चुने हिस्सों** की जाँच जोड़ी गई है। दो जगह एक जैसी अरबी वर्तनी होने पर भी केवल सही स्थान स्वीकार होता है। जानबूझकर सही ID लेकिन गलत पूरे-clause underline वाला अलग परीक्षण विफल हुआ; असली code उसी जाँच में पास हुआ। [स्वतंत्र तकनीकी समीक्षा](final-native-strengthened-review.md) और [नियंत्रण परिणाम](native/reverse-paint-negative-control.json) सुरक्षित हैं।

डेटा validator अब review के अधूरे संख्यात्मक linking markers को user-visible पाठ में जाने से रोकता है। यह नियम इसी कार्य के draft 69:33 में मिली चूक से जोड़ा गया; उस draft को पुराने प्रकाशित संस्करण की गलती नहीं माना गया है। पुराने तथा नए validator के नियंत्रित परिणाम अलग दर्ज हैं।

## सत्यापन और प्रमाण

| जाँच | इस snapshot का परिणाम |
|---|---|
| पूरा हिंदी pack/export build | **PASS:** 6,229 authored + 7 फ़ातिहा आयतें |
| हिंदी संरचना validator | **PASS:** 0 missing ayahs, 0 pending clauses |
| पूरा Python test module | **PASS:** सभी 66 tests |
| अंतिम पारा 30 native run | **PASS:** 3 tests, 0 failures/errors/skips; 153.161 seconds |
| अंतिम पूरा 82-method native run | **PASS:** सभी 82 tests, 0 failures/errors/skips; 737.192 seconds |

अंतिम [82-test receipt](native/final-reader-attempt-2-verification.json) सभी वर्तमान 82 method names के ठीक एक-एक execution की पुष्टि करता है। **130 runtime/fixture inputs** तथा **30 production Java copies, test और POM** रन से पहले और बाद में समान हैं। अंतिम आठ पारों में हर चौड़ाई और हर हिंदी layout के **45,628 हिंदी targets** पास हुए: दोनों चौड़ाइयों/layouts पर कुल **182,512 हिंदी traversal taps**, साथ में **41,710 अरबी traversal taps**। स्वतंत्र reverse fixtures ने प्रत्येक चौड़ाई पर **20,624 fresh tap/hold gestures** जाँचे। ये अलग coverage श्रेणियाँ हैं; पुराने regression या अन्य methods को इन totals में जोड़कर कोई grand total नहीं बनाया गया है।

Build और Python के वास्तविक logs, समय और frozen source hashes [final-data-after-upstream113-verification.json](final-data-after-upstream113-verification.json) में हैं। Native के वास्तविक Maven logs, Surefire XML, input/copy hashes और चरणवार परिणाम [native/verification-summary.json](native/verification-summary.json) में हैं। Failed attempts और जानबूझकर असफल किए गए negative controls अलग नाम से रखे गए हैं; वे सफल अंतिम रन के स्थान पर नहीं गिने गए।

GitHub के [Verify offline content workflow](https://github.com/sundamunda299-rok/quran-app-advance/actions/workflows/verify-offline-content.yml) में PR तथा main push, दोनों पर `reader-taps` और `verify` चलते हैं। इनमें पूरा reader suite, हिंदी build/validation/tests, `assembleDebug`, `assembleRelease`, `core:lint`, `lintDebug`, `lintRelease` और `bundleRelease` शामिल हैं। प्रत्येक revision का वास्तविक परिणाम उसके checks/run में दर्ज होता है। ये सामान्य release packaging जाँचें unsigned हैं; signed release publishing का अलग manual workflow है। [वर्तमान 82/66 CI configuration की स्वतंत्र समीक्षा](post-upstream113-ci-and-snapshot-review.json) में commands और सीमाएँ दर्ज हैं।

## पुराने सुधार और जाँच की सीमा

पारा 1–22 की मौजूदा regression suite तथा वर्तमान main के सभी 72 upstream test method names अंतिम 82-method suite में सुरक्षित हैं। साझा बिस्मिल्लाह के स्वीकृत ownership बदलाव के अलावा पुरानी 3,731 runtime/export आयतें समान हैं; canonical तंज़ील डेटा और fonts भी समान हैं। [Scope integrity review](final-scope-integrity-review.json) में byte/row comparisons हैं।

यह पहले पारों की नई semantic audit नहीं है। पहले से मौजूद 256 unlinked हिंदी segments की inventory और पुराने linked targets की सटीक coverage [तकनीकी विधि](technical-method.md) में दी गई है। अंतिम आठ पारों में meaningful unlinked हिंदी स्वीकार नहीं है। Native प्रमाण API 35 पर 360/510 px के token-center तथा चुने boundary gestures का है; इसे हर physical device या हर pixel पर परीक्षण नहीं माना गया है।

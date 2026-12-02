"""Edit decision list for the GTA-6-style game video.

Each K(original, caption) keeps one contiguous run of the creator's own transcript.
  original : the words exactly as they appear in the aligned transcript (used to find the run)
  caption  : Hinglish caption, one token per original word. Special tokens:
               word+     the caption word also covers the next original word
               -         original word is spoken but not shown
               a_b       two words shown in one slot ("a b")
               {name}    marker: the next caption word's start time is exported as marks[name]
Anything not covered by a K() is cut (retakes, false starts, repeats, fillers).
"""

EDL = []


def K(orig, cap):
    EDL.append((orig, cap))


# ───────────────────────── HOOK
K("GTA 6,", "{h0} GTA 6,")
K("13 साल बेट करने के बाद", "{h1} terah saal wait karne ke baad")
K("ये सिर्फ पीएस 5 में आता है", "{h2} ye sirf PS5+ mein aata hai.")
K("और जिनके पास पीसी है वो तो", "{h3} Aur jinke paas PC hai, wo toh...")
K("और जिनके पास मोबाइल है वो तो", "{h4} Aur jinke paas mobile hai, wo toh...")
K("तो इसी चीज को देखते हुए मैंने देखा कि GTA 6 ना पीसी में है ना मोबाइल में,",
  "{h5} Toh isi cheez ko dekhte hue maine dekha ki GTA 6 na PC mein hai, na mobile mein.")
K("सोचा कि क्या उनके लिए गेम बनाएगा?", "{h6} Socha ki kya unke liye game banaya_jaaye?")
K("फिर बाद में उस गेम को प्ले स्टोर में डाल के पैसे कमाएगा।",
  "{h7} Phir baad mein us game ko Play Store mein daal ke {h7b} paise kamaye_jaaye.")
K("तो मैंने रिसाइड किया कि मैं GTA 6 जैसा एक गेम बनाऊँ।",
  "{h8} Toh maine decide kiya ki main GTA 6 jaisa ek game banaun.")
K("मैं GTA 6 जैसा पूरा कॉपी नहीं करूँगा उसको,", "{h9} Main GTA 6 jaisa poora copy nahi karunga usko,")
K("थोड़ा कॉपी तो करूँगा ना", "{h10} thoda copy toh karunga na.")
K("पर भाई मैं किसमें बनाऊँ?", "{h11} Par bhai, main kisme banaun?")
K("मैं बनाऊँगा फोन में।", "{h12} Main banaunga phone mein.")
K("तुम में से कुछ लोग मेरे को पागल समझ रहे होंगे क्योंकि मैं GTA 6 जैसा हाई क्वालिटी गेम मोबाइल में लूंगा।",
  "{h13} Tum mein se kuch log mere ko pagal samajh rahe honge, {h14} kyunki main GTA 6 jaisa high quality game mobile mein laaunga.")
K("और GTA 6 को 13 साल खुद लगे हैं बनने में", "{h15} Aur GTA 6 ko terah saal khud lage hain banne mein.")
K("पर मैं बता दूँ GTA 6 जैसा कोई हाई क्वालिटी गेम नहीं बनाऊंगा क्योंकि ऐसा गेम हम जो मोबाइल में भी चल सके और PC में भी चल सके विट अच्छी क्वालिटी और ग्राफिक के साथ।",
  "{h16} Par main bata doon, GTA 6 jaisa koi high quality game nahi banaunga, kyunki aisa game ho jo {h16a} mobile mein bhi chal sake aur {h16b} PC mein bhi chal sake, with {h16c} acchi quality aur graphics ke saath.")
K("मैंने भी यही सोचा था", "{h17} Maine bhi yahi socha tha.")
K("फिर मैंने निगेटिविटी को उठा लिया टेक दिया।", "Phir maine {h18} negativity ko utha ke {h18b} phenk diya.")
K("पर मेरे दिमाग में तभी भी नहीं चला था कैसे हो सकता है।",
  "{h19} Par mere dimaag mein tab bhi nahi chal_raha tha, kaise ho sakta hai.")
K("पर", "Par")
K("एक बार ट्राई करते हैं भले ही मेरा फोन क्लास ना हो।",
  "{h20} ek baar try karte hain, bhale hi mera phone {h20b} crash na ho.")
K("तो बिना किसी देरी के वीडियो चालू करते हैं", "{h21} Toh bina kisi deri ke video chalu karte hain.")
K("तुम इस वीडियो से पूरा सीख सकते हो कि किस तरह कैसे गेम बना सकते हैं एआई के मदद से",
  "{h22} Tum is video se poora seekh sakte ho ki kis tarah, kaise game bana sakte hain {h22b} AI ki madad se.")

# ───────────────────────── STRUCTURE
K("तो मैं गेम बनाने जैसे ही बैठा मेरे को", "{s0} Toh main game banane jaise hi baitha, mere ko")
K("समझ ही नहीं आ रहा था कहाँ से चालू करूँ, किधर से शुरू करूँ।",
  "samajh hi nahi aa raha tha {s0b} kahan se chalu karun, kidhar se shuru karun.")
K("मेरे पास कोई स्ट्रक्चर ही नहीं था।", "{s1} Mere paas koi structure hi nahi tha.")
K("एकदम मेरे एग्जाम जैसा हाल चल रहा था।", "{s1b} Ekdum mere exam jaisa haal chal raha tha.")
K("तो पहले स्ट्रक्चर बना लेते हैं।", "{s2} Toh pehle structure bana lete hain.")
K("तो मैंने एक दो घंटा स्ट्रक्चर में ध्यान दिया", "Toh maine {s2b} ek-do+ ghanta structure mein dhyan diya,")
K("और ये रहा स्ट्रक्चर मेरा।", "{s3} aur ye raha structure mera.")
K("पहला है कि स्टोरी बनाना,", "{s4} Pehla hai ki story banana.")
K("दूसरा है एक्टर्स बनाना, ऑब्जेक्ट बनाना,", "{s5} Doosra hai actors banana, objects banana.")
K("तीसरा है", "{s6} Teesra hai")
K("स्टोरी को गेम में डालना, एनिमेट करना, गेम प्ले होना।", "story ko game mein daalna, animate karna, gameplay+ hona.")
K("छोटा है।", "{s7} Chautha hai")
K("बर्क फिक्स करना है। पाँचवाँ है।", "bug fix karna. - {s8} Paanchwa hai")
K("इसको और ज्यादा एडवांस करना है।", "isko aur zyada advance karna hai.")
K("ये पाँच स्टेप्स है", "{s9} Ye paanch steps hain,")
K("और ये था मेरा सिंपल सेस्ट्रक्शन", "aur ye tha mera simple sa_structure.")
K("और कोई तुम्हें कुछ कमी लगेगी तो बता देना कमेंट में।",
  "{s10} Aur koi tumhe kuch kami lage toh bata dena comment mein.")

# ───────────────────────── STEP 1 · STORY
K("तो क्या था मैंने फोन उठाया और क्लॉक ओपन किया और उसे स्टोरी लिखाया",
  "{a0} Toh kya tha, maine phone uthaya aur {a1} Claude open kiya aur usse {a1b} story likhwayi.")
K("और हाँ मेरे को पता है ये कभी किसी एआई से स्टोरी नहीं बनाना है ना स्क्रिप्टिंग बनाना है",
  "{a2} Aur haan, mere ko pata hai ki kabhi kisi AI se story nahi banani hai, na scripting banani hai.")
K("पर मेरे पास टाइम कम था", "{a3} Par mere paas time kam tha,")
K("वरना मैं आराम से बना रहा हूँ और कोई और गेम बना दे और मैं अपॉर्चुनिटी मिस कर दूँ।",
  "warna main aaram se bana raha hoon aur {a4} koi aur game bana de, aur main {a4b} opportunity miss kar doon.")
K("तो इसलिए मैंने गेम को एक स्टोरी पूरा क्लॉक से बनाया।", "{a5} Toh isliye maine game ki ek story poori Claude se banayi.")
K("मेरे को दिक्कतें तो आई पर मैंने स्टोरी को वापस से रीबिल्ड किया उसको सही करवाया।",
  "{a6} Mere ko dikkatein toh aayi, par maine story ko wapas se {a6b} rebuild kiya, usko sahi karwaya.")
K("टाइम लगा थोड़ा फिर मैंने बना दिया।", "{a6c} Time laga thoda, phir maine bana diya.")
K("फिर हमारा पहला स्टेप होता है कंप्लीट।", "{a7} Phir hamara pehla step hota hai {a7b} complete.")

# ───────────────────────── STEP 2 · CHARACTERS
K("फिर जब मेरा पहला स्टेप क्लियर हो गया तो", "{b0} Phir jab mera pehla step clear ho gaya, -")
K("तो मैं सेकंड स्टेप की तरफ बढ़ा।", "toh main second step ki taraf badha.")
K("अब सेकंड स्टेप ये था गेम का कैरेक्टर बनाना।", "{b1} Ab second step ye tha: game ka character banana.")
K("तो मैंने क्लॉट को कहानी दिया,", "{b2} Toh maine Claude ko kahani di,")
K("फिर उससे मेरे कैरेक्टर्स के प्रॉम्प्ट लिखवाए।", "phir usse mere characters ke {b3} prompt likhwaye.")
K("उसी प्रॉम्प्ट को मैंने जेमिनाई में डाला", "Usi prompt ko maine {b4} Gemini mein daala,")
K("और मेरे को अच्छा सा", "{b5} aur mere ko accha sa")
K("कैरेक्टर का इमेज मिल गया होगा पर ऐसा तुमको लग रहा होगा",
  "character ka image mil gaya hoga... {b5b} par aisa tumko lag raha hoga,")
K("क्योंकि मेरे को पहले में इतना बेकार मिला था कि पूछूं",
  "{b6} kyunki mere ko pehle mein itna bekar mila tha ki poocho_mat.")
K("फिर मैंने कैरेक्टर को चेंज करवाया उसको एडिट करवाया", "{b7} Phir maine character ko change karwaya, usko edit karwaya.")
K("फिर बाद में दो तीन बार मैंने डाला प्रॉम्प्ट", "Phir baad mein {b7b} do-teen+ baar maine daala prompt,")
K("नहीं हो पाया", "{b7c} nahi ho paya.")
K("तो मैंने क्लॉट को और अच्छे से बताया कैसा करना है", "{b8} Toh maine Claude ko aur acche se bataya kaisa karna hai,")
K("फिर उसने ठीक किया और फिर बाद में अच्छे रिजल्ट्स मिलने लगे",
  "phir usne theek kiya aur phir baad mein {b9} acche results milne lage.")
K("फिर मैंने कार वार सबका बनाया", "{b10} Phir maine car-war+ sabka banaya.")
K("फिर उसके बाद मैंने उसका क्लियर वर्जन डाला।", "{b11} Phir uske baad maine uska clay version banaya.")
K("क्ले वर्ज़न मैंने इसलिए बनाया क्योंकि", "{b12} Clay version maine isliye banaya kyunki")
K("जब क्लॉड का ब्लेंडर वाला सिस्टम आया था", "jab Claude ka {b12b} Blender wala system aaya tha,")
K("तब जब क्लॉड 3D बनाता था तब मैंने देखा", "tab jab Claude 3D banata tha, tab maine dekha:")
K("पहले मैं किसी इमेज का क्ले वर्ज़न बना दूँ और उसको मैं दूँ क्लॉड",
  "{b13} pehle main kisi image ka {b14} clay version bana doon, aur usko main doon {b15} Claude_ko,")
K("तो क्लॉड अच्छे से उसको बना सकता है", "toh Claude acche se usko bana sakta hai,")
K("वो भी डिटेलिंग के साथ", "wo bhi detailing ke saath.")
K("और तुम इसके एग्जांपल्स भी देख सकते हैं यहाँ पर", "{b16} Aur tum iske examples bhi dekh sakte ho yahan par.")
K("इस तरह के क्वालिटी बना सकते हैं हम क्लॉड से", "Is tarah ki quality bana sakte hain hum Claude se.")
K("फिर उसके बाद हमने कैरेक्टर्स के मॉडल्स बनवाए क्लॉड से",
  "{b17} Phir uske baad humne characters ke models banwaye Claude se.")
K("फिर उसके बाद हमारा सेकंड स्टेप होता है कंप्लीट", "{b18} Phir uske baad hamara second step hota hai {b18b} complete.")

# ───────────────────────── STEP 3 · STORY INTO THE GAME
K("अब हमारा तीसरा स्टेप था", "{c0} Ab hamara teesra step tha:")
K("केक में स्टोरी", "game mein story,")
K("और स्टोरी में जो एडमिशन है उसको अच्छा कर दो", "aur story mein jo animation hai, usko accha karna.+")
K("बनाने से पहले, मेरे एक चीज की जो तुम भी तुम्हें भी बनाना चाहिए",
  "{c1} Banane se pehle maine ek cheez ki, jo tum bhi... tumhe bhi banani chahiye,")
K("और हर एक repository बनाना चाहिए।", "aur har ek {c1b} repository banani chahiye.")
K("तुम जो भी repository करो उसमें पहले ponytail वाला code पहले डाल दो",
  "{c2} Tum jo bhi repository banao, usmein pehle {c2b} ponytail wala code pehle daal do,")
K("क्योंकि तुम्हारा उससे तुम्हारे लिए code कम हो जाएगा", "{c3} kyunki - usse tumhare liye code kam ho jayega,")
K("और बेफालतू पर cloud ज्यादा code use नहीं करेगा", "aur befaltu mein Claude zyada code use nahi karega,")
K("और इससे तुम्हारे credits भी बचेंगे", "aur isse tumhare {c4} credits bhi bachenge.")
K("तो ये तुम्हारे लिए अच्छा होगा।", "Toh ye tumhare liye accha hoga.")
K("तो पहले तुम्हें repository बना लेना GitHub में जाके", "{c5} Toh pehle tumhe repository bana lena GitHub mein jaake,")
K("फिर उसके बाद", "phir uske baad")
K("cloud में आना है", "{c6} Claude mein aana hai,")
K("और तुम्हें code डाल लेना है ponytail का", "aur tumhe {c7} code daal lena hai ponytail ka.")
K("ponytail का जब install हो जाएगा", "{c8} Ponytail ka jab install ho jayega,")
K("तब तुम्हें एक अगले chat में जाना है।", "tab tumhe ek agle chat mein jaana hai.")
K("जिसमें तुम discussion कर रहे हो", "Jisme tum discussion kar rahe ho,")
K("उस chat में जाना है", "us chat mein jaana hai,")
K("और फिर तुम उससे बोलना है कि chapter wise prompt बनाओ",
  "aur phir tumhe usse bolna hai ki {c9} chapter-wise+ prompt banao,")
K("और ये सब models हैं।", "aur ye sab {c9b} models hain.")
K("तो बना के देखा, अब तुम्हें डाल देना,", "{c10} Toh bana ke dega, ab tumhe daal dena.")
K("और डाल देने के बाद,", "Aur daal dene ke baad,")
K("मेरे को रिजल्ट मिला, पर अच्छा नहीं हुआ,", "{c11} mere ko result mila, par accha nahi hua.")
K("एकदम बेकार बना था।", "{c11b} Ekdum bekar bana tha.")
K("फिर मैंने एक चीज़ देखा,", "{c12} Phir maine ek cheez dekhi:")
K("कि मेरे को पहले बनाने, एनिमेशन और स्टोरी एनिमेशन बनाने से पहले,",
  "ki mere ko - - animation aur story animation banane se pehle,")
K("पहले मेरे को कटपुतली बनाना होगा,", "pehle mere ko {c13} kathputli banani hogi.")
K("कटपुतली टाइप का जैसे कि तुम देखते हो कटपुत,", "Kathputli type ka, jaise ki tum dekhte ho, -")
K("मतलब कि एक स्टिक टाइप का, स्टिकमैन टाइप का बनाना होगा,",
  "matlab ki ek stick type ka, {c13b} stickman type ka banana hoga,")
K("कैरेक्टर्स के, प्लेसेस के,", "characters ka, places ka.")
K("फिर मैंने,", "{c14} Phir maine")
K("स्टिकमैन बनाया और थ्रैश बॉक्सेस टाइप के हाउसेस बनाया और बिल्डिंग्स",
  "stickman banaya, aur - {c14b} boxes type ke houses banaye aur buildings.")
K("फिर बाद में मैंने उसको ठीक करवाया", "{c15} Phir baad mein maine usko theek karwaya")
K("को क्लॉक बोर्ड से", "- Claude - se.")
K("फिर मैंने कहानी डाला", "{c15b} Phir maine kahani daali,")
K("और फिर बाद में मैंने वापस प्रॉम्प्ट डाला वो भी चैप्टर वाइज",
  "aur phir baad mein maine wapas prompt daala, wo bhi {c15c} chapter-wise.+")
K("चैप्टर वाइज इसलिए डाल रहा हूँ क्योंकि एक साथ में चैप्टर डालोगे तो",
  "{c16} Chapter-wise+ isliye daal raha hoon kyunki {c16b} ek saath mein chapter daaloge toh")
K("के अच्छे से पढ़ने पाएगा और बहुत सारे बक्स आएंगे", "- acche se padh nahi_payega aur bahut saare {c17} bugs aayenge.")
K("और मैं तुम्हें बता दूँ ये जो मैं गेम बना रहा हूँ वो दस चैप्टर का है",
  "{c18} Aur main tumhe bata doon, ye jo main game bana raha hoon, wo {c18b} das chapter ka hai.")
K("इसलिए मैं एक एक चैप्टर डालूँ अच्छे से बनाएगा", "{c19} Isliye main ek-ek+ chapter daalun, acche se banayega,")
K("कोई ज्यादा बक्स भी नहीं होगा", "koi zyada bugs bhi nahi honge.")
K("फिर ये सब करते हुए मेरे को तीन से चार दिन लग गया",
  "{c20} Phir ye sab karte hue mere ko {c20b} teen se chaar din lag gaye.")
K("और फिर उसके बाद हमारा ये जो तीसरा स्टेप है", "{c21} Aur phir uske baad hamara ye jo teesra step hai,")
K("वो कंप्लीट होता है", "wo {c21b} complete hota hai.")
K("पर एक चीज मैं तुम्हें बताना चाहता हूँ", "{c22} Par ek cheez main tumhe batana chahta hoon:")
K("ये जो गेम 4 दिन है, इसमें मेरा दिमाग खराब हो रहा था।",
  "ye jo 3-4+ din hain, isme mera {c22b} dimaag kharab ho raha tha.")
K("जब गेम से बन रहा था,", "{c23} Jab game - ban raha tha,")
K("इतने सारे पक्स आ रहे थे,", "itne saare {c23b} bugs aa rahe the,")
K("क्योंकि अब मैं object को cube नहीं बनाना चाहता,", "{c24} kyunki ab main object ko cube nahi banana chahta,")
K("अब मैं object को curve करना चाहता था", "ab main object ko {c25} curve karna chahta tha.")
K("और भी बहुत सारी quality में,", "{c26} Aur bhi bahut saari... quality mein,")
K("character के बोलने में, हर चीज में, छोटी-छोटी चीजों में जो जल्दी notice हो जाती है",
  "{c27} character ke bolne mein, har cheez mein, {c28} chhoti-chhoti cheezon mein, jo jaldi notice ho jaati hain,")
K("और एकदम गेम बेकार बन सकता है", "aur ekdum game bekar ban sakta hai.")
K("और उसे को fix करने में मेरा दिमाग खराब हो गया।", "{c29} Aur usko+ fix karne mein mera dimaag kharab ho gaya.")
K("मैं बार-बार research कर रहा था इसे मैं कैसे ठीक करूँ,",
  "Main baar-baar {c29b} research kar raha tha, ise main kaise theek karun.")
K("फिर उसे गलतियां होने गई, फिर मैं उस गलती को सुधारना था।",
  "Phir usse {c29c} galtiyan hoti gayi, phir main us galti ko {c29d} sudharta tha.")
K("इसी चीज में 3-4 दिन लग गया।", "{c30} Isi cheez mein 3-4 din lag gaye.")
K("वरना तो ये काम 2-3 दिन का हो सकता है।", "Warna toh ye kaam {c30b} 2-3 din ka ho sakta hai.")

# ───────────────────────── STEP 4 · BUG FIXING
K("फिर चौथा step में हम लोग आ जाते हैं, वो है Bug fixing,",
  "{d0} Phir chauthe step mein hum log aa jaate hain. Wo hai: {d0b} bug fixing.")
K("ये भी हम वही कर रहे थे", "{d1} Ye bhi hum wahi kar rahe the,")
K("इस step में तो हमें और ज्यादा detail में bug fix करना है।",
  "is step mein toh humein aur zyada detail mein bug fix karna hai.")
K("तो मैंने plan उठाया और copy उठाया और game खेलना चालू कर दिया।",
  "{d2} Toh maine pen uthaya aur copy uthayi, aur {d2b} game khelna chalu kar diya.")
K("सबसे बेकार दिन जाने वाला था", "{d3} Sabse bekar din jaane wala tha,")
K("क्योंकि", "kyunki")
K("bug fix करते-करते मेरा ही खुद दिमाग खराब हो गया", "bug fix karte-karte mera hi khud dimaag kharab ho gaya,")
K("क्योंकि game में इतने सारे bugs थे,", "kyunki game mein itne saare bugs the.")
K("मैं उसको लिखते गया", "{d3b} Main unko likhta gaya.")
K("तो मैं तुम्हें दो-तीन bugs बता देता हूँ जो मेरे को खा रहे हैं।",
  "{d4} Toh main tumhe do-teen bugs bata deta hoon jo mere ko kha rahe the.")
K("सबसे पहला है walking style, character की walking style,",
  "{d5} Sabse pehla hai walking style. Character ki walking style.")
K("character मतलब भाई लंच मार रहा है,", "Character matlab, bhai, {d5b} lunge maar raha hai.")
K("लंच मतलब समझो एक exercise होती है लंच, तुम्हें तो पता ही होगा,",
  "Lunge matlab samjho ek exercise hoti hai lunge, tumhe toh pata hi hoga.")
K("ऐसे लंच मार रहा है, अब क्या करूँ भाई?", "{d5c} Aise lunge maar raha hai. Ab kya karun bhai?")
K("फिर उसके बाद दूसरा है कि,", "{d6} Phir uske baad doosra hai ki,")
K("मतलब मूवमेंट अच्छे से हो नहीं रहा है, बॉडी पोस्चर एकदम बेकार है।",
  "matlab {d6b} movement acche se ho nahi raha hai, {d6c} body posture ekdum bekar hai.")
K("तेज था था कि गेम के सारे ऑब्जेक्ट को, सारे चीजों को कर्व करना, सारी डिटेलिंग डालना,",
  "{d7} Teesra tha - ki game ke saare objects ko, saari cheezon ko {d7b} curve karna, saari detailing daalna.")
K("उसमें तो मेरा ये तो हो जा रहा था पर दिक्कतें तो आई जा रही थी।",
  "{d8} Usme toh - ye toh ho ja raha tha, par dikkatein toh aati ja rahi thi.")
K("यही सब बंद फिर करने के कारण गेम में इतना लोड पड़ा,", "{d9} Yahi sab bug fix karne ke kaaran game mein itna {d9b} load pada,")
K("इतना लोड पड़ा कि अब ये मोबाइल में भी नहीं चल पा रहा।", "itna load pada ki ab ye {d9c} mobile mein bhi nahi chal pa raha.")
K("मतलब कि लैग कर रहा है, चल तो जा रहा है पर मोबाइल में नहीं चल पा रहा।",
  "{d10} Matlab ki lag kar raha hai. Chal toh ja raha hai, par mobile mein nahi chal pa raha.")
K("मैं रिकॉर्डिंग तो नहीं कर पाया पर", "{d11} Main recording toh nahi kar paya, par")
K("क्लॉड को ही रिकॉर्डिंग करने को बोल दिया था गेम को,", "Claude ko hi {d11b} recording karne ko bol diya tha game ki.")
K("और ये तो मैं स्क्रीन में दिख रहा है ना दो तीन मिनट, दो तीन सेकंड के बाद।",
  "Aur ye toh - screen mein dikh raha hai na, - - - do-teen+ second ke baad.")
K("पर मैंने कोशिश किया और मेरे को इसको करने में कब से कम सात आठ दिन लग गए इसको करते हुए",
  "{d12} Par maine koshish ki, aur mere ko isko karne mein kam se kam {d12b} saat-aath+ din lag gaye isko karte hue.")

# ───────────────────────── OUTRO · NEXT + BONUS
K("अगला मैं किसी ऊपर बनाऊं,", "{e0} Agla main kiske upar banaun?")
K("किस app को clone,", "{e0b} Kis app ko clone,")
K("किस game को clone करूं,", "{e0c} kis game ko clone karun,")
K("किस चीज को video बनाऊं,", "kis cheez ka video banaun,")
K("तुम बता देना,", "{e0d} tum bata dena.")
K("मैं इस तरह की AI का trend लाता रहूंगा", "{e1} Main is tarah ke AI ke trends laata rahunga.")
K("और ये bonus point मैं तुम्हें बताना चाहता हूं कि कोई भी तुम app बनाओ, website बनाओ, कि कोई भी चीज बनाओ, game बनाओ सब,",
  "{e2} Aur ye bonus point main tumhe batana chahta hoon ki koi bhi tum {e2a} app banao, {e2b} website banao, - koi bhi cheez banao, {e2c} game banao, sab,")
K("पर उसमें security और privacy जरूर रखना।", "par usme {e3} security aur privacy zaroor rakhna.")
K("मैं तुम्हारे फायदे के लिए बता रहा हूँ", "{e4} Main tumhare fayde ke liye bata raha hoon,")
K("और जो लोग यूज़ करेंगे जो लोग टेकिंग उनके फायदे के लिए हो", "aur jo log use karenge, - - - unke fayde ke liye bhi.")
K("क्योंकि प्राइवेसी के लिए तो तुम जानते हो पर सिक्योरिटी तो जानती हो।",
  "{e5} Kyunki privacy ke liye toh tum jaante ho, par security toh jaante_hi ho.")
K("लीके से फिर लीक ही देख लो, हैकर बार-बार हैक कर लेगा।",
  "{e5b} Leak pe phir leak hi dekh lo. {e5c} Hacker baar-baar hack kar lega.")
K("अगर मान लो कि तुमने गेम बना दी और तुमने डाल दी प्ले स्टोर में",
  "{e6} Agar maan lo ki tumne game bana di aur tumne daal di Play Store mein,")
K("तो प्ले स्टोर में कोई तुम्हारा गेम आसानी से हैक करेगा", "toh Play Store mein koi tumhara game aasani se {e7} hack karega,")
K("क्योंकि तुमने क्लॉड से बनाया है। तुमने खुद से नहीं बनाया",
  "kyunki tumne Claude se banaya hai, tumne khud se nahi banaya,")
K("ना कुछ तुमने सिक्योरिटी किया", "na kuch tumne security ki.")
K("तो तुम्हें सिक्योरिटी का ज्यादा ध्यान देना है।", "{e8} Toh tumhe security ka zyada dhyan dena hai.")
K("और इससे तुम्हारा गेम हैक नहीं होगा और ज्यादातर तुम सेफ रहोगे तुम्हारे लोग सेफ रहेंगे।",
  "Aur isse tumhara game {e8a} hack nahi hoga, aur zyadatar {e8b} tum safe rahoge, {e8c} tumhare log safe rahenge.")
K("तो यही था", "{e9} Toh yahi tha.")
K("और मैं", "Aur main")
K("हार नहीं मानूँगा।", "haar nahi manunga.")
K("मैं एक और गेम बनाने की कोशिश कर रहा हूँ।", "{e9b} Main ek aur game banane ki koshish kar raha hoon.")
K("मैं तुमको इसका अपडेट,", "{e10} Main tumko iska update,")
K("जैसे ही ये वीडियो लगेगा,", "jaise hi ye video lagega,")
K("मैं इसके लिए इसका अपडेट दूँगा तुम्हें,", "main iske liye iska update doonga tumhe,")
K("मैं किस गेम को बनाने कोशिश कर रहा हूँ।", "main kis game ko banane_ki koshish kar raha hoon.")
K("पर इस बार मैं GT6 को नहीं बनाना चाह रहा,", "{e10b} Par is baar main GTA_6 ko nahi banana chah raha.")
K("और चलते हैं, मैं तुम्हें दिखा दूँ कि मैं ये गेम कैसा बनाया मैंने, जो GT6 जैसा है।",
  "{e11} Aur chalte hain, main tumhe dikha doon ki - ye game kaisa banaya maine, jo GTA_6 jaisa hai.")
K("तो लाइक कर ले, सब्सक्राइब कर ले", "{e12} Toh like kar lo, subscribe kar lo!")

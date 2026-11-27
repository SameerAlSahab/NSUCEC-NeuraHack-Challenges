"""Intent-aware specialist signals. Operates on spell-repaired normalized text.
Returns per-record dict of binary concept flags + rule-based (label, techniques, action) and soft scores."""
import re
BR = (r"নগদ|বিকাশ|রকেট|উপায়|পাঠাও|গ্রামীণফোন|রবি|এয়ারটেল|বাংলালিংক|ডিএইচএল|bkash|nagad|upay|mcash|surecash|tap|rocket|ok ?wallet|pathao ?pay|pathao|karatoa|fedex|redx|paperfly|ecourier|steadfast|sa paribahan|dhl|janani|sundarban|sheba|"
      r"cellfin|nexuspay|aamarpay|shurjopay|ipay|paywell|sslcommerz|aramex|ups|carrybee|bd ?post|bangladesh post|post office|btrc|cyber police|cid|rab|dmp|nid server|brta|netflix|paypal|binance|amazon|google account|meta|tiktok|walton|samsung|apple|coca.?cola|us.?bangla|foodi|"
      r"robi|airtel|teletalk|grameenphone|banglalink|gp|skitto|foodpanda|chaldal|daraz|pickaboo|shwapno|aarong|yellow|star ?tech|bata|rokomari|shohoz|agora|ajkerdeal|bikroy|"
      r"ucb|ebl|sonali|pubali|jamuna|dutch.?bangla|dbbl|brac|islami|prime|city bank|standard ?chartered|mutual trust|eastern bank|pm education fund|nesco|palli bidyut|wasa|btcl|titas|dpdc|desco|breb|western union|bdjobs|unilever|nbr|customs|bangladesh bank|government|ministry|police|nid wing|election commission")
ROLE = r"helpline|support|security team|security unit|security|customer care|customer service|care team|refund team|agent|officer|admin|department|hr team|hr department|hr|management|fraud control|verification team|compliance|service team|official|representative|manager|recruiter|team|helpdesk|it helpdesk|billing|police unit"
SEGSPLIT = re.compile(r'\s*(?:¶|[.!?।])\s+|\s*¶\s*')
SPK = re.compile(r'^\s*(?:\[?(?:s|r|a|b|sender|you|yo|caller|group)\]?\s*(?:[a-z]+\s*)?:\s*)+')

OBJ = (r"(?:pin|otp|password|passcode|nid|cvv|cvc|expiry|card number|card details|card info|card no|ওটিপি|পিন|পাসওয়ার্ড|এনআইডি|কার্ড|"
       r"(?:6|six|4|5) ?digit(?: code)?|verification code|security code|login code|recovery code|2fa code|reset code|code ta|the code|code|jonmo ?tarikh|date of birth|dob|birth date|account number|wallet pin|secret code|passport)")
ASK = (r"(?:send|sending|submitting|entering|telling|giving|providing|sharing|updating|verifying|confirming|patha|pathan|pathao|pathiye|pathaben|den|din|dao|dien|diben|bolen|bolun|bolo|bol|share|reply|tell|give|provide|submit|enter|confirm|update|verify|secure|recover|restore|read out|read|type|forward|say|disclose|"
       r"পাঠান|দিন|দেন|বলুন|বলেন|শেয়ার|জানান|বলো|দাও|দেবেন|পাঠাও|রিপ্লাই|কনফার্ম|জমা|আপডেট|যাচাই)")
NEG = r"(?:\bna\b|\bnot\b|\bnever\b|\bdont\b|\bdon t\b|\bno\b|\bnahi\b|\bkokhono\b|\bkhono\b|\bkarur\b|না|কখনো|কখনও|দেবেন না|নয়|\bdo not\b|\bshould not\b|\bwon t\b|\bwe never\b|\bonly with\b)"
SENS_WORD = re.compile(OBJ)

def has(p, s): return re.search(p, s) is not None

def cred_request(seg):
    """positive request for sensitive credential within one clause; negations / only-with suppress."""
    toks = seg.split()
    n = len(toks)
    obj_re = re.compile(r'^(?:' + OBJ + r')$')
    ask_re = re.compile(r'^(?:' + ASK + r')$')
    obj_idx = [i for i, w in enumerate(toks) if obj_re.match(w) and w not in ('code', 'the', 'ta')] + \
              [i for i, w in enumerate(toks) if w == 'code' and i > 0 and toks[i-1] in ('digit', 'security', 'verification', 'login', 'secret', 'recovery', '2fa', 'reset', 'confirmation', 'sent', 'that', 'this', 'the', '6', 'six', '4', '5', 'ei', 'eta', 'oi')]
    obj_idx += [i for i, w in enumerate(toks) if w == 'card' and i+1 < n and toks[i+1] in ('number', 'no', 'details', 'info', 'nombor', 'cvv', 'pin')]
    obj_idx += [i for i, w in enumerate(toks) if w == 'account' and i+1 < n and toks[i+1] in ('number', 'no', 'details', 'info')]
    obj_idx += [i for i, w in enumerate(toks) if w == 'birth' and i >= 2 and toks[i-2] == 'date' and toks[i-1] == 'of']
    obj_idx += [i for i, w in enumerate(toks) if w == 'code' and i+1 < n and toks[i+1] in ('ta', 'ashche', 'ase', 'asche', 'esheche', 'pathano', 'ashbe', 'aschhe')]
    obj_idx += [i for i, w in enumerate(toks) if w == 'code' and i > 0 and toks[i-1] in ('je', 'ekta', 'oi', 'ei')]
    obj_idx = sorted(set(obj_idx))
    ask_idx = [i for i, w in enumerate(toks) if ask_re.match(w)]
    NEGT = {'na', 'not', 'never', 'dont', 'no', 'nahi', 'kokhono', 'khono', 'karur', 'না', 'নয়', 'কখনো', 'কখনও', 'n', 'nai'}
    def negd(win):
        win = win.replace('na hole', '').replace('nahole', '').replace('না হলে', '')
        w = win.split()
        return any(x in NEGT for x in w) or 'only with' in win or 'do not' in win or 'don t' in win or 'দেবেন না' in win
    for i in obj_idx:
        for j in ask_idx:
            if abs(i - j) <= 7:
                lo, hi = max(0, min(i, j) - 3), min(n, max(i, j) + 4)
                win = ' '.join(toks[lo:hi])
                if negd(win): continue
                return True
    return False

BN_OBJ = re.compile('ওটিপি|পিন|পাসওয়ার্ড|এনআইডি|কার্ড নম্বর|সিভিভি')
BN_ASK = re.compile('বলুন|বলেন|পাঠান|পাঠাও|দিন|দেন|জানান|শেয়ার করুন|দাও|বলো|আপডেট|যাচাই')
def bn_cred(seg):
    if not re.search('[\u0980-\u09FF]', seg): return False
    for m in BN_OBJ.finditer(seg):
        w = seg[max(0, m.start()-25): m.end()+25]
        if BN_ASK.search(w) and not re.search('দেবেন না|বলবেন না|কাউকে|শেয়ার করবেন না|কখনো|কখনও', w): return True
    return False
def cred_request_any(text):
    return any(cred_request(s) or bn_cred(s) for s in SEGSPLIT.split(text) if s)

def feats(text, raw=''):
    """text: spell-repaired lowercase text with ' ¶ ' message delimiter and tokenised punctuation removed."""
    t = text
    f = {}
    f['conv'] = '¶' in t
    f['url'] = has(r'\burl\b|hxxps?|https?', t)
    f['phone'] = has(r'\bphnum\b', t)
    f['ussd'] = has(r'\*\s*\d{2,4}\s*[\*#]|\bdial\b|ডায়াল', t)
    sqx = t.replace(' ', '')
    photo_cred = (
        has(r'\bphoto\b.{0,25}\b(?:nid|passport|id card|both sides|oth sides)\b|\b(?:nid|passport)\b.{0,20}\bphoto\b|\bphoto of (?:your|yuor|ur) n', t)
        and not has(r'\bpassport\s+size\s+photo|\b(?:bring|interview|office|transcripts|in person)\b', t)
    )
    f['cred'] = cred_request_any(t) or photo_cred or (has(r'(?:enter(?:ing)?|send(?:ing)?|share|sharing|tell|give|provide|submit|read|reply)(?:out|with)?(?:me|us)?(?:the|your|yur|ur|ar)?(?:card|cvv|pin|otp|password|nid)', sqx) and not has(r'(?:never|dont|donot|not)(?:share|give|tell|send)', sqx))
    f['mistake'] = has(r'(?:bhul|vul|ভুল|accident|wrong|mistak|mistake|bhool|galot|vool)', t) and has(r'(?:ferot|firiye|back|return|ফেরত|ফিরিয়ে|ferat|refund)', t) and has(r'(?:tk|taka|টাকা|\d+|money|recharge|flexi|balance|paisa|poisha)', t) and has(r'(?:sent|came|came to|arrived|ashe|eshe|esheche|asche|pathai|pathaisi|pathiye|chole|gese|gelo|diye|paathai|pathano|transfer|recharge|flexi|পাঠ|চলে|দিয়ে|এসেছে|disi|korsi|kore)', t)
    f['won'] = has(r'\b(?:won|win|winner|winners|jit|jitechen|jitechhen|jiteche|jitesen|jitlen|jitar|jitbe|jite|selected|select|lucky ?draw|lucky|congratulations|congrats|congratulation|abhinandan|giveaway|mystery box|spin|eligible|reward|rewards|prize|gift|gifts|bonus|stipend|arrears|allowance|airdrop|voucher|free iphone|free)\b|জিত|অভিনন্দন|লাকি|পুরস্কার|উপহার|বোনাস|নির্বাচিত|সিলেক্ট|গিফট', t)
    f['won_strong'] = has(r'\b(?:won|win|winner|winners|jitechen|jitechhen|jiteche|jitesen|jitlen|jitar|jite|selected|select|selectd|congratulations|congrats|giveaway|mystery box|spin and win|spin the wheel|you are eligible|eligible|lucky ?draw|lucky winner|stipend|arrears|prize|reward|peyechen|peyecho|peyeche|free gift|gift for you|gift from|eid salami|iphone|laptop|toyota|smartphone)\b|জিত|অভিনন্দন|লাকি|পুরস্কার|উপহার|নির্বাচিত|বোনাস|ক্যাশব্যাক জিত|সিলেক্ট|গিফট', t)
    sq = t.replace(' ', '')
    f['won_strong'] = f['won_strong'] or has(r'select(?:ed|hy|e)|jitechen|jitesen|congratulation|congrats|youhavewon|luckydraw', sq)
    f['won_strong'] = f['won_strong'] or (has(r'\bgiving free\b.{0,20}\b(?:tk|taka)\b|\bfree\s+(?:tk|taka)\s*\d|\bfree\s+\d+\s*(?:tk|taka)\b', t) and not has(r'\b(?:cashback|free (?:home )?delivery|free shipping|buy \d+ get \d+)\b', t))
    f['claim'] = has(r'claim', sq) or has(r'\b(?:claim|receive|collect|pete|pabo|paben|redeem|release|unlock|withdraw|get your|open your box|connect)\b|পেতে|ক্লেইম|ক্লেম', t)
    f['pay'] = has(r'(?:\b(?:pay|paying|deposit|transfer|paybe|pay korun|jama|dite hobe|enroll with)\b.{0,40}\b(?:fee|charge|duty|tax|vat|tk|taka|charges|fine|deposit|cost|amount|bkash|nagad|rocket|upay)\b|\b(?:fee|charge|duty|tax|vat|deposit|fine|cost|charges)\b.{0,30}\b(?:pay|din|dite|korun|deposit|required|lagbe|hobe|first|needed)\b|\bpay\b.{0,25}\b(?:tk|taka|\d)|\bsend (?:tk|taka|money|\d)|\b(?:tk|taka) ?[\d,]+ ?(?:pathan|din|send|pay|dite)|\b(?:pathan|send|din|den|dite) ?(?:tk|taka)|জমা|পরিশোধ|(?:ফি|চার্জ|শুল্ক|ডিউটি|প্রসেসিং).{0,25}(?:দিন|দিতে|পরিশোধ|জমা|বিকাশ|নগদ|রকেট)|(?:দিন|পরিশোধ|জমা).{0,25}(?:ফি|চার্জ|শুল্ক)|টাকা.{0,15}(?:দিন|পাঠান|পাঠাতে|বিকাশ|নগদ)|পে করুন|\bpaid? .{0,20}(?:fee|charge|duty)|\binvest\b.{0,15}(?:tk|taka|\d)|\benroll\b.{0,15}(?:tk|taka|\d)|\bfee (?:din|dite|lagbe)\b|\b(?:pay|py)\b.{0,12}\b(?:tk|taka)\b)', t)
    f['fee_word'] = has(r'\b(?:fee|charge|charges|deposit|duty(?!\s+free\b)|invest|investment|tax|vat|fine|dirham)\b|ফি|চার্জ|শুল্ক|ডিপোজিট|বিনিয়োগ', t)
    sq = t.replace(' ', '')
    f['pay'] = f['pay'] or has(r'(?:fee|charge|charges|duty)(?:tk|taka)?\d+(?:tk|taka)?(?:din|dite|diye|pay|korun|pathan|deposit|bkash|nagad|rocket|upay)', sq) or has(r'(?:bkash|nagad|rocket|upay|mcash) korun|(?:bkash|nagad|rocket|upay|mcash)e?(?:pathan|korun|send)', sq)
    f['click'] = has(r'\b(?:click|tap)\b|ক্লিক', t)
    f['link'] = has(r'\b(?:click|tap|open|visit|login|log in|go to|jan|ei link|link e|link a|link ei|follow|follow the link)\b|ক্লিক|লিংক|ক্লিক করুন|এ যান|ভিজিট', t) and (f['url'] or has(r'\blink\b|লিংক|এ ক্লিক|ক্লিক', t))
    f['link_pure'] = f['url'] and has(r'\b(?:click|tap|visit|open|go to|jan|verify|update|confirm|claim|login|log in|check|track|follow|complete|secure|restore)\b|ক্লিক|এ যান|ভিজিট|যান|এখানে', t)
    f['join'] = has(r'\b(?:join|joyn|register|enroll|install|download|connect|complete|apply|signup|sign up|add)\b|যোগ দিন|জয়েন|ডাউনলোড|ইনস্টল|রেজিস্ট|জয়েন করুন|যোগ|যোগদান', t)
    f['contact'] = has(r'\b(?:call|calls|whatsapp|whats app|reply|contact|message us|dm|inbox|text us|yogajog|jogajog|call korun|ring)\b|কল|যোগাযোগ|হোয়াটসঅ্যাপ|ইনবক্স', t) and (f['phone'] or has(r'\bwhatsapp\b|হোয়াটস|\binbox\b|\bdm\b', t))
    f['urgent'] = has(r'\b(?:urgent|immediately|immediate|asap|now|today|tonight|within|expire|expires|expired|expiry|deadline|last warning|final notice|final warning|last chance|ekhoni|ekhuni|ekhon|ekhon e|jaldi|quickly|hurry|otherwise|or else|else|na hole|nahole|nile|suspend|suspended|block|blocked|closed|close|cancel|cancelled|banned|returned|permanent|limited time|hours|ghontar|ghontay|ghonta|minutes|minute|moddhe|moddhey|aj e|ajkei|shesh|expires in)\b|এখনই|এখন|জরুরি|অবিলম্বে|ঘণ্টা|ঘন্টা|মিনিটের|বন্ধ|ব্লক|না হলে|নইলে|সতর্ক|ফেরত|সাসপেন্ড|দ্রুত', t)
    f['threat'] = has(r'\b(?:suspend|suspended|block|blocked|close|closed|closure|cancel|cancelled|banned|returned|permanent|na hole|nahole|nile|otherwise|or else|will be|jabe|hobe|off hoye|band hoye|locked|deactivate|deactivated|terminated|legal action|arrest|restricted)\b|বন্ধ|ব্লক|না হলে|নইলে|ফেরত|সাসপেন্ড|যাবে', t) and has(r'\b(?:suspend|suspended|block|blocked|close|closed|closure|cancel|cancelled|banned|returned|permanent|off|band|locked|deactivate|deactivated|terminated|legal|arrest|restricted|jabe|hobe)\b|বন্ধ|ব্লক|ফেরত|সাসপেন্ড', t)
    f['parcel'] = has(r'\b(?:parcel|package|courier|customs|delivery|deliver|delivered|shipment|consignment|cargo|order|rider|booking|tracking)\b|পার্সেল|কুরিয়ার|ডেলিভারি|কাস্টমস|প্যাকেজ|শুল্ক|ঠিকানা', t)
    f['parcel_prob'] = has(r'\b(?:hold|held|atke|atkeche|atkese|atke ase|atkano|failed|could not|unable|unsuccessful|incomplete|vul|wrong address|wrong street address|returned|return|customs|duty|storage|redeliver|redelivery|re delivery|reschedule|address|confirm|unclaimed|pending|undelivered|stuck|pending customs|exception)\b|আটক|ব্যর্থ|ঠিকানা|শুল্ক|কাস্টমস|আটকে|ফেরত', t)
    f['addr_conf'] = has(r'\b(?:address|ঠিকানা)\b.{0,40}\b(?:confirm|update|verify|verification|incomplete|vul|wrong|error|correct|dite|din)\b|\b(?:confirm|update|verify|correct|incomplete|wrong)\b.{0,30}\baddress\b|ঠিকানা.{0,30}(?:আপডেট|কনফার্ম|ভুল|যাচাই)|ভুল\s+ঠিকানা', t)
    f['parcel_ok'] = has(r'\b(?:out for delivery|will arrive|arrive by|arrived|delivered|has been shipped|shipped|ship hoyeche|ship hoise|reached|hub|collect from|branch|cod|ready rakhun|expected delivery|dispatched|is on the way|on its way|pickup|picked up|handed over|rider|delivery today|deliver hobe|ajke deliver|will be delivered|track)\b|পৌঁছে|ডেলিভারি হবে|শিপ|পৌছে|ডেলিভারি করা হবে', t)
    f['job'] = has(r'\b(?:earn|income|earning|earnings|salary|commission|invest|investment|investing|profit|profits|double|doubled|guaranteed|guarantee|per task|each task|tasks|task|like videos|like korle|watch and like|part.?time|work from home|like (?:korle|e|kore)|per like|wfh|freelanc\w*|crypto|usdt|bitcoin|btc|airdrop|arbitrage|trading|trader|forex|binary|signals|mlm|referral|visa|work permit|abroad|data entry|recruit\w*|vacancy|hiring|ludo|betting|bet|casino|ai bot|bot|capital|returns?|weekly|monthly|payout|withdraw)\b|আয়|ইনকাম|বেতন|কমিশন|বিনিয়োগ|লাভ|ঘরে বসে|কাজ|চাকরি|টাস্ক|ক্রিপ্টো|প্রফিট|জব|লোক নিচ্ছে|লোক নিয়োগ|রেজিস্ট্রেশন ফি|কামাই|নিয়োগ|ভিসা', t)
    job_uncond = has(r'\b(?:kamai|complete \d+ tasks?|tasks?\b.{0,60}\b(?:commission|refund)|(?:commission|refund)\b.{0,60}\btasks?|product review|task unlock|unlock tasks|beton|ghor theke kaj|registration fee|like (?:korle|kore|e) .{0,20}(?:taka|tk)|per like|per task|each task|like videos|watch and like|double your|doubled|guaranteed (?:profit|income|return)|profit guaranteed|\d+ ?% (?:profit|return|weekly|daily|monthly|winning)|arbitrage|ai bot|mlm|binary|ludo)\b|কামাই|রেজিস্ট্রেশন ফি|নিশ্চিত ইনকাম|টাস্ক', t)
    job_lure = has(r'\b(?:earn|income|salary|profit|payout|invest|investment|trading|forex|crypto|usdt|bitcoin|work from home|wfh|part.?time|data entry|freelanc\w*|work permit|visa|hiring|recruitment|vacancy|shortlisted|appointed)\b|আয়|ইনকাম|বিনিয়োগ|লাভ|ঘরে বসে|বেতন|নিয়োগ|ভিসা', t)
    job_cta = has(r'\b(?:per (?:day|week|month|task|like|post)|daily|weekly|monthly|\d[\d,]*\s*(?:tk|taka|bdt|usdt|\$)|guaranteed|double|fee|charge|deposit|registration|join|whatsapp|telegram|inbox|apply|click|url)\b|টাকা|ফি|চার্জ|হোয়াটসঅ্যাপ|ইনবক্স|জয়েন', t)
    job_safe = has(r'\bno (?:fee|charge|cost) is required\b|\binterview invitation\b|\bmy office team\b|\bin-person interview\b', t)
    f['job_strong'] = (job_uncond or (job_lure and job_cta)) and not job_safe
    f['promo'] = has(
        r'\b(?:discount|discounts|cashback|coupon|coupons|voucher|vouchers|promo|promo code|combo offer|special offer|mega pack|chill deal|dining deal|winter promo|book fair deal|recharge offer|winter collection|clearance|flash sale|mega sale|winter sale|brand day|t ?& ?c apply|use code|code:|opt out|buy \d+ get \d+|free (?:home )?delivery|free shipping|free internet|app bonus|exciting features|0% (?:interest )?emi|emi installment)\b'
        r'|\d+\s*%\s*(?:off|discount|cashback|ছাড়)\b|\b(?:upto|up to)\s+\d+\s*%|\b(?:upto|up to)\s+(?:tk|taka)\s*[\d,]+'
        r'|\b(?:\d+\s*gb|\d+\s*minutes?)\b.{0,25}\b(?:tk|taka)\b'
        r'|\b(?:enroll|course|admission|apartment)\b.{0,40}\b(?:discount|%|off|emi|early bird|limited seats|book a visit)\b'
        r'|(?<![\u0980-\u09FF])(?:ছাড়|ডিসকাউন্ট|ক্যাশব্যাক|কুপন|ফ্রি হোম ডেলিভারি|উইন্টার সেল|মেগা সেল|অফারটি)(?![\u0980-\u09FF])'
        r'|(?:নগদ|বিকাশ|উপায়|রকেট|রিচার্জ|অ্যাপ).{0,25}(?:বোনাস|ক্যাশব্যাক|অফার)',
        t,
    )
    f['discuss_strong'] = has(r'\b(?:scam|scams|scammer|scammers|scamming|scammed|phishing|hoax|beware|protarok|prota|protarona|cheat|cheater|fake message|fake sms|fake job|fake link|fake parcel|fake courier|fake call|fake prize|fake offer|spam call|fraudster|fraudsters|someone from|someone messaged|someone texted|someone called|keu pathaise|keu message|messaged me|texted me|sent me this|forwarded|got a message|received a message|got a text|ashche je|hung up|block kor|block koris|report kor|ignore this)\b|প্রতারণা|প্রতারক|স্ক্যাম|ফিশিং|জালিয়াতি|ভুয়া|ফেক|fraud call theke|fraud sms|sob fraud', t) and not has(r'not a scam|not scam|no scam|scam noy|not fraud|100% real|not fake', t)
    f['discuss_soft'] = has(r'\b(?:sabdhan|sobdhan|savdhan|fraud)\b|সাবধান|সতর্ক থাকুন|সতর্কতা', t)
    f['warn_ctx'] = has(r'\b(?:never share|do not share|don t share|dont share|never ask|will never ask|do not give|never give|never tell|never disclose|never click|do not click|don t click|never pay|verify on our official|kauke bolben na|kauke share korben na|kauke dibi na|keu chaile dibi na|kauke bolben n|kauke den na|keu pin|koro na|share korben na|sobdhan|sabdhan|not share|ask for your pin|never asks?)\b|কাউকে (?:দেবেন|বলবেন|শেয়ার) না|শেয়ার করবেন না|বলবেন না|দেবেন না', t)
    f['otp_msg'] = has(r'\b(?:otp|code|pin|ওটিপি|কোড|পিন)\b', t) and has(r'\b\d{4,8}\b', t) and f['warn_ctx']
    f['acct_phish'] = (
        f['url']
        and has(r'\b(?:kyc|account|wallet|online banking|biometric|unusual login|suspicious activity|restricted|locked|suspended|deactivated|sim)\b', t)
        and has(r'\b(?:verify|confirm|complete|update|secure|restore|reactivate|re verify)\b', t)
        and not f['parcel'] and not f['warn_ctx'] and not f['discuss_strong'] and not f['otp_msg']
    )
    f['txn'] = has(r'\b(?:successful|successfully|credited|debited|received|balance|trxid|txid|trx id|cash.?out|cash.?in|add money|recharge successful|paid to|payment successful|receipt|a/c|avl bal|has been credited|সফল|ব্যালেন্স|জমা হয়েছে)\b|সফল|ব্যালেন্স|জমা হয়েছে', t)
    f['info'] = has(r'\b(?:reminder|due|will be|appointment|meeting|class|exam|routine|interview|schedule|library|reserved|available|moved|invite|reschedule|office|bring|pack expires|renew|expires on|delivered|arrived|notice|thank you|thanks|dhonyobad|dhanyabad|ok|okay|thik ase|bari|bazar|kal|ajke|raate|lagbe|asbo)\b|ধন্যবাদ|ক্লাস|বিল', t)
    f['hi'] = has(r'^(?:hi|hello|assalamu|salam|good morning|hey|apu|bhai|mama|sir|dear)', t)
    f['org'] = has(r'\b(?:' + BR + r')\b', t) or has(r'\b(?:' + ROLE + r')\b', t)
    f['role_claim'] = has(
        r'\b(?:this is|i am|ami|amra|from|calling from|thekei|theke bolchi|theke bolchen|bolchi|bolchen|speaking from|representing|bolchhi)\b.{0,25}\b(?:' + BR + '|' + ROLE + r'|agent|officer|support|team|company|bank|customs|helpline)\b'
        r'|\b(?:' + BR + r')\b.{0,15}\b(?:' + ROLE + r'|agent|user|customer|member|dear)\b'
        r'|\b(?:dear|prio|প্রিয়)\b.{0,15}\b(?:' + BR + r')'
        r'|\b(?:' + ROLE + r')\b.{0,3}:'
        r'|^\s*(?:subject|urgent|alert|notice)?\s*:?\s*(?:' + BR + r')\b.{0,25}:'
        r'|\b(?:[a-z0-9]+\s+)?(?:security|helpdesk|support|compliance|billing|verification|customs|courier|post office|cyber police)\b.{0,15}:'
        r'|থেকে বলছি|এজেন্ট|হেল্পলাইন',
        t,
    )
    # --- v2: broader marketing recall (generalises beyond the closed promo phrase list) ---
    _mk_cue = has(r'\b(?:offers?|sale|sales|deals?|combo|discount|free|bonus|off|save|savings|limited (?:time|offer|seats)|today only|hurry|order now|buy now|shop now|call now|enroll(?:ment)?|admission|admissions|installments?|emi|brand new|new arrival|collection|launch(?:ing|ed)?|mega|exclusive|grand opening|ছাড়|অফার|কিনুন|ভর্তি|বিক্রয়|সেল|ডিল|কম্বো|ফ্রি)\b|ছাড়|অফার|কিনুন|ভর্তি|সেল|ফ্রি', t)
    _mk_cta = has(r'\b(?:call now|order now|buy now|shop now|visit|dial|enroll|book|get|buy|avail|grab|install|download|code|call|apply|reply stop|opt out|today|tonight|now)\b|কল করুন|কিনুন|অর্ডার|আজই|ডায়াল', t)
    _mk_personal = has(r'\b(?:your (?:account|balance|bill|order|parcel|appointment|booking|pack|package|subscription|otp|pin|trxid)|apnar (?:account|balance|bill|order|parcel|pack|booking)|expires? on|is due|was successful|has been (?:credited|debited|shipped|confirmed)|interview|appointment|meeting|class|exam|reserved|library|rider|trip pin|admit cards?|i|im|let s|hey|alhamdulillah|thanks|thank you|bhai|mama|ami|tumi|apu|are you|notice|circular|result|results|official (?:website|portal|site)|schedule|published|enrolled|registered|confirmed|your seat|do not share|never share)\b|আপনার (?:অ্যাকাউন্ট|বিল|অর্ডার|প্যাকেজ)', t)
    _mk_risk = f['cred'] or f['pay'] or f['mistake'] or f['acct_phish'] or f['won_strong'] or f['job_strong'] or f['parcel_prob']
    f['promo_wide'] = bool(_mk_cue and _mk_cta and not _mk_personal and not _mk_risk and not f['txn'] and not f['warn_ctx'])
    return f

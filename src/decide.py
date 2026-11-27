import re
from rules import feats, has, BR


def decide(t):
    f = feats(t)
    cred = f['cred'] or f['acct_phish']
    # genuine OTP / warning handling
    genuine_otp = f['otp_msg'] and not f['cred']
    # mistaken transfer needs a return-money ask
    mistake = f['mistake']
    prize_act = f['url'] or f['click'] or f['pay'] or f['claim'] or has(r'\b(?:share|send|pathan|pathao|din|den|korun|reply|whatsapp|spin)\b', t) or f['link_pure'] or f['link'] or f['contact'] or f['join'] or f['cred'] or has(r'\b(?:name and address|your address|details|nagad number|bkash number|number)\b', t)
    weak_only = not has(r'\b(?:won|win|winner|winners|jit\w*|selected|select|lucky|congrat\w*|giveaway|stipend|arrears|prize|reward|eligible|eid salami|spin the wheel)\b|জিত|অভিনন্দন|লাকি|নির্বাচিত', t)
    prize = f['won_strong'] and prize_act and (f['claim'] or not weak_only) and not (f['txn'] and not f['pay'] and not f['cred'])
    prize = prize or (f['won_strong'] and prize_act and has(r'\b(?:won|win|jitechen|jiteche|jitesen|winner|selected|congratulations|congrats|giveaway|lucky|eligible|peyechen|stipend|arrears|prize|reward|gift|eid salami|spin the wheel)\b|জিত|অভিনন্দন|লাকি|উপহার', t))
    parcel_fee = f['pay'] or has(r'\b(?:customs|duty|clearance|storage|redelivery)\b.{0,20}\b(?:fee|charge|vat|tax|tk|taka|\d)|\b\d+\s*(?:tk|taka)\s*(?:customs|duty|vat|storage|redelivery)|শুল্ক', t)
    parcel = f['parcel'] and (f['parcel_prob'] or has(r'\b(?:release|waiting|unclaimed|unpaid|destroyed|clearance|redelivery)\b', t)) and (parcel_fee or f['link_pure'] or f['link'] or f['url'] or f['addr_conf'] or f['contact'] or has(r'\b(?:fee|duty|charge|customs)\b|শুল্ক|চার্জ', t))
    parcel_genuine = (
        f['parcel']
        and (f['parcel_ok'] or has(r'\b(?:will retry|no online payment|collected in cash|rider will|cash by)\b', t))
        and not parcel_fee
        and not (f['addr_conf'] and (f['url'] or f['link_pure'] or f['link']))
        and not (has(r'\b(?:failed|could not|unable|unsuccessful|incomplete|held|hold|atke|atkeche)\b|আটক|ব্যর্থ|আটকে', t) and (f['url'] or f['link_pure'] or f['link']))
    )
    job = f['job_strong']
    promo = f['promo']
    discuss = f['discuss_strong'] or (f['discuss_soft'] and f['warn_ctx'] and not f['cred']) or (f['discuss_soft'] and not (cred or f['pay'] or f['link_pure'] or f['contact']))

    job_offer = (
        has(r'\b(?:selected|shortlisted|appointed|hired)\b.{0,40}\b(?:officer|position|job|post|role|manager|executive|data entry|assistant|vacancy)\b|\b(?:abroad job|job abroad|visa fee|work visa|work permit|work from home|data entry|recruit\w*|job at|ambassador|per post|per task|handler|beton|ghor theke kaj|earn|hiring|freelanc\w*|visa)\b|নিয়োগ|ভিসা', t)
        and (f['pay'] or has(r'\b(?:registration|visa|medical|file|processing|onboarding|training|uniform|admission|security)\s*(?:&\s*\w+\s*)?(?:fee|charge|deposit)\b|রেজিস্ট্রেশন ফি|ফাইল চার্জ', t))
        and not has(r'\bno (?:fee|charge|cost) is required\b', t)
    )
    referral = has(r'\brefer\s?(?:a\s)?friend\b', t) and has(r'\b(?:credit|next order|code)\b', t)
    label = 0
    if discuss: label = 0
    elif cred or mistake: label = 1
    elif job_offer: label = 3
    elif prize: label = 2
    elif parcel and not parcel_genuine: label = 4
    elif parcel and parcel_fee and not f['parcel_ok']: label = 4
    elif job and not referral: label = 3
    elif (promo or f.get('promo_wide')) and not f['txn'] and not f['warn_ctx'] and not has(r'\bdue\b|শেষ তারিখ|\breminder\b', t): label = 5
    else: label = 0
    return label, f


def techniques_action(label, f, t):
    if label in (0, 5): return [], 0
    tech = []
    org = (
        f['role_claim']
        or has(r'^(?:subject:?\s*)?(?:urgent\s+)?(?:' + BR + r')\b', t)
        or (f['org'] and not has(r'\b(?:your|apnar|ur|ar|yor)\s+(?:' + BR + r')\b', t) and not has(r'\b(?:via|through|to|from)\s+(?:' + BR + r')\b', t) and not has(r'\b(?:' + BR + r')\s+(?:otp|pin|account|number|e|er|wallet)\b', t))
        or has(r'\bcourier notice\b|\bcustoms\b|\bpost office\b|\bcyber police\b|\bbilling\b|\bhelpdesk\b|\bcompliance\b', t)
    )
    if org: tech.append('T1')
    if f['cred']: tech.append('T2')
    if f['pay'] or (f['fee_word'] and label in (2, 3, 4)) or (f['mistake'] and not f['cred']) or has(r'\b(?:tk|taka|bdt|\$)\s*[\d,]+\s*(?:customs|duty|clearance|storage|redelivery|processing|registration|visa|medical|file)?\s*(?:fee|charge|duty|vat|tax)\b|শুল্ক|প্রসেসিং ফি|রেজিস্ট্রেশন ফি', t):
        tech.append('T3')
    if f['won_strong'] and label in (2, 1) or f['won_strong'] and has(r'\b(?:won|jitechen|jiteche|winner|selected|prize|reward|gift|bonus|giveaway|lucky|congratulations)\b', t):
        tech.append('T4')
    if f['urgent'] or f['threat'] or f['mistake'] or has(r'\b(?:bipode|emergency|help lagbe|accident|urgent|trust|please|pls|onek|bhai|mama|chacha|apu)\b|বিপদে', t) and label == 1:
        tech.append('T5')
    if f['job_strong'] and label == 3 or label == 3:
        tech.append('T6')
    # action priority
    if f['cred'] or (has(r'\b(?:name and (?:delivery )?address|your (?:delivery )?address|your name)\b|বিকাশ নম্বর ও নাম|নাম ও ঠিকানা', t) and label == 2 and not f['pay']):
        action = 1
    elif f['pay'] or f['mistake'] or (has(r'\b(?:fee|charge|duty(?!\s+free\b)|vat|tax|deposit)\b|ফি|চার্জ|শুল্ক', t) and label in (2, 3, 4)):
        action = 2
    elif f['acct_phish']:
        action = 3
    elif f['contact'] and has(r'\bwhatsapp\b|হোয়াটসঅ্যাপ|ইনবক্স|\binbox\b|\bdm\b', t) and (f['phone'] or has(r'হোয়াটসঅ্যাপ|ইনবক্স', t)):
        action = 5
    elif f['join'] and (label == 3 or has(r'\b(?:download|install|app)\b', t)):
        action = 4
    elif f['link_pure'] or f['link'] or f['click']:
        action = 3
    elif f['join']:
        action = 4
    elif f['contact']:
        action = 5
    else:
        action = 3 if f['url'] else 0
    out = []
    for x in tech:
        if x not in out: out.append(x)
    return out, action

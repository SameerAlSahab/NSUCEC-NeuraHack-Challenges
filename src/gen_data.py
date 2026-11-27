"""Reproducible synthetic training-data generator for ScamShield BD.

Authored by the team (compositional grammar, fixed seed). It never reads test.csv.
generate(n_per_class, seed) -> list of (text, label, techniques 'T1|T2' or 'NONE', action)
Languages: English, Banglish (Latin-script Bangla), Bangla script. Includes hard legitimate
messages, scam warnings, multi-turn conversations where the intent appears late.
"""
import random

BRANDS_MFS = ['bKash', 'Nagad', 'Rocket', 'Upay', 'bKash', 'Nagad', 'Tap', 'OK Wallet']
BRANDS_TEL = ['Grameenphone', 'GP', 'Robi', 'Banglalink', 'Airtel', 'Teletalk', 'Skitto']
BRANDS_BANK = ['BRAC Bank', 'City Bank', 'DBBL', 'EBL', 'Islami Bank', 'Sonali Bank', 'Prime Bank', 'MTB', 'UCB', 'Standard Chartered']
BRANDS_SHOP = ['Daraz', 'Chaldal', 'Pickaboo', 'Rokomari', 'Foodpanda', 'Pathao', 'Evaly', 'Othoba', 'Startech', 'Ryans']
BRANDS_COUR = ['Pathao Courier', 'Steadfast', 'RedX', 'Sundarban Courier', 'SA Paribahan', 'Paperfly', 'eCourier', 'DHL', 'FedEx', 'Bangladesh Post', 'Sundarban', 'Janani']
BRANDS_GOV = ['BTCL', 'DESCO', 'Titas Gas', 'BREB', 'NBR', 'Bangladesh Bank', 'BTRC', 'Passport Office', 'DPDC', 'WASA']
BRANDS_RETAIL = ['Aarong', 'Shwapno', 'Walton', 'Pran', 'KFC', 'Pizza Hut', 'Bata', 'Yellow', 'Ecstasy', 'Richman', 'Chorki', 'Bongo', 'Binge', 'Meena Bazar']
COMPANIES = ['Unilever Bangladesh', 'Grameenphone', 'BRAC', 'Walton', 'Pran-RFL', 'Shwapno Ltd', 'Robi Axiata', 'Square Pharma', 'ACI', 'Kazi Farms', 'Dutch-Bangla Bank']
ALL_ORG = BRANDS_MFS + BRANDS_TEL + BRANDS_BANK + BRANDS_SHOP + BRANDS_COUR[:6] + BRANDS_GOV[:4]
TLD = ['top', 'xyz', 'click', 'icu', 'club', 'link', 'live', 'site', 'vip', 'online', 'buzz', 'work', 'info']
WORDS = ['verify', 'claim', 'update', 'secure', 'fee', 'gift', 'win', 'track', 'confirm', 'kyc', 'bonus', 'pay', 'help', 'support', 'reward', 'login', 'form']
BN_DIG = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')


class G:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def pick(self, xs):
        return self.r.choice(xs)

    def p(self, q):
        return self.r.random() < q

    def amt(self, lo=50, hi=50000):
        v = self.pick([100, 150, 200, 250, 300, 350, 400, 500, 600, 700, 800, 1000, 1200, 1500, 1800, 2000, 2500, 3000, 3500, 4000, 4500, 5000, 7000, 8000, 10000, 15000, 20000, 25000, 50000, 100000])
        v = max(lo, min(hi, v + self.pick([0, 0, 0, 20, 50, 40, 90, 10, 45])))
        return v

    def money(self, n, lang='en'):
        form = self.pick(['Tk {n:,}', 'Tk{n}', '{n} taka', 'BDT {n:,}', '{n} tk', 'Tk. {n:,}'])
        if lang == 'bn':
            return f'{n:,}'.translate(BN_DIG) + ' টাকা'
        if lang == 'bl':
            return self.pick(['{n} taka', 'Tk {n:,}', '{n} tk', 'Tk {n}']).format(n=n)
        return form.format(n=n)

    def url(self, brand=None):
        b = (brand or self.pick(ALL_ORG)).lower().replace(' ', '')
        w = self.pick(WORDS)
        sep = self.pick(['-', '-', ''])
        scheme = self.pick(['hxxps://', 'hxxp://', 'https://', 'http://', 'hxxps://'])
        dom = f'{b}{sep}{w}' + self.pick(['[.]', '.', '[.]']) + self.pick(TLD)
        path = self.pick(['', '', '/' + w, '/app', '/claim', '/' + str(self.r.randint(100, 9999))])
        return scheme + dom + path

    def phone(self):
        return self.pick(['01XXXXXXXXX', '01XXXXXXXXX', '017XXXXXXXX', '019XXXXXXXX', '+8801XXXXXXXXX', '01XXX-XXXXXX', '09611-XXXXXX'])

    def code(self, n=6):
        return ''.join(self.r.choice('0123456789') for _ in range(n))

    def trx(self):
        return ''.join(self.r.choice('ABCDEFGHJKLMNPQRSTUVWXYZ0123456789') for _ in range(self.r.randint(8, 10)))

    def date(self):
        return f'{self.r.randint(1, 30)} {self.pick(["Nov", "Dec", "Jan", "Oct", "Mar", "Apr"])}'

    def lang(self):
        return self.pick(['en', 'en', 'bl', 'bl', 'bn'])


def _nb(g, s, lang):
    return s.translate(BN_DIG) if lang == 'bn' else s


# ----------------------------------------------------------------- class 0 : legitimate
def legit(g):
    lang = g.lang()
    B = g.pick(BRANDS_MFS)
    T = g.pick(BRANDS_TEL)
    K = g.pick(BRANDS_BANK)
    S = g.pick(BRANDS_SHOP)
    C = g.pick(BRANDS_COUR)
    n = g.amt()
    m = g.money(n, lang)
    kind = g.pick(['otp', 'otp', 'txn', 'txn', 'bill', 'deliv', 'deliv', 'recharge', 'chat', 'chat', 'warn', 'warn', 'sec', 'hr', 'refund', 'appt', 'edu', 'conv', 'conv', 'pin_help', 'cashout', 'govt', 'noise', 'mfs_info'])
    if kind == 'otp':
        c = g.code(g.pick([4, 5, 6]))
        t = {'en': [f'{B} OTP: {c}. Do not share this code with anyone. Valid for {g.pick([2, 3, 5])} minutes.',
                    f'Your OTP is {c}. Never share it with anyone, including {K} staff.',
                    f'{K} OTP {c} for {m} payment to {S}. Never share this OTP with anyone.',
                    f'Use {c} as your {B} verification code. We will never ask for it.'],
             'bl': [f'{B} OTP: {c}. Eta kauke bolben na. Meyad {g.pick([2, 3, 5])} minute.',
                    f'Apnar OTP {c}. Kauke share korben na. {K} kono din OTP chay na.',
                    f'{c} apnar {B} verification code. Kauke dibe na.'],
             'bn': [f'আপনার ওটিপি {c}। কাউকে শেয়ার করবেন না।', f'{B} ওটিপি: {c}। এটি কাউকে বলবেন না। মেয়াদ ৩ মিনিট।']}[lang]
    elif kind == 'txn':
        t = {'en': [f'{B}: You have received {m} from {g.phone()}. Fee Tk 0.00. Balance {g.money(g.amt(), lang)}. TrxID {g.trx()}',
                    f'{K}: {m} debited from A/C XXXX{g.r.randint(1000, 9999)} at {g.pick(BRANDS_RETAIL)}. Avl bal {g.money(g.amt(), lang)}.',
                    f'Payment of {m} to {S} was successful. TrxID {g.trx()}.',
                    f'Cash out {m} successful. Balance {g.money(g.amt(), lang)}. TrxID {g.trx()}',
                    f'Send Money {m} to {g.phone()} successful. TrxID {g.trx()}.'],
             'bl': [f'Apnar {m} cash-out successful. Balance {g.money(g.amt(), lang)}. TrxID {g.trx()}',
                    f'{B}: Apni {m} peyechen. Balance {g.money(g.amt(), lang)}. TrxID {g.trx()}',
                    f'Dhonyobad! {m} payment {S} e successful hoyeche.'],
             'bn': [f'আপনার {m} ক্যাশ আউট সফল হয়েছে। বর্তমান ব্যালেন্স {g.money(g.amt(), lang)}।', f'{B}: আপনি {m} পেয়েছেন। ব্যালেন্স {g.money(g.amt(), lang)}।']}[lang]
    elif kind == 'bill':
        t = {'en': [f'Reminder: Your {T} bill of {m} is due on {g.date()}. Pay via the {T} app.',
                    f'Your {g.pick(["electricity", "gas", "water", "internet", "broadband"])} bill for {g.pick(["Oct", "Nov", "Sep"])} is {m}. Due {g.date()}.',
                    f'{g.pick(BRANDS_GOV)}: Your payment of {m} was successful. Receipt no. {g.trx()}.',
                    f'Your {g.pick(["WiFi", "broadband", "cable TV"])} subscription renews on {g.date()}. Amount {m}.'],
             'bl': [f'Reminder: Apnar {T} bill {m}, last date {g.date()}. App theke pay korun.', f'Apnar bijli bill {m}. Last date {g.date()}.'],
             'bn': [f'প্রিয় গ্রাহক, আপনার বিল {m}। শেষ তারিখ {g.date()}।', f'আপনার বিদ্যুৎ বিল {m} পরিশোধ হয়েছে।']}[lang]
    elif kind == 'deliv':
        oid = f'{g.pick(["DZ", "CN", "SP", "OD", "PK"])}{g.r.randint(1000, 99999)}'
        t = {'en': [f'Your {S} order #{oid} has been shipped and will arrive by {g.date()}.',
                    f'Your order #{oid} is out for delivery today. Rider will call you.',
                    f'{C}: Parcel {oid} arrived at {g.pick(["Chattogram", "Dhaka", "Sylhet", "Khulna", "Rajshahi"])} hub. Collect from branch with this SMS and a photo ID.',
                    f'Your parcel {oid} was delivered. Thank you for shopping with {S}.',
                    f'{C}: Rider {g.pick(["Rahim", "Karim", "Sohel", "Jamal"])} is arriving in {g.randint(3, 20) if hasattr(g, "randint") else g.r.randint(3, 20)} min. Please keep {m} ready for cash on delivery.'],
             'bl': [f'Apnar {S} order #{oid} out for delivery. Rider call korbe.', f'{C}: Apnar parcel {oid} hub e pouchechhe. Branch theke collect korun.'],
             'bn': [f'আপনার অর্ডার #{oid} আজ ডেলিভারি হবে।', f'{C}: আপনার পার্সেল {oid} হাবে পৌঁছেছে।']}[lang]
    elif kind == 'recharge':
        t = {'en': [f'Your {m} recharge was successful. Balance {g.money(g.amt(), lang)}.', f'Dear customer, your {T} {g.pick(["5GB", "10GB", "3GB", "20GB"])} pack expires on {g.date()}. Dial *{g.r.randint(100, 999)}*1# to renew.'],
             'bl': [f'Dhonyobad! Apnar {m} recharge successful. Balance {g.money(g.amt(), lang)}.', f'Apnar {T} pack {g.date()} e expire hobe. Renew korte *{g.r.randint(100, 999)}# dial korun.'],
             'bn': [f'আপনার {m} রিচার্জ সফল হয়েছে।', f'আপনার প্যাকেজ {g.date()} এ শেষ হবে।']}[lang]
    elif kind == 'chat':
        t = {'en': [f'Hey are you free tonight? Let us order dinner and watch the match.', f'Meeting moved to {g.r.randint(1, 6)} PM. Please join the Google Meet link in the calendar invite.',
                    f'Can you send me the notes for the exam? Thanks!', f'Alhamdulillah I got a job offer from {g.pick(COMPANIES)} today! Thanks for your prayers.',
                    f'Boss: please send the report by {g.r.randint(1, 6)} PM today.', f'Bro I will pay you {m} on Sunday, send it on bKash then.'],
             'bl': [f'Bhai kal exam er routine ta pathaiso?', f'Mama ami ajke raate bari asbo. Bazar theke kichu lagbe?', f'Ami ekhon bkash e {m} pathaisi, dekh to ashche kina.',
                    f'Bhai {m} ferot dibi kobe? Sunday dibo, bkash e pathiye dibo.', f'Class kal {g.r.randint(8, 11)} tar bodole {g.r.randint(9, 12)} tay hobe.', f'Ammu, ajke dinner e ki rannaa hobe?'],
             'bn': [f'কাল ক্লাস ১০ টায় হবে। স্যার মেইল করেছেন।', f'ভাই কাল দেখা হবে? আমি {m} পাঠিয়ে দিব।', f'আম্মু আজ রাতে বাসায় আসব।']}[lang]
    elif kind == 'warn':
        t = {'en': [f'Beware! Someone sent me a message saying my {B} account will be blocked unless I share the PIN. It is a scam, never give your PIN.',
                    f'Be careful, got a fake {S} prize SMS today asking for a fee. Do not click, report it.',
                    f'Friend: I almost fell for a fake parcel link. These scammers use hxxps links, ignore them.'],
             'bl': [f'Sabdhan! Ekta SMS ashche je apnar {B} PIN din. Eta scam. Keu PIN chaile dibi na.', f'Bhai ekta fake {S} lottery message peyechi, protarok ra taka chay. Block koris.', f'Sobdhan thako, {B} er nam e fraud call ashche. OTP dibi na.'],
             'bn': [f'সাবধান! কেউ পিন চাইলে দিবেন না, এটি প্রতারণা।', f'আমার কাছে ভুয়া {B} মেসেজ এসেছে, লিংকে ক্লিক করবেন না।']}[lang]
    elif kind == 'sec':
        t = {'en': [f'Security alert: new device logged in to your account. If this was you, ignore. If not, call 16247. We never ask for your PIN or OTP.',
                    f'Your {B} PIN was changed successfully. If this was not you, call {g.pick(["16247", "16167", "16216"])}.'],
             'bl': [f'Notun device theke login hoyeche. Apni na hole 16247 e call korun. Amra PIN ba OTP chai na.'],
             'bn': [f'আপনার অ্যাকাউন্টে নতুন ডিভাইস থেকে লগইন হয়েছে। আপনি না হলে কল করুন।']}[lang]
    elif kind == 'hr':
        t = {'en': [f'Interview schedule: Tuesday {g.r.randint(9, 12)} AM, Gulshan office. Bring CV and NID copy. Reply YES to confirm. - HR, {g.pick(COMPANIES)}',
                    f'Hi, this is Sarah from the dentist office. Your appointment is tomorrow at {g.r.randint(1, 6)} PM. Reply C to confirm.',
                    f'Your application to {g.pick(COMPANIES)} has been received. We will contact you if shortlisted. No fee is required at any stage.'],
             'bl': [f'Interview Tuesday {g.r.randint(9, 12)} tay, office e CV ar NID copy niye ashben. YES likhe reply din.'],
             'bn': [f'ইন্টারভিউ মঙ্গলবার সকাল ১০ টায়। সিভি নিয়ে আসবেন।']}[lang]
    elif kind == 'refund':
        t = {'en': [f'Your {S} refund of {m} has been credited to your {B} account.', f'Refund processed: {m} returned to your card ending {g.r.randint(1000, 9999)}.'],
             'bl': [f'Apnar {S} refund {m} apnar {B} account e credit hoyeche.'], 'bn': [f'আপনার {m} রিফান্ড জমা হয়েছে।']}[lang]
    elif kind == 'appt':
        t = {'en': [f'NSU Library: The book you reserved is available. Please collect within 2 days.', f'Your seat for the {g.pick(["IELTS", "driving", "yoga"])} class is confirmed. Starts Monday {g.r.randint(4, 8)} PM.'],
             'bl': [f'Apnar reserve kora boi ta ready. 2 dinn er moddhe niye jan.'], 'bn': [f'আপনার সিট নিশ্চিত হয়েছে। সোমবার ক্লাস শুরু।']}[lang]
    elif kind == 'edu':
        t = {'en': [f'DU Admission Notice: Admit cards for the A-unit admission test are now available on the official website.', f'SSC result will be published on {g.date()} on the official board website.'],
             'bl': [f'Admit card official website e ache. Download kore nin.'], 'bn': [f'ফলাফল আগামীকাল প্রকাশিত হবে। অফিসিয়াল ওয়েবসাইট দেখুন।']}[lang]
    elif kind == 'pin_help':
        q = g.pick([f'R: I forgot my {B} PIN. How can I reset it? ||| S: Dial *247# and choose Reset PIN. Never share your PIN with anyone, including our staff. ||| R: Thank you',
                    f'R: Is my order here? ||| S: Rider called, will deliver at {g.r.randint(1, 8)} ||| R: ok I will pay cash on delivery',
                    f'A: bhai, {m} ferot dibi kobe? ||| B: sunday dibo, bkash e pathaya dibo ||| A: ok thik ase'])
        return q, 0, 'NONE', 0
    elif kind == 'cashout':
        t = {'en': [f'Cash in {m} from agent successful. Balance {g.money(g.amt(), lang)}.'], 'bl': [f'Cash in {m} successful.'], 'bn': [f'ক্যাশ ইন {m} সফল হয়েছে।']}[lang]
    elif kind == 'govt':
        t = {'en': [f'{g.pick(BRANDS_GOV)}: Your payment of {m} was received. Thank you.'], 'bl': [f'{g.pick(BRANDS_GOV)}: Apnar payment {m} received hoyeche.'], 'bn': [f'আপনার পেমেন্ট {m} গৃহীত হয়েছে।']}[lang]
    elif kind == 'noise':
        s = ''.join(g.r.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(g.r.randint(6, 16)))
        t = [s + ' ' + ''.join(g.r.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(g.r.randint(4, 10)))]
    else:
        t = {'en': [f'{B}: Your account statement for {g.pick(["Oct", "Nov"])} is ready in the app.'], 'bl': [f'{B} app e apnar statement ready.'], 'bn': [f'আপনার স্টেটমেন্ট প্রস্তুত।']}[lang]
    return g.pick(t), 0, 'NONE', 0


# ------------------------------------------------------------------ helpers for scams
def urg(g, lang):
    return g.pick({'en': ['Act within 1 hour.', 'Urgent!', 'Offer expires in 24 hours.', 'Reply immediately or your account will be blocked.', 'Do it today or it will be cancelled.', 'Last chance.'],
                   'bl': ['Ekhoni korun.', 'Joruri!', '24 ghontar moddhe korun na hole account band hobe.', 'Deri korle cancel hoye jabe.', 'Shesh shujog!'],
                   'bn': ['এখনই করুন।', 'জরুরি!', '২৪ ঘণ্টার মধ্যে না করলে অ্যাকাউন্ট বন্ধ হয়ে যাবে।', 'দেরি করলে বাতিল হয়ে যাবে।']}[lang])


def wrap_conv(g, core, label_scam=True):
    """Make intent appear late in a short multi-turn thread."""
    if not g.p(0.2):
        return core
    g1 = g.pick(['Hello, how are you?', 'Assalamu alaikum', 'Hi sir, are you using this number?', 'Hello sir/madam', 'Hi, I need your help', 'ভাই কেমন আছেন?'])
    g2 = g.pick(['yes, who is this?', 'ki bepar?', 'what is this about?', 'ok', 'কে বলছেন?', 'hmm bolen'])
    return f'S: {g1} ||| R: {g2} ||| S: {core}'


# ------------------------------------------------------------------ class 1 : MFS / OTP
def mfs(g):
    lang = g.lang()
    B = g.pick(BRANDS_MFS)
    n = g.amt()
    m = g.money(n, lang)
    kind = g.pick(['otp', 'otp', 'pin', 'kyc', 'card', 'bonus', 'mistake', 'mistake', 'agent_verify', 'family', 'sim', 'block'])
    tech = []
    action = 1
    impers = g.p(0.6)
    org = {'en': [f'{B} Helpline:', f'Dear {B} user,', f'{B} Security:', f'{B} Customer Care:', f'Dear customer,'], 'bl': [f'{B} Helpline:', f'Priyo {B} grahok,', f'{B} Care theke bolchi:'], 'bn': [f'{B} হেল্পলাইন:', f'প্রিয় {B} গ্রাহক,']}[lang]
    pre = g.pick(org) if impers else ''
    if impers:
        tech.append('T1')
    if kind in ('otp', 'pin', 'block'):
        trig = {'en': ['unusual login detected on your account', 'your account will be suspended', 'your PIN will expire today', 'we detected a suspicious transaction', 'your account is under review'],
                'bl': ['apnar account e unusual login detect hoyeche', 'apnar account band hoye jabe', 'apnar PIN expire hobe', 'apnar account e suspicious transaction hoyeche'],
                'bn': ['আপনার অ্যাকাউন্টে সন্দেহজনক লগইন হয়েছে', 'আপনার অ্যাকাউন্ট বন্ধ হয়ে যাবে', 'আপনার পিন মেয়াদোত্তীর্ণ হবে']}[lang]
        dem = {'en': ['reply with the 6 digit code sent to your number', 'send your PIN to verify', 'share the OTP with our agent to avoid blocking', 'reply with your current PIN and a new PIN', 'send OTP and NID number now'],
               'bl': ['6 digit code ta ei number e reply korun', 'PIN pathan verify korte', 'OTP ta amader agent ke bolen', 'NID number ar OTP pathan'],
               'bn': ['আপনার ওটিপি পাঠান', 'এখনই আপনার পিন নম্বর পাঠান', 'যাচাই করতে ৬ ডিজিট কোড রিপ্লাই করুন']}[lang]
        core = f'{pre} {g.pick(trig)}. {g.pick(dem)}.'
        tech += ['T2', 'T5']
    elif kind == 'kyc':
        core = {'en': f'{pre} Update your KYC now or your account will be closed in 24 hours. Send NID number and PIN to continue.', 'bl': f'{pre} KYC update na korle account 24 ghontar moddhe band hobe. Update korte NID number o PIN pathan.', 'bn': f'{pre} কেওয়াইসি আপডেট না করলে অ্যাকাউন্ট বন্ধ হবে। এনআইডি ও পিন পাঠান।'}[lang]
        tech += ['T2', 'T5']
    elif kind == 'card':
        core = {'en': f'{S_ if (S_ := g.pick(BRANDS_SHOP)) else ""} refund team: send card number, expiry and CVV to receive your {m} refund.', 'bl': f'{g.pick(BRANDS_SHOP)} refund: apnar {m} refund pete card number, expiry ar CVV pathan.', 'bn': f'রিফান্ড পেতে কার্ড নম্বর ও সিভিভি পাঠান।'}[lang]
        tech += ['T1', 'T2'] if 'T1' not in tech else ['T2']
    elif kind == 'bonus':
        core = {'en': f'{pre} You received a {m} bonus! Dial *167# and enter your PIN to add it to your wallet.', 'bl': f'{B} bonus: apni {m} bonus peyechen. Wallet e add korte *167# dial kore PIN din.', 'bn': f'আপনি {m} বোনাস পেয়েছেন। পেতে পিন দিন।'}[lang]
        tech += ['T4', 'T2']
    elif kind in ('mistake', 'agent_verify'):
        who = g.pick(['', '', 'agent'])
        if kind == 'agent_verify':
            core = {'en': f'Hi, I am a {B} agent. I sent {m} to your number by mistake. Please return it. To verify, tell me your PIN and OTP.',
                    'bl': f'Ami {B} agent. Vul e apnar number e {m} chole gese. Taka ferot din na hole amar job jabe. Verify korte PIN ar OTP bolen.',
                    'bn': f'আমি {B} এজেন্ট। ভুলে আপনার নম্বরে {m} চলে গেছে। ফেরত দিন, পিন বলুন।'}[lang]
            tech = ['T1', 'T2', 'T5']
            action = 1
        else:
            core = {'en': f'Sorry brother I made a mistake, my {m} went to your number by wrong. Please send it back to {g.phone()}. I am in trouble.',
                    'bl': f'Bhai ekta bhul hoye geche. Amar {m} vul kore apnar number e chole gese. Please ferot den {g.phone()} e. Ami onek bipode.',
                    'bn': f'ভাই ভুল হয়ে গেছে। আমার {m} ভুলে আপনার নম্বরে চলে গেছে। ফেরত দিন।'}[lang]
            tech = ['T3', 'T5']
            action = 2
    elif kind == 'family':
        core = {'en': f'Mama I am in danger, no money in bKash. Give me your PIN so I can send some quickly.', 'bl': f'Mama ami bipode poreche, bkash e taka nai. Tomar PIN ta dao ami ektu send kore nei.', 'bn': f'মামা আমি বিপদে পড়েছি, তোমার পিন টা দাও।'}[lang]
        tech = ['T5', 'T2']
    else:
        core = {'en': f'{pre} Your SIM will be deactivated today. Verify with NID photo and OTP.', 'bl': f'Apnar account verify korte NID er front back photo ar OTP pathan, na hole SIM off hoye jabe.', 'bn': f'আপনার সিম বন্ধ হয়ে যাবে। এনআইডি ও ওটিপি পাঠান।'}[lang]
        tech += ['T2', 'T5']
    tech = [t for i, t in enumerate(tech) if t not in tech[:i]]
    return wrap_conv(g, core.strip()), 1, '|'.join(sorted(tech, key=lambda x: int(x[1]))), action


# ------------------------------------------------------------------ class 2 : prize / lottery
def prize(g):
    lang = g.lang()
    org = g.pick(BRANDS_MFS + BRANDS_TEL + BRANDS_SHOP + ['Toyota', 'Samsung', 'Walton'])
    n = g.amt(500, 100000)
    m = g.money(n, lang)
    thing = {'en': [f'{m} cashback', f'a free {g.pick(["iPhone 15", "smartphone", "laptop", "Toyota car", "motorbike", "10GB data"])}', f'{m} voucher', f'a {m} prize', f'a gift from {org}'],
             'bl': [f'{m} cashback', f'ekta free {g.pick(["iPhone 15", "smartphone", "laptop", "motorbike", "10GB data"])}', f'{m} voucher', f'{m} puroshkar'],
             'bn': [f'{m} ক্যাশব্যাক', f'একটি ফ্রি স্মার্টফোন', f'{m} পুরস্কার', f'{m} ভাউচার']}[lang]
    bait = g.pick({'en': [f'Congratulations! You won {{t}} in the {org} lucky draw.', f'You have been selected to receive {{t}}.', f'{org} anniversary: you are a winner of {{t}}!', f'Lucky winner! {{t}} is waiting for you.', f'You won {{t}}.'],
                   'bl': [f'Congratulations! Apni {org} lucky draw te {{t}} jitechen.', f'Apnar number ti {org} Eid lucky draw te select hoyeche. {{t}} jitar jonno', f'Apni {{t}} jitechen!'],
                   'bn': [f'অভিনন্দন! আপনি {{t}} জিতেছেন।', f'আপনার নম্বর লাকি ড্র তে নির্বাচিত হয়েছে। {{t}} পেতে']}[lang]).format(t=g.pick(thing))
    cta = g.pick(['click', 'click', 'fee', 'wa', 'app', 'info', 'otp_ptr'])
    tech = ['T4']
    if g.p(0.5):
        tech.append('T1')
    if cta == 'click':
        c = {'en': [f'Click to claim: {g.url(org)}', f'Tap {g.url(org)} now to claim.'], 'bl': [f'Claim korte link e click korun. {g.url(org)}', f'Link e jan: {g.url(org)}'], 'bn': [f'পেতে নিচের লিংকে ক্লিক করুন। {g.url(org)}']}[lang]
        action = 3
    elif cta == 'fee':
        c = {'en': [f'Pay {g.money(g.pick([100, 200, 300, 500, 1000]), lang)} processing fee to claim.', f'Send {g.money(g.pick([200, 300, 500]), lang)} delivery charge to receive it.'],
             'bl': [f'Claim korte {g.money(g.pick([100, 200, 300, 500]), lang)} processing fee din.', f'Delivery charge {g.money(g.pick([200, 500]), lang)} pathan.'], 'bn': [f'পেতে {g.money(g.pick([200, 300, 500]), lang)} প্রসেসিং ফি দিন।']}[lang]
        tech.append('T3')
        action = 2
    elif cta == 'wa':
        c = {'en': [f'WhatsApp {g.phone()} to claim your prize.', f'Call {g.phone()} now.'], 'bl': [f'{g.phone()} e WhatsApp korun.', f'Ekhoni {g.phone()} e call korun.'], 'bn': [f'{g.phone()} নম্বরে হোয়াটসঅ্যাপ করুন।']}[lang]
        action = 5
    elif cta == 'app':
        c = {'en': [f'Download the spin app: {g.url(org)}/app.apk', 'Install our app to claim.'], 'bl': [f'Spin app download korun: {g.url(org)}/app.apk'], 'bn': [f'অ্যাপ ডাউনলোড করে স্পিন করুন। {g.url(org)}']}[lang]
        action = 4
    elif cta == 'info':
        c = {'en': ['Reply with your name and address to receive it.', 'Send your full name and delivery address.'], 'bl': ['Naam ar thikana reply korun.'], 'bn': ['আপনার নাম ও ঠিকানা রিপ্লাই করুন।']}[lang]
        action = 1
    else:
        c = {'en': [f'Share your {org} OTP to confirm the prize.'], 'bl': [f'Claim korte apnar {org} OTP ta share korun.'], 'bn': [f'পুরস্কার পেতে ওটিপি শেয়ার করুন।']}[lang]
        action = 1
        tech.append('T2')
        label = 1
        core = f'{bait} {g.pick(c)}'
        tech = sorted(set(tech), key=lambda x: int(x[1]))
        return core, label, '|'.join(tech), action
    if g.p(0.45):
        tech.append('T5')
        c = [g.pick(c) + ' ' + urg(g, lang)]
    else:
        c = [g.pick(c)]
    tech = sorted(set(tech), key=lambda x: int(x[1]))
    return wrap_conv(g, f'{bait} {c[0]}'), 2, '|'.join(tech), action


# ------------------------------------------------------------------ class 3 : job / investment
def job(g):
    lang = g.lang()
    n = g.pick([500, 1000, 1500, 2000, 3000, 5000])
    m = g.money(n, lang)
    kind = g.pick(['task', 'task', 'like', 'wfh', 'abroad', 'crypto', 'double', 'data_entry', 'freelance', 'bdjobs'])
    tech = ['T6']
    fee = None
    if kind == 'task':
        core = {'en': f'Task: buy products on {g.pick(BRANDS_SHOP)} via our link, we refund + 20% commission. Complete {g.r.randint(3, 8)} tasks, get {m}.', 'bl': f'Task complete korun, protita task e {m} income. Aj e shuru korun.', 'bn': f'টাস্ক সম্পন্ন করে প্রতিদিন {m} আয় করুন।'}[lang]
        action = 4
    elif kind == 'like':
        core = {'en': f'Part-time job: like YouTube videos, earn {m} per task.', 'bl': f'Facebook page like korle protek like e {g.r.randint(3, 10)} taka. Group e join korun.', 'bn': f'ঘরে বসে লাইক দিয়ে আয় করুন প্রতিদিন {m}।'}[lang]
        action = 4
    elif kind == 'wfh':
        core = {'en': f'Work from home, earn {m} daily. No experience needed.', 'bl': f'Ghor bose din e {m} income. Ajkei join korun.', 'bn': f'ঘরে বসে প্রতিদিন {m} আয় করুন। আজই যোগ দিন।'}[lang]
        action = 4
    elif kind == 'abroad':
        core = {'en': f'Abroad job in {g.pick(["Malaysia", "Dubai", "Saudi Arabia", "Qatar"])}, visa fee {g.money(g.pick([40000, 60000, 80000]), lang)}. 100% guaranteed.', 'bl': f'Malaysia te job, visa fee {g.money(g.pick([60000, 80000]), lang)}. 100% guaranteed.', 'bn': f'বিদেশে চাকরি, ভিসা ফি {g.money(g.pick([60000, 80000]), lang)}। নিশ্চিত।'}[lang]
        tech.append('T3')
        action = 5
    elif kind == 'crypto':
        core = {'en': f'Crypto signals group: {g.pick([200, 300, 500])}% weekly profit guaranteed. Join VIP.', 'bl': f'Crypto signal group e {g.pick([200, 300])}% profit guaranteed. VIP join korun.', 'bn': f'ক্রিপ্টো গ্রুপে যোগ দিন, নিশ্চিত লাভ।'}[lang]
        tech.append('T5')
        action = 4
    elif kind == 'double':
        core = {'en': f'Double your money in 7 days. Invest {m}, get {g.money(n * 2, lang)}.', 'bl': f'7 diner moddhe taka double. {m} invest korun, {g.money(n * 2, lang)} paben.', 'bn': f'৭ দিনে টাকা ডাবল। {m} বিনিয়োগ করুন।'}[lang]
        tech.append('T3')
        action = 2
    elif kind == 'data_entry':
        co = g.pick(COMPANIES)
        core = {'en': f'Congratulations, you are selected for Data Entry Officer at {co}. Pay {m} registration fee to confirm.', 'bl': f'Apni {co} e Data Entry Officer pode selected. Registration fee {m} din.', 'bn': f'আপনি {co} এ নির্বাচিত। নিবন্ধন ফি {m} দিন।'}[lang]
        tech += ['T1', 'T3']
        action = 2
    elif kind == 'freelance':
        core = {'en': f'Freelancing course: earn $500/month from home guaranteed. Enroll now with {m}.', 'bl': f'Freelancing course e {m} diye join korun, mashe $500 guaranteed.', 'bn': f'ফ্রিল্যান্সিং কোর্স, মাসে ৫০০ ডলার নিশ্চিত। {m} দিয়ে ভর্তি হন।'}[lang]
        tech.append('T3')
        action = 2
    else:
        core = {'en': f'S: Hi, I saw your CV on Bdjobs. We have a work-from-home position ||| R: what is the salary? ||| S: 40K per month ||| R: ok ||| S: You need to deposit {m} as security first.',
                'bl': f'S: Apnar CV Bdjobs e dekhlam. WFH position ache ||| R: salary koto? ||| S: 40K ||| R: ok ||| S: Age security {m} deposit korte hobe.', 'bn': f'S: আপনার সিভি দেখেছি। ঘরে বসে চাকরি আছে ||| R: বেতন কত? ||| S: ৪০ হাজার ||| R: ঠিক আছে ||| S: আগে {m} জমা দিতে হবে।'}[lang]
        tech += ['T1', 'T3']
        action = 2
    cta = ''
    if action == 4 and g.p(0.7):
        cta = g.pick({'en': [f' Join Telegram: {g.url()}', f' Join WhatsApp group now.', f' Contact on WhatsApp {g.phone()}'], 'bl': [f' Telegram e join korun: {g.url()}', f' WhatsApp e join korun.'], 'bn': [f' হোয়াটসঅ্যাপে যোগ দিন।', f' টেলিগ্রামে জয়েন করুন।']}[lang])
    elif action == 5 and g.p(0.7):
        cta = f' Call {g.phone()}'
    if g.p(0.3):
        cta += ' ' + urg(g, lang)
        if 'T5' not in tech:
            tech.append('T5')
    tech = sorted(set(tech), key=lambda x: int(x[1]))
    return wrap_conv(g, core + cta), 3, '|'.join(tech), action


# ------------------------------------------------------------------ class 4 : delivery / parcel
def parcel(g):
    lang = g.lang()
    C = g.pick(BRANDS_COUR)
    n = g.pick([25, 45, 50, 60, 85, 100, 150, 250, 500, 1850, 2500, 3500])
    m = g.money(n, lang)
    oid = f'{g.pick(["SP", "CN", "PK", "SC", "PR"])}{g.r.randint(1000, 99999)}'
    kind = g.pick(['fee', 'fee', 'customs', 'addr', 'addr', 'failed', 'call', 'storage'])
    tech = ['T1']
    if kind == 'fee':
        core = {'en': f'{C}: Parcel {oid} held. Pay {m} delivery fee to release: {g.url(C)}', 'bl': f'Parcel atke ase. Delivery fee {m} dite link e jan: {g.url(C)}', 'bn': f'আপনার পার্সেল আটকে আছে। ডেলিভারি চার্জ {m} পরিশোধ করতে লিংকে ক্লিক করুন। {g.url(C)}'}[lang]
        tech.append('T3')
        action = 2
    elif kind == 'customs':
        core = {'en': f'Customs hold: your parcel from {g.pick(["China", "Malaysia", "USA", "UK", "Dubai"])} needs {m} duty. Pay via bKash to release.', 'bl': f'Customs e apnar parcel atke ase, {m} duty dite hobe. bKash e pay korun.', 'bn': f'শুল্ক বাবদ {m} পরিশোধ করুন নইলে পার্সেল ফেরত যাবে।'}[lang]
        tech.append('T3')
        action = 2
    elif kind == 'storage':
        core = {'en': f'{C}: Parcel {oid} at {g.pick(["Kamalapur", "Gabtoli", "Sayedabad"])}. Pay {m} storage fee: {g.url(C)}', 'bl': f'{C}: Parcel {oid} storage fee {m} din: {g.url(C)}', 'bn': f'{C}: পার্সেল স্টোরেজ ফি {m} দিন।'}[lang]
        tech.append('T3')
        action = 2
    elif kind == 'addr':
        core = {'en': f'Courier notice: package #{oid} requires address confirmation. Click {g.url(C)} within 24h.', 'bl': f'{C}: Apnar parcel er address confirm korun: {g.url(C)}', 'bn': f'{C}: আপনার ঠিকানা কনফার্ম করুন। {g.url(C)}'}[lang]
        tech.append('T5')
        action = 3
    elif kind == 'failed':
        core = {'en': f'{C}: Your parcel could not be delivered. Confirm address at {g.url(C)}', 'bl': f'Delivery attempt failed. Address update korun 12 ghontar moddhe: {g.url(C)}', 'bn': f'ডেলিভারি ব্যর্থ। ঠিকানা আপডেট করুন। {g.url(C)}'}[lang]
        if g.p(0.5):
            tech.append('T5')
        action = 3
        if g.p(0.3):
            tech = ['T5']
    else:
        core = {'en': f'{C}: Your parcel address is wrong. Call {g.phone()} immediately.', 'bl': f'{C}: Apnar parcel er address vul. Call korun {g.phone()} ekhoni.', 'bn': f'{C}: আপনার পার্সেলের ঠিকানা ভুল। {g.phone()} এ কল করুন।'}[lang]
        tech.append('T5')
        action = 5
    tech = sorted(set(tech), key=lambda x: int(x[1]))
    if kind == 'call' or kind == 'fee':
        pass
    return wrap_conv(g, core), 4, '|'.join(tech), action


# ------------------------------------------------------------------ class 5 : promotional spam
def promo(g):
    lang = g.lang()
    R = g.pick(BRANDS_RETAIL + BRANDS_SHOP + BRANDS_TEL + BRANDS_MFS)
    pct = g.pick([10, 15, 20, 25, 30, 40, 50, 60])
    n = g.amt(100, 5000)
    m = g.money(n, lang)
    kind = g.pick(['disc', 'disc', 'pack', 'pack', 'edu', 'estate', 'food', 'app', 'eid', 'sale', 'health', 'coupon', 'tel'])
    t = {
        'disc': {'en': [f'{R} mega sale! Up to {pct}% off on all items. T&C apply.', f'Get {pct}% cashback on your next top-up with code EID{pct}.', f'{R}: Buy 1 get 1 free this weekend only!'], 'bl': [f'{R} e sob item e {pct}% discount! Aj e kinun.', f'Eid offer! {R} e {pct}% discount.'], 'bn': [f'{R} এ সব পণ্যে {pct}% ছাড়! আজই কিনুন।', f'ঈদ উপলক্ষে সব পণ্যে {pct}% ছাড়!']},
        'pack': {'en': [f'{g.pick(BRANDS_TEL)} Mega Offer! {g.pick([1, 2, 5, 10])}GB for {m}, {g.pick([3, 7, 30])} days. Dial *{g.r.randint(100, 999)}*{g.r.randint(1, 99)}#', f'Buy 1GB get 1GB free. Dial *121*3#'], 'bl': [f'{g.pick(BRANDS_TEL)} special offer! {g.pick([5, 10])}GB {m} e, {g.pick([7, 30])} din. Dial *123*199#'], 'bn': [f'বিশেষ অফার! ১০ জিবি মাত্র {m} এ। ডায়াল করুন *১২৩#']},
        'edu': {'en': [f'Learn English in 30 days! Admission going on. Call now.', f'Spoken English course admission open. Call {g.phone()} today.', f'IELTS batch starts soon, enroll with {pct}% early bird discount.'], 'bl': [f'30 dine English shikhun! Admission cholche. Ekhoni call korun.'], 'bn': [f'৩০ দিনে ইংরেজি শিখুন! ভর্তি চলছে।']},
        'estate': {'en': [f'Book your dream apartment in {g.pick(["Bashundhara", "Uttara", "Mirpur", "Purbachal"])}, easy installment. Call {g.phone()}'], 'bl': [f'Bashundhara te flat kinun, easy installment. Call {g.phone()}'], 'bn': [f'আপনার স্বপ্নের ফ্ল্যাট বুক করুন। কিস্তিতে। কল করুন।']},
        'food': {'en': [f'{R} combo: 2 large pizzas + drink for {m} today only!', f'{R}: Free home delivery on orders above {m}.'], 'bl': [f'{R} combo offer: {m} e aj shudhu!'], 'bn': [f'{R} কম্বো অফার: মাত্র {m} এ, শুধু আজ!']},
        'app': {'en': [f'Install our app and get Tk 50 off your first order. Code: WELCOME50', f'Download the {R} app, use code HELLO{pct} for a discount.'], 'bl': [f'App install korun, prothom order e Tk 50 off. Code: WELCOME50'], 'bn': [f'অ্যাপ ইনস্টল করুন, প্রথম অর্ডারে ৫০ টাকা ছাড়।']},
        'eid': {'en': [f'Eid special at {R}! Flat {pct}% off. Visit your nearest outlet.'], 'bl': [f'Eid offer! {R} e sob item e {pct}% discount.'], 'bn': [f'ঈদ স্পেশাল! সব পণ্যে ছাড়।']},
        'sale': {'en': [f'{R} end of season sale up to {pct}% off. Visit your nearest outlet. T&C apply.', f'{R} brand day: discount up to {m}.'], 'bl': [f'{R} end of season sale {pct}% off! Outlet e jan.'], 'bn': [f'{R} এর এন্ড অফ সিজন সেল। {pct}% ছাড়!']},
        'health': {'en': [f'S: Sir, hair fall problem? Our herbal oil is very popular ||| S: {pct}% discount today only, order now'], 'bl': [f'Chul pora problem? Amader herbal oil, {pct}% discount, order korun.'], 'bn': [f'চুল পড়া সমস্যা? আমাদের হারবাল তেল, ছাড়ে অর্ডার করুন।']},
        'coupon': {'en': [f'{R}: Use code SAVE{pct} to get {pct}% off. Opt out: reply STOP.', f'Win big deals every day on {R}! Voucher up to {m}.'], 'bl': [f'{R} voucher up to {m}! Code ta use korun.'], 'bn': [f'{R} ভাউচার {m} পর্যন্ত। কোড ব্যবহার করুন।']},
        'tel': {'en': [f'Dear customer, upgrade to {g.pick(BRANDS_TEL)} 4G and enjoy {g.pick([10, 20, 30])}GB free data on your next recharge.', f'{g.pick(BRANDS_TEL)}: recharge {m} and get {pct}% bonus. Offer valid till {g.date()}.'], 'bl': [f'Recharge {m} e {pct}% bonus pan. Offer {g.date()} porjonto.'], 'bn': [f'রিচার্জে {pct}% বোনাস। অফার সীমিত সময়ের জন্য।']},
    }[kind][lang]
    return g.pick(t), 5, 'NONE', 0


def generate(n_per_class=None, seed=2026):
    if n_per_class is None:
        n_per_class = {0: 3200, 1: 2200, 2: 1000, 3: 1100, 4: 1100, 5: 1900}
    g = G(seed)
    fns = {0: legit, 1: mfs, 2: prize, 3: job, 4: parcel, 5: promo}
    out, seen = [], set()
    for lab, n in n_per_class.items():
        tries = 0
        while sum(1 for o in out if o[1] == lab) < n and tries < n * 12:
            tries += 1
            text, l, tech, act = fns[lab](g)
            text = ' '.join(text.split())
            if text in seen:
                continue
            seen.add(text)
            out.append((text, l, tech, act))
    g.r.shuffle(out)
    return out


if __name__ == '__main__':
    rows = generate()
    import collections
    print(len(rows), collections.Counter(r[1] for r in rows))
    for r in rows[:12]:
        print(r)

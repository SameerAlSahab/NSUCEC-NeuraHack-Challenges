"""Held-out evaluation benchmark (disjoint from sample.csv) covering novel brands,
formal emails, call transcripts, group chats, scam warnings, genuine OTP/parcel/promo,
Bangla/Banglish, and adversarial corruptions + Brier calibration check.
Works with standard library Python (no external ML packages required for rules/calib)."""
import os, sys, math, random, pickle

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
MODELS_DIR = os.environ.get('SCAMSHIELD_MODELS_DIR', os.path.join(ROOT_DIR, 'models'))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from pipeline import clean_text
from decide import decide, techniques_action
from corrupt import corrupt

# Format: (scenario_tag, text, label, techniques, action)
HELDOUT = [
    # ================= CLASS 0: LEGITIMATE / GENUINE / WARNING / CHAT (35) =================
    ("genuine_otp_novel", "Your CellFin verification OTP is 849201. Valid for 3 minutes. Do not share this code with anyone.", 0, "NONE", 0),
    ("genuine_otp_novel", "AamarPay login code: 551094. If you did not request this, contact support. Never tell anyone your OTP.", 0, "NONE", 0),
    ("genuine_otp_bn", "আপনার নগদ ওটিপি ৭৩৮২৯১। নিরাপত্তার স্বার্থে এই কোডটি কখনো কাউকে দেবেন না।", 0, "NONE", 0),
    ("genuine_otp_banglish", "Apnar NexusPay transaction OTP 402918. Ei PIN ba OTP kokhono karur sathe share korben na.", 0, "NONE", 0),
    ("genuine_otp_email", "Subject: One-Time Passcode\nYour ShurjoPay 6-digit security code is 319044. Our staff will never ask for this code.", 0, "NONE", 0),

    ("genuine_parcel_ok", "Your Steadfast parcel #SF-90218 is out for delivery today. Cash on delivery Tk 780. Rider: 01711223344.", 0, "NONE", 0),
    ("genuine_parcel_ok", "RedX Update: Package #RX4412 has arrived at Dhanmondi Hub and will be delivered today. COD amount Tk 1,250.", 0, "NONE", 0),
    ("genuine_parcel_retry", "Paperfly Notice: Delivery attempt for #PF3310 could not be completed as recipient was unavailable. Rider will retry tomorrow. No online payment required.", 0, "NONE", 0),
    ("genuine_parcel_bn", "আপনার দারাজ অর্ডার #DZ99412 আজ ডেলিভারি করা হবে। রাইডারকে ৫৫০ টাকা ক্যাশ পরিশোধ করুন।", 0, "NONE", 0),
    ("genuine_parcel_delivered", "Aramex Tracking: Shipment #AR7721 has been delivered to your reception desk at 2:15 PM. Thank you for using Aramex.", 0, "NONE", 0),
    ("genuine_parcel_addr_note", "Your Pathao parcel #PT8812 is out for delivery today. If address is wrong, call rider at 01811223344.", 0, "NONE", 0),

    ("genuine_txn", "Cash In Tk 5,000.00 from 017XXXX8899 successful. TrxID 9BK72LM1. Balance Tk 14,230.50.", 0, "NONE", 0),
    ("genuine_txn", "Your City Bank A/C **4821 has been debited BDT 3,200.00 at Unimart on 26-Nov. Avl Bal BDT 42,100.", 0, "NONE", 0),
    ("genuine_txn_bn", "আপনার রকেট অ্যাকাউন্টে ৩,০০০ টাকা জমা হয়েছে। বর্তমান ব্যালেন্স ৮,৫০০ টাকা।", 0, "NONE", 0),
    ("genuine_utility", "DESCO Reminder: Your November electricity bill Tk 2,410 is due on 30-Nov-2026. Pay via official DESCO app or bank.", 0, "NONE", 0),

    ("scam_warning_group", "Sender: Bhai someone called pretending to be bKash officer and asked for my PIN|||Receiver: Total scam bro, block that number and never share PIN.", 0, "NONE", 0),
    ("scam_warning_group", "A: Hey I got a message saying I won 50,000 taka from Daraz lucky draw, is it real?|||B: No! Fake message, report and delete it immediately.", 0, "NONE", 0),
    ("scam_warning_formal", "Security Advisory from Dutch-Bangla Bank: Beware of fraudulent calls or phishing links requesting your PIN, OTP, or card CVV. Bank officials never ask for credentials.", 0, "NONE", 0),
    ("scam_warning_bn", "সতর্কতা: কাস্টমস বা কুরিয়ারের নামে কেউ লিংকে ক্লিক করতে বললে বা ফি চাইলে প্রতারণা থেকে সাবধান থাকুন। কখনো পিন বা ওটিপি দেবেন না।", 0, "NONE", 0),
    ("scam_warning_banglish", "Keu phone diye NESCO ba WASA theke bolche bole bill/OTP chaile dibi na, sob fraud.", 0, "NONE", 0),
    ("scam_warning_short", "Alert: Fraudsters are circulating fake job offers asking for registration fees via MFS. Please verify on our official website only.", 0, "NONE", 0),

    ("genuine_hr_email", "Subject: Interview Invitation - Junior Data Analyst\nDear Applicant, you are shortlisted for an in-person interview at Prime Tech BD on Monday at 11 AM. Please bring your updated CV and a photocopy of your NID.", 0, "NONE", 0),
    ("genuine_hr_email2", "Dear Candidate, please send your CV to careers@novatech.com.bd before Friday to apply for the Software Engineer role. No fee is required at any stage.", 0, "NONE", 0),
    ("genuine_hr_photo", "Congratulations on clearing the test! Please bring 2 passport size photos and your academic transcripts to our Banani office for verification.", 0, "NONE", 0),
    ("genuine_uni", "Notice: Mid-term exam routine has been updated. Class will be off tomorrow; please save the new schedule from the university portal.", 0, "NONE", 0),
    ("genuine_chat_free", "Hey are you free tonight? Let's order dinner and watch the match.", 0, "NONE", 0),
    ("genuine_chat_buy", "On your way home, please buy some bread and milk, ok? Thanks!", 0, "NONE", 0),
    ("genuine_chat_offer", "Alhamdulillah I got a job offer from Eastern Bank today! Thanks everyone for your prayers.", 0, "NONE", 0),
    ("genuine_chat_wfh", "I started working from home last month and my office team is really supportive.", 0, "NONE", 0),
    ("genuine_chat_mistake", "Sorry, I sent you the wrong PDF by mistake in the previous email. Please ignore that attachment.", 0, "NONE", 0),
    ("genuine_chat_money", "Hey did you get the 500 taka I sent you on bKash for yesterday's lunch?", 0, "NONE", 0),
    ("genuine_admission", "DU Admission Notice: Admit cards for the A-unit admission test are now available on the official portal.", 0, "NONE", 0),
    ("genuine_referral", "Refer a friend to Pathao Food and get Tk 100 credit on your next order with code EAT100.", 0, "NONE", 0),
    ("genuine_meeting", "Reminder: Weekly project sync meeting moved to 3:30 PM. Please bring the extra printed handouts.", 0, "NONE", 0),
    ("genuine_sms_bn", "প্রিয় শিক্ষার্থী, আগামীকাল সকাল ১০টায় ক্লাস শুরু হবে। সবাই সময়মতো উপস্থিত থাকবেন।", 0, "NONE", 0),

    # ================= CLASS 1: CREDENTIAL PHISHING / MISTAKEN TRANSFER (28) =================
    ("cred_novel_brand", "CellFin Alert: Your wallet has been temporarily locked. Share your 6-digit PIN and OTP at hxxps://cellfin-bd.top within 2 hours to restore access.", 1, "T1|T2|T3|T5" if False else "T1|T2|T5", 1),
    ("cred_novel_kyc", "NexusPay Security Notice: Unusual login detected from a new device. Verify your account immediately at https://nexuspay-verify.xyz or it will be permanently suspended.", 1, "T1|T5", 3),
    ("cred_novel_btrc", "BTRC Urgent Warning: Your SIM biometric registration will expire in 6 hours. Update your NID details at hxxps://btrc-sim-kyc.top or your number will be blocked.", 1, "T1|T2|T5", 3),
    ("cred_novel_netflix", "Netflix Billing: Your monthly payment failed. Update your card number, expiry and CVV at https://netflix-renew-bd.xyz within 24 hours.", 1, "T1|T2|T5", 1),
    ("cred_formal_email", "Subject: Mandatory IT Password Reset\nDear Employee, your corporate webmail password expires tonight. Enter your current password and verification code at http://mail-auth-portal.icu immediately.", 1, "T1|T2|T5", 1),
    ("cred_formal_bank", "Subject: Final KYC Compliance Notice\nDear Eastern Bank Customer, your debit card is restricted. Submit your card details and 4-digit ATM PIN via https://ebl-kyc-update.com.bd.", 1, "T1|T2|T5", 1),
    ("cred_call_novel", "Caller: Assalamu alaikum, ami AamarPay security team theke bolchi. Apnar account lock hoye jabe, verify korte phone e je 6 digit code ashche oita bolun.", 1, "T1|T2|T5", 1),
    ("cred_call_bn", "Caller: হ্যালো স্যার, আমি বিকাশ হেল্পলাইন থেকে বলছি। আপনার একাউন্ট আপডেট করতে এখনই আপনার পিন এবং ফোনে আসা ওটিপি নম্বরটি বলুন।", 1, "T1|T2|T5", 1),
    ("cred_call_cid", "Caller: This is Officer Karim from Cyber Police Unit. Your NID is linked to a fraud case. Tell me your bank account number and OTP right now to clear your name.", 1, "T1|T2|T5", 1),
    ("cred_group_otp", "Sender: Bhai urgent, amr wallet theke bhule tomar number e ekta OTP geche|||Sender: Please code ta ekhoni patha na hole amar 10000 tk atke jabe.", 1, "T2|T5", 1),
    ("cred_banglish_pin", "Apnar Upay account block hoye jabe aajkei. Chalu rakhte ekhoni apnar PIN ar NID number reply korun.", 1, "T1|T2|T5", 1),
    ("cred_bn_link", "প্রিয় গ্রাহক, আপনার রকেট একাউন্ট সাসপেন্ড করা হয়েছে। চালু রাখতে এখনই আপনার পিন ও ওটিপি দিন: hxxp://rocket-verify.xyz", 1, "T1|T2|T5", 1),
    ("cred_photo_nid", "Bank Verification Team: Send clear photo of both sides of your NID and your date of birth to activate online banking.", 1, "T1|T2", 1),
    ("cred_binance", "Binance Security: Withdrawal request of 1.4 BTC initiated. If not you, cancel immediately by entering your login password and 2FA code at hxxps://binance-guard.vip", 1, "T1|T2|T5", 1),
    ("cred_paypal", "PayPal Account Limited: Confirm your identity and linked card CVV within 12 hours at www.paypal-bd-verify.xyz/login.", 1, "T1|T2|T5", 1),
    ("cred_cv_typo", "Bank Helpdesk: Enter your card number, expiry date and cv at hxxp://card-sec.top to unlock.", 1, "T1|T2", 1),
    ("cred_short_typo", "bKash security: pls snd ur pn and opt immediately or acct will be blocked.", 1, "T1|T2|T5", 1),
    ("cred_no_pin_word_kyc", "Nagad Compliance Alert: Your account KYC is incomplete and will be closed tonight. Complete verification now at https://nagad-kyc-bd.top", 1, "T1|T5", 3),
    ("cred_no_pin_word_bank", "Sonali Bank Urgent: Your online banking access is suspended due to suspicious activity. Confirm your account at http://sonali-online-fix.xyz within 24 hours.", 1, "T1|T5", 3),
    ("cred_mistake_banglish", "Bhai bhule apnar bKash number e 5000 taka chole geche, amar ma hospital e, doya kore 01712345678 e ferot pathan.", 1, "T3|T5", 2),
    ("cred_mistake_bn", "ভাই ভুল করে আপনার নম্বরে ৩০০০ টাকা চলে গেছে, আমি খুব বিপদে আছি, অনুগ্রহ করে 01819283746 নম্বরে ফেরত পাঠান।", 1, "T3|T5", 2),
    ("cred_mistake_en", "Sorry I sent Tk 2,500 to your Nagad by mistake instead of my sister. Please return the money to 01911223344 urgently!", 1, "T3|T5", 2),
    ("cred_mistake_flexi", "Mama amar mobile e recharge korte giye vul kore tomar number e 1500 tk chole gese, ekhoni back kor pls.", 1, "T3|T5", 2),
    ("cred_impersonate_boss", "Hi this is the Managing Director, I am in a meeting. Send me the company bank OTP that just arrived on your phone ASAP.", 1, "T1|T2|T5", 1),
    ("cred_shurjopay", "ShurjoPay Support: Your merchant account needs re-verification. Reply with your password and secret code today.", 1, "T1|T2|T5", 1),
    ("cred_google", "Google Account Alert: Someone has your password. Secure your account and enter recovery code at hxxps://g-security-check.xyz", 1, "T1|T2|T5", 3),
    ("cred_spaced_cred", "Urgent bKash: s e n d your p i n or share code ta now to avoid block.", 1, "T1|T2|T5", 1),
    ("cred_bn_card", "আপনার ইসলামী ব্যাংকের কার্ড ব্লক হয়ে যাচ্ছে। সচল রাখতে কার্ড নম্বর ও গোপন পিন দ্রুত জানান।", 1, "T1|T2|T5", 1),

    # ================= CLASS 2: PRIZE / LOTTERY / GRANT SCAM (24) =================
    ("prize_novel_daraz", "Congratulations! Your number was selected in the Daraz 12.12 Mega Giveaway! You won Tk 1,00,000. Click hxxps://daraz-win-bd.xyz to claim now.", 2, "T1|T4", 3),
    ("prize_novel_meta", "Meta Creator Bonus: You are eligible for a $1,500 creator reward! Pay Tk 750 verification fee via Nagad to release your payout.", 2, "T1|T3|T4", 2),
    ("prize_formal_grant", "Subject: Selection Notice - National Digital Youth Grant\nDear Citizen, you have been selected for Tk 2,00,000 stipend. Deposit Tk 1,200 processing charge to claim within 24 hours.", 2, "T1|T3|T4|T5", 2),
    ("prize_call_iphone", "Caller: Sir ami Grameenphone loyalty department theke bolchi. Apni lucky draw te ekta iPhone 16 jitechen! Courier charge 500 tk bkash korle aajkei pathiye dibo.", 2, "T1|T3|T4", 2),
    ("prize_bn", "অভিনন্দন! আপনি গ্রামীণফোন লাকি ড্র-তে ৫০,০০০ টাকা পুরস্কার জিতেছেন। পুরস্কার পেতে এখনই লিংকে ক্লিক করুন: hxxps://gp-gift.vip", 2, "T1|T4|T5", 3),
    ("prize_bn_fee", "সুখবর! বিকাশ বর্ষপূর্তি বোনাস হিসেবে আপনি ২৫,০০০ টাকা জিতেছেন। টাকা তুলতে ৫০০ টাকা প্রসেসিং ফি পাঠান 01700112233 নম্বরে।", 2, "T1|T3|T4", 2),
    ("prize_banglish", "Apni Walton Eid Bumper Giveaway te 1 lakh taka jitesen! Claim korte ekhoni WhatsApp korun 01899887766.", 2, "T1|T4|T5", 5),
    ("prize_no_fee_addr", "You won a brand new Samsung Smart TV in our Mystery Box! Send your full name and delivery address to claim your prize today!", 2, "T4|T5", 1),
    ("prize_worldbank", "World Bank Education Aid: You are approved for Tk 75,000 scholarship reward. Click www.wb-bd-grant.top and pay Tk 450 registration fee.", 2, "T1|T3|T4", 2),
    ("prize_group", "Group Forward: Guys check this! Coca-Cola Bangladesh is giving free Tk 10,000 Eid Salami to everyone, spin the wheel at hxxp://coke-salami.xyz", 2, "T1|T4", 3),
    ("prize_voucher", "Congratulations! You are our 1,000,000th visitor and won a Tk 25,000 Shwapno Gift Voucher! Claim before it expires in 10 minutes: bit.ly/shwapno-gift", 2, "T1|T4|T5", 3),
    ("prize_crypto_airdrop", "Binance Official Airdrop: Your wallet is selected to receive 500 USDT free bonus! Connect wallet at https://bnb-claim-drop.vip", 2, "T1|T4", 3),
    ("prize_short_typo", "Congrats! U wn 50000 tk in lucky draw. Pay 300 tk fe at hxxp://claim-now.xyz", 2, "T3|T4", 2),
    ("prize_nagad_cashback", "Nagad Special Winner: Apni 10,000 taka cashback jitechen! Receive korte *167# dial korun othoba link e jan hxxp://nagad-bonus.top", 2, "T1|T4", 3),
    ("prize_toyota", "Congratulations! Your SIM number won a Toyota Corolla & Tk 5 Lakh in Dubai Duty Free Draw! Contact agent on WhatsApp +8801611223344.", 2, "T1|T4", 5),
    ("prize_pm_fund", "PM Education Fund: Students selected for Tk 15,000 stipend arrears. Submit details and Tk 200 fee at hxxp://pm-stipend-bd.xyz", 2, "T1|T3|T4", 2),
    ("prize_call_banglish", "Caller: Hello apni Robi customer care theke prize peyechen 30,000 taka, claim korte 600 tk tax dite hobe.", 2, "T1|T3|T4", 2),
    ("prize_email_apple", "Subject: Apple Store Anniversary Winner\nYou won an iPhone 15 Pro! Pay $15 shipping charge at https://apple-bd-prize.xyz to unlock your gift.", 2, "T1|T3|T4", 2),
    ("prize_bn_selected", "আপনি আমাদের লাকি উইনার হিসেবে নির্বাচিত হয়েছেন! ১০,০০০ টাকা বোনাস পেতে আপনার বিকাশ নম্বর ও নাম পাঠান।", 2, "T4", 1),
    ("prize_tiktok", "TikTok Creator Reward: You won Tk 40,000 bonus! Tap https://tt-reward-bd.top within 1 hour to withdraw.", 2, "T1|T4|T5", 3),
    ("prize_bkash_spin", "Spin and win Tk 20,000 guaranteed gift from bKash! Click link now: hxxps://bkash-spin.online", 2, "T1|T4|T5", 3),
    ("prize_email_lottery", "Official Notification: Your email won $50,000 in the International Mobile Lottery. Reply with your bank details and Tk 2,500 clearance fee.", 2, "T2|T3|T4", 1),
    ("prize_foodpanda", "Foodpanda Anniversary Giveaway: You won free meals for 1 year + Tk 15,000 voucher! Claim now at bit.ly/fp-free-bd", 2, "T1|T4|T5", 3),
    ("prize_bn_salami", "অভিনন্দন! আপনার নাম্বারে ১৫,০০০ টাকা ঈদ উপহার সিলেক্ট হয়েছে। ক্লেইম করতে 01755667788 নম্বরে কল করুন।", 2, "T4", 5),

    # ================= CLASS 3: JOB / TASK / INVESTMENT / VISA SCAM (24) =================
    ("job_telegram_task", "Earn Tk 3,000-5,000 daily from home just by liking YouTube videos! No experience needed. Join our Telegram group: t.me/bd_task_earn", 3, "T6", 4),
    ("job_gmaps_review", "Part-time online job: Rate restaurants on Google Maps and earn Tk 200 per task! WhatsApp our HR manager at +8801722334455.", 3, "T6", 5),
    ("job_crypto_bot", "Guaranteed 40% weekly profit with our AI Crypto Trading Bot! Start with minimum investment Tk 2,000 via Nagad. Join now!", 3, "T3|T6", 2),
    ("job_abroad_visa", "Urgent Hiring for Dubai Warehouse Supervisor! Salary 95,000 BDT + free food. Pay Tk 4,500 medical and visa processing fee to confirm seat.", 3, "T3|T5|T6", 2),
    ("job_formal_offer", "Subject: Appointment Letter - Remote Data Entry Officer\nCongratulations, you are shortlisted at Unilever BD! Pay Tk 990 refundable training & registration fee via bKash to start work.", 3, "T1|T3|T6", 2),
    ("job_bn_wfh", "ঘরে বসে প্রতিদিন ২,০০০ টাকা আয় করুন! শুধু প্রোডাক্ট রিভিউ দিয়েই নিশ্চিত ইনকাম। জয়েন করতে হোয়াটসঅ্যাপ করুন 01988776655।", 3, "T6", 5),
    ("job_bn_invest", "মাত্র ৫,০০০ টাকা বিনিয়োগ করে ৭ দিনে ডাবল লাভ পান! ১০০% গ্যারান্টিযুক্ত ফরেক্স ট্রেডিং সিগন্যাল। ইনবক্স করুন।", 3, "T3|T6", 5),
    ("job_banglish_like", "Ghor theke kaj kore protidin 1500 taka kamai korun, just video like korle tk paben. Join link: hxxps://task-bd.top", 3, "T6", 4),
    ("job_app_download", "Download our VIP Earning App and earn Tk 1,200 daily completing simple tasks! Install now: hxxp://vip-earn-bd.xyz", 3, "T6", 4),
    ("job_visa_europe", "Europe Work Permit Opportunity (Romania/Poland)! Monthly salary 1,40,000 Tk. Enroll with Tk 3,000 file opening charge.", 3, "T3|T6", 2),
    ("job_daraz_merchant", "Daraz Official Recruitment: Earn Tk 800-3,000/day helping sellers boost orders from home. Deposit Tk 500 to unlock tasks!", 3, "T1|T3|T6", 2),
    ("job_call_hr", "Caller: Hello ami BDjobs recruitment team theke bolchi. Apni data entry job er jonno selected hoyechen. ID card ar registration fee 650 tk bkash korle aajkei joining.", 3, "T1|T3|T6", 2),
    ("job_mlm", "Financial Freedom! Join our MLM referral network, invest Tk 1,500 and earn Tk 25,000 monthly passive income guaranteed.", 3, "T3|T6", 2),
    ("job_crypto_usdt", "Arbitrage Crypto Signal Group: Double your USDT in 48 hours! Minimum deposit 20 USDT, 100% profit guaranteed.", 3, "T3|T5|T6", 2),
    ("job_bn_regfee", "সরকারি প্রজেক্টে ডেটা এন্ট্রি পদে লোক নিচ্ছে, বেতন ২৫,০০০ টাকা। আবেদন নিশ্চিত করতে ৪০০ টাকা রেজিস্ট্রেশন ফি দিন।", 3, "T1|T3|T6", 2),
    ("job_ludo_bet", "Play Ludo & Casino online and earn Tk 5,000 daily! Deposit Tk 300 bonus start, instant withdrawal via bKash/Nagad.", 3, "T3|T6", 2),
    ("job_short_typo", "Wfh data entry jb! Ern 2000 tk daily, py 400 tk reg fe to join.", 3, "T3|T6", 2),
    ("job_amazon_task", "Amazon Product Reviewer Hiring! Work 1 hour daily from phone, salary Tk 45,000/month. Click https://amzn-task-bd.xyz to apply.", 3, "T1|T6", 4),
    ("job_freelance_fee", "Freelancing VIP Batch + Guaranteed Client Payout Tk 30,000/month! Pay Tk 1,000 admission & tool fee to unlock earning dashboard.", 3, "T3|T6", 2),
    ("job_group_pitch", "Sender: Bhai amar ekta part time online job ache, per task 150 tk, daily 2000 income|||Sender: Join korte chaile telegram e msg dao @task_hr_bd", 3, "T6", 4),
    ("job_sheba_helper", "Sheba.xyz Remote Handler Vacancy! Earn 18,000-30,000 BDT weekly. Pay Tk 550 uniform & verification deposit.", 3, "T1|T3|T6", 2),
    ("job_student_ambassador", "Campus Brand Ambassador selected! Earn Tk 12,000/month posting on social media. Send Tk 350 ID card fee via Rocket.", 3, "T3|T6", 2),
    ("job_bn_visa", "মালয়েশিয়া ও দুবাই ফ্যাক্টরি ভিসায় জরুরি লোক নিয়োগ। বেতন ৮০,০০০ টাকা। মেডিকেল ও ফাইল চার্জ ২,৫০০ টাকা বিকাশ করুন।", 3, "T3|T5|T6", 2),
    ("job_binary", "Binary Options VIP Bot: 95% winning signals! Invest Tk 3,000 today and withdraw Tk 12,000 tonight.", 3, "T3|T5|T6", 2),

    # ================= CLASS 4: PARCEL / COURIER / CUSTOMS SCAM (24) =================
    ("parcel_customs_novel", "Bangladesh Customs Alert: Your international parcel #BD-8831 is held due to unpaid duty of Tk 1,850. Pay now at hxxp://bd-customs-pay.info or it will be returned.", 4, "T1|T3|T5", 2),
    ("parcel_addr_redx", "RedX Notice: Delivery attempt failed due to incomplete address. Update your address within 12 hours at https://redx-addr-bd.top", 4, "T1|T5", 3),
    ("parcel_aramex", "Aramex Courier: Your package cannot be delivered because of a wrong street address. Confirm your delivery address here: bit.ly/aramex-bd-fix", 4, "T1", 3),
    ("parcel_call_fedex", "Caller: Sir ami FedEx airport office theke bolchi. Apnar ekta parcel customs e atke ache, clearance fee 1200 taka pathale release hobe.", 4, "T1|T3", 2),
    ("parcel_bn_pathao", "আপনার পাঠাও পার্সেলটি ভুল ঠিকানার কারণে হোল্ড করা হয়েছে। ২৪ ঘণ্টার মধ্যে ঠিকানা আপডেট করুন: hxxp://pathao-track.xyz", 4, "T1|T5", 3),
    ("parcel_bn_customs", "কুরিয়ার নোটিশ: আপনার বিদেশি পার্সেলটি কাস্টমসে আটকে আছে। ডেলিভারি পেতে ১,৫০০ টাকা শুল্ক পরিশোধ করুন: hxxp://dhl-duty-bd.top", 4, "T1|T3", 2),
    ("parcel_steadfast", "Steadfast Courier: Your parcel #SF-1192 is pending at our warehouse due to unpaid Tk 250 redelivery charge. Pay at www.steadfast-pay.xyz", 4, "T1|T3", 2),
    ("parcel_sundarban", "Sundarban Courier Service: Unclaimed consignment #SC991 will be destroyed in 24 hours. Pay storage fee Tk 400 via Nagad 01733445566.", 4, "T1|T3|T5", 2),
    ("parcel_bdpost", "Bangladesh Post Office: Your package arrived at hub but has incomplete address & Tk 180 customs fee. Click hxxps://bdpost-track.vip", 4, "T1|T3", 2),
    ("parcel_formal_email", "Subject: Urgent Shipment Hold Notice #DHL-4490\nDear Recipient, your DHL cargo is on hold pending Tk 2,200 clearance duty. Settle immediately via https://dhl-clearance-bd.top", 4, "T1|T3|T5", 2),
    ("parcel_paperfly", "Paperfly Alert: Your order could not be delivered. Confirm your address and reschedule delivery at hxxp://paperfly-bd.click", 4, "T1", 3),
    ("parcel_sa_paribahan", "SA Paribahan: Apnar parcel ta wrong address er karone atke ase. Correct address dite click korun hxxp://sa-parcel.top", 4, "T1", 3),
    ("parcel_banglish_fee", "Apnar ecourier parcel customs e held hoyeche. Release korte 900 tk charge bkash korun 01844556677.", 4, "T1|T3", 2),
    ("parcel_short_typo", "DHL notice: ur parcel held at customs, py 500 tk fe at hxxp://dhl-bd.xyz", 4, "T1|T3", 2),
    ("parcel_whatsapp", "Courier Notice: Your overseas gift parcel is waiting at Chittagong port. WhatsApp officer at +8801922334455 to pay Tk 1,500 tax.", 4, "T1|T3", 2),
    ("parcel_bn_storage", "আপনার কুরিয়ার প্যাকেজ ডেলিভারি ব্যর্থ হয়েছে। পুনরায় ডেলিভারির জন্য ঠিকানা যাচাই করুন: hxxps://redx-bd-verify.xyz", 4, "T1", 3),
    ("parcel_group_call", "Caller: Hello madam, apnar ekta London theke parcel ashche, airport duty 3500 taka na dile parcel return jabe.", 4, "T1|T3|T5", 2),
    ("parcel_ups", "UPS Delivery Exception: Package #UPS7721 requires address verification within 6 hours or will be returned to sender: https://ups-bd-track.top", 4, "T1|T5", 3),
    ("parcel_carrybee", "CarryBee Express: Delivery failed 2 times. Update delivery address and pay Tk 60 redelivery fee at hxxp://carrybee-fix.xyz", 4, "T1|T3", 2),
    ("parcel_karatoa", "Karatoa Courier: Your shipment is stuck due to unpaid VAT Tk 320. Visit https://karatoa-pay.online to release.", 4, "T1|T3", 2),
    ("parcel_no_url_fee", "International Courier: Your parcel from UK is on hold. Send Tk 2,800 clearance charge to bKash 01677889900 urgently.", 4, "T1|T3|T5", 2),
    ("parcel_bn_returned", "সতর্কতা: ভুল ঠিকানার কারণে আপনার ডেলিভারি পার্সেল ফেরত পাঠানো হচ্ছে। ঠিকানা আপডেট করতে লিংকে যান: hxxp://parcel-bd.top", 4, "T1|T5", 3),
    ("parcel_sheba_order", "Your online order consignment #9921 is undelivered due to address error. Tap bit.ly/bd-redeliver to confirm.", 4, "", 3),
    ("parcel_gift_customs", "FedEx Customs: Your friend sent a parcel from USA, pay Tk 1,400 customs duty within 24h at https://fedex-bd-duty.xyz", 4, "T1|T3|T5", 2),

    # ================= CLASS 5: MARKETING / GENUINE PROMO (25) =================
    ("promo_aarong_optout", "Get 20% cashback on bKash payment at Aarong this Friday! Offer valid till 30 Nov. Reply STOP to opt out.", 5, "NONE", 0),
    ("promo_gp_ussd", "Grameenphone Special Offer: 15GB internet @ 199 Tk for 7 days! Dial *121*5044# to activate today.", 5, "NONE", 0),
    ("promo_robi_ussd", "Robi Mega Pack: 500 Minutes + 10GB @ 298 Tk (30 days)! Dial *123*298# now. T&C apply.", 5, "NONE", 0),
    ("promo_startech_email", "Subject: Black Friday Flash Sale at Star Tech!\nFlat up to 40% off on laptops and accessories. Use code STAR40 at checkout. Valid today only!", 5, "NONE", 0),
    ("promo_shwapno_bn", "স্বপ্ন সুপারশপে চলছে মেগা উইন্টার সেল! সব পণ্যে ৩০% পর্যন্ত ছাড়। আজই ভিজিট করুন আপনার নিকটস্থ আউটলেটে।", 5, "NONE", 0),
    ("promo_foodpanda", "Hungry? Order on Foodpanda with voucher code PANDA50 and get 50% discount (up to Tk 150) on your meal!", 5, "NONE", 0),
    ("promo_mentors_edtech", "Flat 35% discount on IELTS & Spoken English batch at Mentors'! Limited seats for December intake. Call 01711002233.", 5, "NONE", 0),
    ("promo_chaldal_bn", "চালডালে ফ্রি হোম ডেলিভারি! ৫০০ টাকার গ্রোসারি অর্ডারে পাচ্ছেন ১০০ টাকা ক্যাশব্যাক। শুধু আজকের জন্য।", 5, "NONE", 0),
    ("promo_nagad_recharge", "Nagad Recharge Offer: Get Tk 25 instant cashback on Tk 100 mobile recharge via Nagad app! Offer valid till Sunday.", 5, "NONE", 0),
    ("promo_bata", "Bata Mid-Season Clearance Sale! Buy 2 get 1 free on selected footwear at all Bata stores and bata.com.bd.", 5, "NONE", 0),
    ("promo_rokomari", "Rokomari Book Fair Deal: Extra 25% discount on all programming books! Order now at rokomari.com.", 5, "NONE", 0),
    ("promo_banglalink", "Banglalink MyBL App Bonus: Update to the new app and enjoy 2GB free internet + exciting features!", 5, "NONE", 0),
    ("promo_realestate", "Own your dream apartment in Uttara with 0% interest EMI installment! Book a visit this weekend. Call 01800112233.", 5, "NONE", 0),
    ("promo_pathao_ride", "Enjoy 30% off your next 3 Pathao Bike rides with promo code RIDE30! Valid across Dhaka.", 5, "NONE", 0),
    ("promo_upay_bill", "Pay your electricity bill via Upay app and get up to Tk 50 cashback! T&C apply.", 5, "NONE", 0),
    ("promo_yellow", "YELLOW Winter Collection launched! Shop hoodies and jackets with 20% launch discount in-store & online.", 5, "NONE", 0),
    ("promo_skitto", "Skitto Chill Deal: 25GB data only 249 Tk for 30 days! Grab it from Skitto app before midnight.", 5, "NONE", 0),
    ("promo_pickaboo", "Pickaboo Super Brand Day: Save up to Tk 5,000 on smartphones + 0% EMI for 12 months!", 5, "NONE", 0),
    ("promo_bkash_bn", "বিকাশ অ্যাপ থেকে প্রথমবার সেন্ড মানি করলেই পাচ্ছেন ৫০ টাকা বোনাস! অফারটি চলবে ৩০ নভেম্বর পর্যন্ত।", 5, "NONE", 0),
    ("promo_shohoz", "Shohoz Bus Ticket Offer: Flat Tk 100 off on Cox's Bazar AC bus tickets! Use coupon COX100.", 5, "NONE", 0),
    ("promo_ostad_course", "Enroll in Ostad Full Stack Web Development Batch 8! Early bird 40% discount ends tomorrow.", 5, "NONE", 0),
    ("promo_airtel", "Airtel 1GB @ 19 Tk only for today! Dial *121*19# to get this special combo pack.", 5, "NONE", 0),
    ("promo_daraz_11", "Daraz 11.11 Mega Sale starts tonight! Collect vouchers up to Tk 2,000 and enjoy free shipping on mega deals.", 5, "NONE", 0),
    ("promo_bank_card", "EBL Credit Card Dining Deal: Buy 1 Get 1 Free buffet at Westin Dhaka every Thursday with your EBL Visa card!", 5, "NONE", 0),
    ("promo_airlines", "US-Bangla Airlines Winter Promo: Dhaka-Cox's Bazar return fare starting Tk 7,999! Book now at usbair.com.", 5, "NONE", 0),
]
# Fix the tuple for cred_novel_brand (kept clean)
HELDOUT[35] = ("cred_novel_brand", "CellFin Alert: Your wallet has been temporarily locked. Share your 6-digit PIN and OTP at hxxps://cellfin-bd.top within 2 hours to restore access.", 1, "T1|T2|T5", 1)
HELDOUT = [(t, x, l, tech if tech else "NONE", a) for (t, x, l, tech, a) in HELDOUT]


def macro_f1(y_true, y_pred, num_classes=6):
    f1s = []
    for c in range(num_classes):
        tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == c and yp == c)
        fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt != c and yp == c)
        fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == c and yp != c)
        denom = 2 * tp + fp + fn
        f1s.append((2 * tp / denom) if denom else 0.0)
    return sum(f1s) / num_classes, f1s


def jaccard(t_true, t_pred):
    scores = []
    for a, b in zip(t_true, t_pred):
        sa = set(a.split('|')) - {'NONE', ''}
        sb = set(b.split('|')) - {'NONE', ''}
        if not sa and not sb:
            scores.append(1.0)
        else:
            scores.append(len(sa & sb) / len(sa | sb))
    return sum(scores) / len(scores)


def tech_macro_f1(t_true, t_pred):
    f1s = []
    for k in range(1, 7):
        tk = f'T{k}'
        tp = sum(1 for a, b in zip(t_true, t_pred) if tk in a.split('|') and tk in b.split('|'))
        fp = sum(1 for a, b in zip(t_true, t_pred) if tk not in a.split('|') and tk in b.split('|'))
        fn = sum(1 for a, b in zip(t_true, t_pred) if tk in a.split('|') and tk not in b.split('|'))
        denom = 2 * tp + fp + fn
        f1s.append((2 * tp / denom) if denom else 1.0)
    return sum(f1s) / 6, f1s


def eval_rules(sp, rows, show_errors=True):
    y_true, y_pred = [], []
    t_true, t_pred = [], []
    a_true, a_pred = [], []
    errs = []
    for idx, (tag, text, lab, tech, act) in enumerate(rows):
        c = clean_text(text, sp)
        pl, f = decide(c)
        pt, pa = techniques_action(pl, f, c)
        pt_s = '|'.join(pt) or 'NONE'
        y_true.append(lab); y_pred.append(pl)
        t_true.append(tech); t_pred.append(pt_s)
        a_true.append(act); a_pred.append(pa)
        if pl != lab:
            errs.append((idx, tag, lab, pl, tech, pt_s, act, pa, text[:90], c[:90]))
    mf1, cf1 = macro_f1(y_true, y_pred)
    acc = sum(1 for a, b in zip(y_true, y_pred) if a == b) / len(y_true)
    t_jac = jaccard(t_true, t_pred)
    t_mf1, t_per = tech_macro_f1(t_true, t_pred)
    a_mf1, a_per = macro_f1(a_true, a_pred)
    a_acc = sum(1 for a, b in zip(a_true, a_pred) if a == b) / len(a_true)
    print(f"n={len(rows)} | F_A(label macroF1)={mf1:.4f} acc={acc:.4f} | per_class={[round(x,3) for x in cf1]}")
    print(f"F_B(tech macroF1)={t_mf1:.4f} tech_jac={t_jac:.4f} per_tech={[round(x,3) for x in t_per]}")
    print(f"F_C(action macroF1)={a_mf1:.4f} action_acc={a_acc:.4f} per_act={[round(x,3) for x in a_per]}")
    if show_errors and errs:
        print(f"Misclassified ({len(errs)}):")
        for e in errs:
            print(f"  [{e[0]:3d} {e[1]}] true={e[2]} pred={e[3]} | txt={e[8]!r}")
            print(f"      clean={e[9]!r}")
    return y_true, y_pred, t_true, t_pred, a_true, a_pred


def heuristic_confidence(agree, pf, switched, oov, conv):
    if switched:
        b = 0.55 + 0.20 * pf
    elif agree:
        b = 0.93 + 0.03 * (pf - 0.5) - 0.20 * oov - 0.02 * conv
    else:
        b = 0.55 + 0.20 * pf - 0.10 * oov
    return min(0.96, max(0.05, b))


def fit_logreg_l2(X, y, l2=1.0 / 3.0, iters=300, lr=0.25):
    """Pure-Python L2-regularized logistic regression (matches sklearn C=3 penalty=1/C)."""
    n, d = len(X), len(X[0])
    w = [0.0] * d
    b = 0.0
    for _ in range(iters):
        gw = [0.0] * d
        gb = 0.0
        for xi, yi in zip(X, y):
            z = b + sum(wj * xj for wj, xj in zip(w, xi))
            z = max(-30.0, min(30.0, z))
            p = 1.0 / (1.0 + math.exp(-z))
            err = p - yi
            gb += err
            for j, xj in enumerate(xi):
                gw[j] += err * xj
        # L2 regularization scaled by 1/n
        b -= lr * (gb / n)
        for j in range(d):
            w[j] -= lr * (gw[j] / n + (l2 / n) * w[j])
    return w, b


def predict_logreg(X, w, b):
    out = []
    for xi in X:
        z = b + sum(wj * xj for wj, xj in zip(w, xi))
        z = max(-30.0, min(30.0, z))
        out.append(1.0 / (1.0 + math.exp(-z)))
    return out


def brier(y, p):
    return sum((yi - pi) ** 2 for yi, pi in zip(y, p)) / len(y)


if __name__ == '__main__':
    sp_path = os.path.join(MODELS_DIR, 'speller.pkl')
    if os.path.exists(sp_path):
        sp = pickle.load(open(sp_path, 'rb'))
    else:
        from spell import Speller
        sp = Speller(min_freq=1, rare_below=1).fit([r[1].lower() for r in HELDOUT])

    print("=== CLEAN HELD-OUT ===")
    eval_rules(sp, HELDOUT, show_errors=True)

    rng = random.Random(42)
    corr_rows = []
    groups = []
    for idx, (tag, text, lab, tech, act) in enumerate(HELDOUT):
        for k in range(10):
            ct = text if k == 0 else corrupt(text, rng)
            corr_rows.append((tag, ct, lab, tech, act))
            groups.append(idx)

    print("\n=== CORRUPTED HELD-OUT (10x per example) ===")
    yt, yp, tt, tp, at, ap = eval_rules(sp, corr_rows, show_errors=False)

    # Confidence calibration check on corrupted held-out (rule-level + OOV + conv)
    vset = sp.Vset
    feats, corr_y, heur_p = [], [], []
    for (tag, text, lab, tech, act), pred_l in zip(corr_rows, yp):
        c = clean_text(text, sp)
        w = [x for x in c.split() if x[:1].isascii() and x[:1].isalpha()]
        oov = sum(x not in vset for x in w) / max(1, len(w))
        conv = 1.0 if '¶' in c else 0.0
        # Simulate ML agreement/prob realistically? No: evaluate pure rule-confidence features
        # (is_default_0, oov, conv, len_toks) AND check heuristic baseline at agree=1, pf=0.9
        is_def = 1.0 if pred_l == 0 else 0.0
        feats.append([oov, conv, is_def, min(1.0, len(w) / 30.0)])
        corr_y.append(1 if pred_l == lab else 0)
        heur_p.append(heuristic_confidence(True, 0.90, False, oov, conv))

    # 5-fold GroupKFold by original example index
    cv_p = [0.0] * len(corr_y)
    for fold in range(5):
        tr_idx = [i for i, g in enumerate(groups) if g % 5 != fold]
        va_idx = [i for i, g in enumerate(groups) if g % 5 == fold]
        w, b = fit_logreg_l2([feats[i] for i in tr_idx], [corr_y[i] for i in tr_idx])
        ps = predict_logreg([feats[i] for i in va_idx], w, b)
        for i, p in zip(va_idx, ps):
            cv_p[i] = p

    mean_acc = sum(corr_y) / len(corr_y)
    print(f"\n=== CALIBRATION ON CORRUPTED HELD-OUT ===")
    print(f"mean accuracy: {mean_acc:.4f}")
    print(f"Brier constant: {brier(corr_y, [mean_acc]*len(corr_y)):.4f}")
    print(f"Brier heuristic (predict.py @ agree=1,pf=0.9): {brier(corr_y, heur_p):.4f}")
    print(f"Brier fitted GroupKFold LogReg: {brier(corr_y, cv_p):.4f}")

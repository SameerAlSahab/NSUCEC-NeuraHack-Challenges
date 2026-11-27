import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from norm import normalize, base
from spell import Speller, TOKRE, SHORT_MAP

TOK2 = re.compile(r"¶|[a-z]+|[\u0980-\u09FF]+|\d+|[*#]|[.!?।:]|[^\sa-z\u0980-\u09FF\d]")
URL_RE = re.compile(
    r"(?:hxxps?|https?|ftp)\s?:\s?/\s?/\s?\S+"
    r"|\bwww\s?[\[\(]?\.?[\]\)]?\s?[a-z0-9\-]+\S*"
    r"|\b(?:bit\s?[\[\(]?\.?[\]\)]?\s?ly|t\s?[\[\(]?\.?[\]\)]?\s?me|wa\s?[\[\(]?\.?[\]\)]?\s?me|forms\s?[\[\(]?\.?[\]\)]?\s?gle|tinyurl\S*)/\S+"
    r"|\b(?:bit\s?[\[\(]?\.?[\]\)]?\s?ly|tinyurl)\S*"
    r"|\b[\w\-]+\s?[\[\(]\s?\.?\s?[\]\)]\s?(?:com|net|org|xyz|top|click|link|info|vip|live|online|co|cc|bd|site|app|me)\b\S*"
    r"|\b[a-z0-9\-]{2,}\.(?:com|net|org|xyz|top|click|link|info|vip|live|online|co|cc|bd|site|app|me|icu|club|buzz|work)(?:\.[a-z]{2})?/\S+"
)
PHONE_RE = re.compile(
    r"(?:\+\s?)?(?:880\s?)?0?1[3-9x]\s?\d?\s?x{2,}\s?\d{0,2}"
    r"|(?:\+\s?880[\s\-]?)?0?1[3-9]\d[\s\-]?\d{4}[\s\-]?\d{4}\b"
    r"|\b01\d{9}\b|\+\s?880\s?1\d{9}|\b09\d{3}\s?-\s?x+|\b0?1[3-9]x{2,}\d*"
)
MANUAL = SHORT_MAP
SPLIT_TA = re.compile(r'^(otp|pin|code|nid|cvv|password)(ta|er|ke|ti)$')
_HR_CTX = re.compile(r'\b(?:resume|interview|vacancy|career|careers|applicant|candidate|shortlisted|apply|hiring)\b')
_CARD_CTX = re.compile(r'\b(?:card|expiry|cvc|pin|otp|billing|debit|credit|atm)\b')


def clean_text(x, sp):
    n = base(x).lower()
    n = URL_RE.sub(' url ', n)
    n = PHONE_RE.sub(' phnum ', n)
    n = normalize(n)
    n = re.sub(r'(?<=[a-zA-Z\u0980-\u09FF])-(?=[a-zA-Z\u0980-\u09FF])', ' ', n).replace('|||', ' ¶ ')
    toks = TOK2.findall(n)
    has_card_ctx = bool(_CARD_CTX.search(n)) and not bool(_HR_CTX.search(n))
    out = []
    ntoks = len(toks)
    for i, w in enumerate(toks):
        if w == 'opt':
            nxt = toks[i + 1] if i + 1 < ntoks else ''
            w = w if nxt in ('out', 'in') else 'otp'
        elif w == 'cv':
            w = 'cvv' if has_card_ctx else w
        else:
            w = MANUAL.get(w, w)
        m = SPLIT_TA.match(w)
        if m:
            out.extend([m.group(1), m.group(2)])
            continue
        out.append(sp.fix_token(w))
    return ' '.join(out)

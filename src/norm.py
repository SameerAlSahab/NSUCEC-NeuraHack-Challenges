import re, unicodedata
CYR = {'а':'a','е':'e','о':'o','р':'p','с':'c','у':'y','х':'x','і':'i','ї':'i','ј':'j','һ':'h','ԁ':'d','ԛ':'q','ѕ':'s','ɡ':'g','ӏ':'l','к':'k','м':'m','т':'t','н':'h','в':'b','ь':'b','ν':'v','ο':'o','α':'a','ε':'e','ρ':'p','τ':'t','ι':'i','κ':'k','μ':'m','η':'n','χ':'x','υ':'u','ѵ':'v','ԑ':'e',
       'А':'A','Е':'E','О':'O','Р':'P','С':'C','Х':'X','І':'I','К':'K','М':'M','Т':'T','Н':'H','В':'B','Ѕ':'S','Ј':'J'}
ZW = re.compile('[​‌‍‎‏⁠⁡-⁤﻿­᠎‪-‮⁦-⁩]')
EMOJI = re.compile('[\U0001F000-\U0001FAFF☀-➿⬀-⯿⌀-⏿️⃣←-⇿■-◿⤀-⥿]')
SEP = re.compile('[ -   　 \t\r\n]+')
BN = re.compile('[ঀ-৿]')
BNDIG = str.maketrans('০১২৩৪৫৬৭৮৯','0123456789')
NOISE_TOK = {'wkrjfejejrn','zzqwpo','qzxvbn','asdkjh','mnbvcx','xkcdpl'}
LEET = {'4':'a','3':'e','1':'i','0':'o','5':'s','7':'t','@':'a','$':'s','8':'b'}
RUN = re.compile(r'([A-Za-z\u0980-\u09FF])\1{2,}')

def base(t):
    t = unicodedata.normalize('NFKC', t)
    t = ZW.sub('', t)
    t = EMOJI.sub(' ', t)
    t = SEP.sub(' ', t)
    return ''.join(CYR.get(c, c) for c in t)

_L = re.compile(r'(?<=[A-Za-z])[0-9@$](?=[A-Za-z])|(?<=[A-Za-z])[0-9@$]$|^[0-9@$](?=[A-Za-z]{2})')
_EMAIL = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}[.,!?:;]*$')
_UNIT = re.compile(r'^\d+(?:gb|mb|kb|tb|tk|st|nd|rd|th|hr|hrs|min|sec|am|pm)[.,!?:;]*$', re.I)
def leet_fix(tok):
    if _EMAIL.match(tok) or _UNIT.match(tok):
        return tok
    if re.search(r'[A-Za-z]', tok) and re.search(r'[0-9@$]', tok) and not BN.search(tok):
        return _L.sub(lambda m: LEET.get(m.group(0), m.group(0)), tok)
    return tok

def normalize(t, noise=NOISE_TOK, keep_case=False):
    t = base(t).translate(BNDIG)
    t = RUN.sub(r'\1', t)
    out = []
    for w in t.split(' '):
        if not w: continue
        if w.lower().strip('.,!?:;') in noise: continue
        out.append(leet_fix(w))
    t = ' '.join(out)
    return t if keep_case else t.lower()

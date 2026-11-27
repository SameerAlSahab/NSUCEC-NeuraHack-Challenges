"""Corpus-driven token repair: rare tokens -> nearest frequent token (typo/leet/lookalike residue),
safe short-word typo dictionary, and run-together word segmentation. Fit on unlabeled text."""
import re, collections
try:
    from rapidfuzz import process
    from rapidfuzz.distance import DamerauLevenshtein as DL
except ImportError:  # pure-Python fallback when rapidfuzz is not installed
    def _dl_dist(a, b):
        la, lb = len(a), len(b)
        d = [[0] * (lb + 1) for _ in range(la + 1)]
        for i in range(la + 1): d[i][0] = i
        for j in range(lb + 1): d[0][j] = j
        for i in range(1, la + 1):
            for j in range(1, lb + 1):
                cost = 0 if a[i - 1] == b[j - 1] else 1
                v = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
                if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                    v = min(v, d[i - 2][j - 2] + 1)
                d[i][j] = v
        return d[la][lb]

    class _DL:
        distance = staticmethod(_dl_dist)

    class _Proc:
        @staticmethod
        def extract(q, choices, scorer=None, score_cutoff=2, limit=8):
            lq = len(q)
            res = []
            for idx, c in enumerate(choices):
                if abs(len(c) - lq) > score_cutoff:
                    continue
                dist = _dl_dist(q, c)
                if dist <= score_cutoff:
                    res.append((c, dist, idx))
            res.sort(key=lambda x: x[1])
            return res[:limit]

        @staticmethod
        def extractOne(q, choices, scorer=None, score_cutoff=2, processor=None):
            res = _Proc.extract(q, choices, scorer=scorer, score_cutoff=score_cutoff, limit=1)
            return res[0] if res else None

    process, DL = _Proc, _DL

TOKRE = re.compile(r"[A-Za-z]+|[ঀ-৿]+|\d+|[^\sA-Za-zঀ-৿\d]")
SHORT_OK = {'a','e','r','o','i','ta','er','ke','ar','te','ki','na','ni','to','me','my','is','us','it','on','of','in','at','or','be','by','we','no','ok'}
# Safe short-word (len <= 3) typo dictionary: unambiguous high-signal typos missed by len >= 4 spell check
SHORT_MAP = {
    'fe': 'fee',
    'py': 'pay',
    'pn': 'pin',
    'pni': 'pin',
    'ipn': 'pin',
    'snd': 'send',
    'sed': 'send',
    'lnk': 'link',
    'tsk': 'task',
    'bnk': 'bank',
    'csh': 'cash',
    'fre': 'free',
    'cde': 'code',
    'coe': 'code',
    'tka': 'taka',
    'bil': 'bill',
    'wll': 'will',
    'frm': 'from',
    'fom': 'from',
    'crd': 'card',
    'jb': 'job',
    'ndi': 'nid',
    'ap': 'app',
    'msg': 'message',
    'acnt': 'account',
}

class Speller:
    def __init__(self, min_freq=300, rare_below=300):
        self.min_freq, self.rare_below = min_freq, rare_below
        self.map = {}
    def fit(self, texts):
        c = collections.Counter()
        for t in texts:
            c.update(w for w in TOKRE.findall(t) if w[0].isalpha())
        self.cnt = c
        self.V = [w for w, n in c.items() if n >= self.min_freq and len(w) >= 4]
        self.Vset = {w for w, n in c.items() if n >= self.min_freq}
        self.Vfreq = {w: c[w] for w in self.V}
        rare = [w for w, n in c.items() if n < self.rare_below and re.match('[A-Za-z]', w)]
        for w in rare: self.map[w] = self._fix(w)
        return self
    def _seg(self, w):
        n = len(w); best = [None]*(n+1); best[0] = (0, [])
        for i in range(1, n+1):
            for j in range(max(0, i-14), i):
                p = w[j:i]
                if best[j] is None: continue
                if p in self.Vset and (len(p) >= 3 or p in SHORT_OK):
                    sc = best[j][0] + 1 + (0 if len(p) > 2 else 1)
                    if best[i] is None or sc < best[i][0]: best[i] = (sc, best[j][1]+[p])
        return best[n][1] if best[n] and len(best[n][1]) <= 4 else None
    def _fix(self, w):
        if w in SHORT_MAP:
            return SHORT_MAP[w]
        L = len(w)
        if L < 4: return w
        self._first = w[0]
        co = 1 if L <= 8 else 2
        r = process.extractOne(w, self.V, scorer=DL.distance, score_cutoff=co, processor=None)
        if r and self.cnt[w]*30 < max(self.Vfreq[x[0]] for x in process.extract(w, self.V, scorer=DL.distance, score_cutoff=r[1], limit=8)):
            # among equal distance prefer most frequent
            cands = [x for x in process.extract(w, self.V, scorer=DL.distance, score_cutoff=r[1], limit=8) if x[0][0]==w[0]]
            if cands: return max(cands, key=lambda x: self.Vfreq[x[0]])[0]
        if L >= 7:
            s = self._seg(w)
            if s and len(s) > 1: return ' '.join(s)
        return w
    def fix_token(self, w):
        if w in SHORT_MAP:
            return SHORT_MAP[w]
        r = self.map.get(w)
        if r is None:
            r = w if (w in self.Vset or not re.match('[A-Za-z]', w)) else self._fix(w)
            self.map[w] = r
        return r
    def fix_text(self, t):
        return ' '.join(self.fix_token(w) for w in t.split(' '))

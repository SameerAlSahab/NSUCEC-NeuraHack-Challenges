import random, re
CYRL = {'a':'а','e':'е','o':'о','p':'р','c':'с','x':'х','i':'і','y':'у'}
NOISE = ['wkrjfejejrn','zzqwpo','qzxvbn','asdkjh','mnbvcx','xkcdpl']
EMO = ['🔥','🎁','💰','😊','🙏','⚠️','📲']
LEETM = {'a':'4','e':'3','i':'1','o':'0','s':'5'}
def corrupt(t, rng, p=0.5):
    def ch(w):
        if len(w) < 3 or rng.random() > 0.25: return w
        k = rng.choice(['del','ins','sub','rep','swap','cyr','leet','zw'])
        i = rng.randrange(len(w))
        if k=='del': return w[:i]+w[i+1:]
        if k=='ins': return w[:i]+rng.choice('abcdefghijklmnopqrstuvwxyz')+w[i:]
        if k=='sub': return w[:i]+rng.choice('abcdefghijklmnopqrstuvwxyz')+w[i+1:]
        if k=='rep': return w[:i]+w[i]*rng.randint(2,4)+w[i+1:]
        if k=='swap' and i<len(w)-1: return w[:i]+w[i+1]+w[i]+w[i+2:]
        if k=='cyr': return ''.join(CYRL.get(c,c) if rng.random()<.5 else c for c in w)
        if k=='leet': return ''.join(LEETM.get(c,c) if rng.random()<.5 else c for c in w)
        if k=='zw': return w[:i]+'​'+w[i:]
        return w
    parts = t.split(' ')
    out = []
    for w in parts:
        w = ch(w)
        if rng.random()<0.06: out.append(rng.choice(NOISE))
        if rng.random()<0.06: out.append(rng.choice(EMO))
        if rng.random()<0.05: w = ''.join(c.upper() if rng.random()<.5 else c for c in w)
        out.append(w)
    s = ' '.join(out)
    if rng.random()<0.3:  # drop some spaces
        s = re.sub(r' (?=[A-Za-z])', lambda m: '' if rng.random()<0.15 else ' ', s)
    return s

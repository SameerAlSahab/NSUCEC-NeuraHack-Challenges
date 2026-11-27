import sys, os, pickle, random, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, scipy.sparse as sp_
from sklearn.metrics import f1_score
from pipeline import clean_text
from decide import decide
from corrupt import corrupt
from train_ml import light
from paths import DATA_DIR, MODELS_DIR, data_file, model_file


def run_eval(texts, sp, ml):
    C = [clean_text(x, sp) for x in texts]
    R = [decide(c)[0] for c in C]
    X = sp_.hstack([ml['cw'].transform(C), ml['cc'].transform([light(x) for x in texts])]).tocsr()
    P = ml['heads']['label'].predict_proba(X)
    return np.array(R), P


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default=DATA_DIR)
    ap.add_argument('--sample', default=None)
    ap.add_argument('--models-dir', default=MODELS_DIR)
    a = ap.parse_args()

    sp = pickle.load(open(model_file('speller.pkl', a.models_dir), 'rb'))
    ml = pickle.load(open(model_file('ml.pkl', a.models_dir), 'rb'))
    s = pd.read_csv(data_file('sample.csv', a.sample, a.data_dir))

    rng = random.Random(0)
    rows = []
    for k in range(25):
        for i, r in s.iterrows():
            rows.append((i, r.label, corrupt(r.text, rng)))
    df = pd.DataFrame(rows, columns=['i', 'y', 'x'])
    R, P = run_eval(df.x, sp, ml)
    y = df.y.values
    print('corrupted n', len(df))
    print('rules  acc %.3f macroF1 %.3f' % ((R == y).mean(), f1_score(y, R, average='macro')))
    print('ml     acc %.3f macroF1 %.3f' % ((P.argmax(1) == y).mean(), f1_score(y, P.argmax(1), average='macro')))
    for tau in [0.5, 0.7, 0.85, 0.95]:
        pb = R.copy(); mlp = P.argmax(1); mx = P.max(1)
        sw = ((R == 0) | (R == 5)) & (mlp >= 1) & (mlp <= 4) & (mx >= tau)
        pb[sw] = mlp[sw]
        print('fallback tau', tau, 'switched', sw.sum(), 'acc %.3f macroF1 %.3f' % ((pb == y).mean(), f1_score(y, pb, average='macro')))
    agree = (R == P.argmax(1))
    print('agree rate', agree.mean(), 'acc when agree', (R[agree] == y[agree]).mean())
    Rc, Pc = run_eval(s.text, sp, ml)
    print('clean: rules', (Rc == s.label.values).mean(), 'ml', (Pc.argmax(1) == s.label.values).mean())

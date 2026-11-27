"""Leak-free GroupKFold(5) evaluation and logistic confidence calibration on corrupted sample.csv + HELDOUT.
Computes true out-of-fold ML predictions per group so neither ML nor calibration leaks across augmentations."""
import sys, os, re, pickle, random, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from sklearn.metrics import f1_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from decide import decide, techniques_action
from corrupt import corrupt
from train_ml import feats_text, fit_heads
from predict import confidence as heuristic_conf
from heldout_eval import HELDOUT
from paths import DATA_DIR, MODELS_DIR, data_file, model_file


def jac(A, B):
    i = (A & B).sum(1)
    u = (A | B).sum(1)
    return np.where(u == 0, 1, i / np.maximum(u, 1)).mean()


def tset(x):
    return set(x.split('|')) - {'NONE'}


def oov(c, vset):
    w = [x for x in c.split() if re.match('[a-z]', x)]
    return sum(x not in vset for x in w) / max(1, len(w))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default=DATA_DIR)
    ap.add_argument('--sample', default=None)
    ap.add_argument('--models-dir', default=MODELS_DIR)
    a = ap.parse_args()

    sp = pickle.load(open(model_file('speller.pkl', a.models_dir), 'rb'))
    rng = random.Random(7)
    rows = []
    for idx, (_tag, text, lab, tech, act) in enumerate(HELDOUT):
        for k in range(12):
            rows.append((f'ho_{idx}', lab, act, tech, text if k < 2 else corrupt(text, rng)))

    sample_path = data_file('sample.csv', a.sample, a.data_dir)
    if os.path.exists(sample_path):
        s = pd.read_csv(sample_path)
        for i, r in s.iterrows():
            for k in range(25):
                rows.append((f's_{i}', int(r.label), int(r.action), str(r.techniques), r.text if k < 2 else corrupt(r.text, rng)))

    df = pd.DataFrame(rows, columns=['i', 'rl', 'ra', 'rt', 'x'])
    df_ml = df.rename(columns={'x': 'text'})

    n = len(df)
    R = np.zeros(n, dtype=int)
    RA = np.zeros(n, dtype=int)
    TR = np.zeros((n, 6), dtype=int)
    P = np.zeros((n, 6), dtype=float)
    TM = np.zeros((n, 6), dtype=float)
    AM = np.zeros((n, 6), dtype=float)
    C_all = [''] * n

    gkf = GroupKFold(5)
    for tr_i, va_i in gkf.split(df, df.rl, df.i):
        fold_ml, _ = fit_heads(df_ml.iloc[tr_i], sp)
        Xva, Cva = feats_text(df.x.iloc[va_i], sp, fold_ml['cw'], fold_ml['cc'])
        P[va_i] = fold_ml['heads']['label'].predict_proba(Xva)
        AM[va_i] = fold_ml['heads']['action'].predict_proba(Xva)
        for k in range(1, 7):
            TM[va_i, k - 1] = fold_ml['heads'][f'T{k}'].predict_proba(Xva)[:, 1]
        for local_j, idx_row in enumerate(va_i):
            c = Cva[local_j]
            C_all[idx_row] = c
            l, f = decide(c)
            techs, act = techniques_action(l, f, c)
            R[idx_row] = l
            RA[idx_row] = act
            for k in range(1, 7):
                TR[idx_row, k - 1] = int(f'T{k}' in techs)

    mlp = P.argmax(1)
    mx = P.max(1)
    sw = ((R == 0) | (R == 5)) & (mlp >= 1) & (mlp <= 4) & (mx >= 0.9)
    L = R.copy()
    L[sw] = mlp[sw]
    y = df.rl.values
    print('OOF final F_A(label macroF1) %.4f acc %.4f' % (f1_score(y, L, average='macro'), (L == y).mean()))

    TY = np.array([[f'T{k}' in tset(t) for k in range(1, 7)] for t in df.rt])
    print('OOF tech jaccard rules %.3f ml %.3f | F_B macroF1 rules %.4f ml %.4f' % (
        jac(TY, TR), jac(TY, TM > 0.5),
        f1_score(TY, TR, average='macro', zero_division=0),
        f1_score(TY, (TM > 0.5).astype(int), average='macro', zero_division=0),
    ))
    print('OOF action acc rules %.3f ml %.3f | F_C macroF1 rules %.4f ml %.4f' % (
        (RA == df.ra).mean(), (AM.argmax(1) == df.ra).mean(),
        f1_score(df.ra, RA, average='macro'), f1_score(df.ra, AM.argmax(1), average='macro'),
    ))

    OV = np.array([oov(c, sp.Vset) for c in C_all])
    agree = (R == mlp).astype(float)
    pf = P[np.arange(n), L]
    conv = np.array(['¶' in c for c in C_all], float)
    is_def = (R == 0).astype(float)
    corr = (L == y).astype(int)

    feat_names = ['agree', 'pf', 'mx', 'conv', 'sw', 'oov', 'is_def']
    feat = np.column_stack([agree, pf, mx, conv, sw.astype(float), OV, is_def])

    heur_p = heuristic_conf(agree.astype(bool), pf, sw, OV, conv)
    pred = np.zeros(n)
    for tr_i, va_i in gkf.split(feat, corr, df.i):
        m = LogisticRegression(C=3, max_iter=1000).fit(feat[tr_i], corr[tr_i])
        pred[va_i] = m.predict_proba(feat[va_i])[:, 1]

    print('Brier const-%.3f: %.4f | heuristic: %.4f | ml-prob: %.4f | calibrated OOF CV: %.4f' % (
        corr.mean(),
        brier_score_loss(corr, np.full(n, corr.mean())),
        brier_score_loss(corr, heur_p),
        brier_score_loss(corr, pf),
        brier_score_loss(corr, pred),
    ))

    m = LogisticRegression(C=3, max_iter=1000).fit(feat, corr)
    calib = {
        'features': feat_names,
        'coef': m.coef_[0].tolist(),
        'intercept': float(m.intercept_[0]),
        'cv_brier': float(brier_score_loss(corr, pred)),
        'heuristic_brier': float(brier_score_loss(corr, heur_p)),
    }
    pickle.dump(calib, open(model_file('calibrator.pkl', a.models_dir), 'wb'))
    print('saved calibrator.pkl | coef:', dict(zip(feat_names, np.round(m.coef_[0], 3))), 'intercept:', round(float(m.intercept_[0]), 3))

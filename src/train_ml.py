"""Train sparse TF-IDF + SGD heads strictly on sample.csv + authored examples + corrupt.py augmentations.
Zero test.csv usage (compliant with competition rule 5 prohibiting pseudo-labeling/domain adaptation on test.csv)."""
import sys, os, time, pickle, re, random, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, scipy.sparse as sp_
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import f1_score
from pipeline import clean_text, URL_RE, PHONE_RE
from norm import normalize, base
from corrupt import corrupt
from gen_data import generate
from heldout_eval import HELDOUT
from paths import DATA_DIR, MODELS_DIR, data_file, model_file


def light(x):
    n = base(x).lower()
    n = URL_RE.sub(' url ', n)
    n = PHONE_RE.sub(' phnum ', n)
    n = normalize(n)
    return re.sub(r'\d', '0', n).replace('|||', ' ¶ ')


def feats_text(texts, sp, cw, cc, fit=False):
    C = [clean_text(x, sp) for x in texts]
    L = [light(x) for x in texts]
    if fit:
        return sp_.hstack([cw.fit_transform(C), cc.fit_transform(L)]).tocsr(), C
    return sp_.hstack([cw.transform(C), cc.transform(L)]).tocsr(), C


def mk():
    return SGDClassifier(loss='log_loss', alpha=1e-5, max_iter=30, tol=None, random_state=0, n_jobs=2)


def build_training_df(sample_path, seed=1, n_aug=30):
    rng = random.Random(seed)
    rows = []
    for idx, (_tag, text, lab, tech, act) in enumerate(HELDOUT):
        for k in range(n_aug):
            rows.append((f'ho_{idx}', text if k < 2 else corrupt(text, rng), lab, act, tech))
    if os.path.exists(sample_path):
        s = pd.read_csv(sample_path)
        for i, r in s.iterrows():
            for k in range(n_aug):
                rows.append((f's_{i}', r.text if k < 2 else corrupt(r.text, rng), int(r.label), int(r.action), str(r.techniques)))
    for gi, (g_text, g_lab, g_tech, g_act) in enumerate(generate(seed=2026)):
        rows.append((f'g_{gi}', g_text, g_lab, g_act, g_tech))
        for _ in range(2):
            rows.append((f'g_{gi}', corrupt(g_text, rng), g_lab, g_act, g_tech))
    return pd.DataFrame(rows, columns=['grp', 'text', 'rl', 'ra', 'rt'])


def fit_heads(D, sp):
    cw = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=300000, sublinear_tf=True, token_pattern=r'\S+')
    cc = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), min_df=3, max_features=400000, sublinear_tf=True)
    Xtr, _ = feats_text(D.text, sp, cw, cc, fit=True)
    heads = {'label': mk().fit(Xtr, D.rl), 'action': mk().fit(Xtr, D.ra)}
    for k in range(1, 7):
        heads[f'T{k}'] = mk().fit(Xtr, D.rt.str.contains(f'T{k}').astype(int))
    return dict(cw=cw, cc=cc, heads=heads), Xtr


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', nargs='?', default='final')
    ap.add_argument('--final', action='store_true')
    ap.add_argument('--data-dir', default=DATA_DIR)
    ap.add_argument('--sample', default=None)
    ap.add_argument('--models-dir', default=MODELS_DIR)
    a = ap.parse_args()

    t0 = time.time()
    sp = pickle.load(open(model_file('speller.pkl', a.models_dir), 'rb'))
    sample_path = data_file('sample.csv', a.sample, a.data_dir)
    D = build_training_df(sample_path, seed=1, n_aug=30)

    # Leak-free GroupKFold check (saves first-fold model as ml.pkl for calibration/robustness eval)
    gkf = GroupKFold(5)
    tr_idx, va_idx = next(gkf.split(D, D.rl, D.grp))
    ml_cv, _ = fit_heads(D.iloc[tr_idx], sp)
    Xva, _ = feats_text(D.iloc[va_idx].text, sp, ml_cv['cw'], ml_cv['cc'])
    pl = ml_cv['heads']['label'].predict(Xva)
    pa = ml_cv['heads']['action'].predict(Xva)
    print('GroupKFold(fold0) ML macroF1 %.4f acc %.4f action macroF1 %.4f' % (
        f1_score(D.iloc[va_idx].rl, pl, average='macro'),
        (pl == D.iloc[va_idx].rl).mean(),
        f1_score(D.iloc[va_idx].ra, pa, average='macro'),
    ), flush=True)
    pickle.dump(ml_cv, open(model_file('ml.pkl', a.models_dir), 'wb'))

    if a.final or a.mode == 'final':
        ml_final, Xtr = fit_heads(D, sp)
        pickle.dump(ml_final, open(model_file('ml_final.pkl', a.models_dir), 'wb'))
        print('saved ml_final.pkl', Xtr.shape, round(time.time() - t0, 2), 's')

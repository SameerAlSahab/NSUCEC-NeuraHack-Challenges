"""Generate submission.csv: rules (intent-aware specialists) + sparse ML (word+char TF-IDF) + calibrated confidence."""
import sys, os, time, pickle, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, scipy.sparse as sp_
from multiprocessing import Pool
from pipeline import clean_text
from decide import decide, techniques_action
from train_ml import light
from paths import DATA_DIR, MODELS_DIR, SUBMISSION_PATH, data_file, model_file

_sp = None
_VS = None


def _vset(models_dir=MODELS_DIR):
    global _VS
    if _VS is None:
        _VS = pickle.load(open(model_file('speller.pkl', models_dir), 'rb')).Vset
    return _VS


def _init(sp_path):
    global _sp
    _sp = pickle.load(open(sp_path, 'rb'))


def _work(x):
    c = clean_text(x, _sp)
    l, f = decide(c)
    a, b = techniques_action(l, f, c)
    return c, light(x), l, '|'.join(a) or 'NONE', b


def confidence(agree, pf, switched, oov, conv, calib=None, mx=None, is_def=None):
    if calib is not None:
        feat_map = {
            'agree': np.asarray(agree, float),
            'pf': np.asarray(pf, float),
            'mx': np.asarray(pf if mx is None else mx, float),
            'conv': np.asarray(conv, float),
            'sw': np.asarray(switched, float),
            'oov': np.asarray(oov, float),
            'is_def': np.asarray(np.zeros_like(pf) if is_def is None else is_def, float),
        }
        X = np.column_stack([feat_map[k] for k in calib['features']])
        z = np.clip(calib['intercept'] + X @ np.asarray(calib['coef'], float), -30.0, 30.0)
        return np.clip(1.0 / (1.0 + np.exp(-z)), 0.05, 0.98)
    base = np.where(agree, 0.93 + 0.03 * (pf - 0.5) - 0.20 * oov - 0.02 * conv, 0.55 + 0.20 * pf - 0.10 * oov)
    base = np.where(switched, 0.55 + 0.20 * pf, base)
    return np.clip(base, 0.05, 0.96)


def oov_rate(c, vset):
    w = [x for x in c.split() if x[:1].isascii() and x[:1].isalpha()]
    return sum(x not in vset for x in w) / max(1, len(w))


def run(df, ml, nproc=2, chunk=50000, models_dir=MODELS_DIR, calib=None):
    outs, Rs, Ms = [], [], []
    for a in range(0, len(df), chunk):
        o, r, m = run_chunk(df.iloc[a:a + chunk], ml, nproc=nproc, models_dir=models_dir, calib=calib)
        outs.append(o); Rs.append(r); Ms.append(m)
    return pd.concat(outs, ignore_index=True), np.concatenate(Rs), np.concatenate(Ms)


def run_chunk(df, ml, nproc=2, models_dir=MODELS_DIR, calib=None):
    t0 = time.time()
    sp_path = model_file('speller.pkl', models_dir)
    with Pool(nproc, initializer=_init, initargs=(sp_path,)) as p:
        O = p.map(_work, df.text.tolist(), chunksize=4000)
    C = [o[0] for o in O]
    L = [o[1] for o in O]
    R = np.array([o[2] for o in O])
    RT = [o[3] for o in O]
    RA = np.array([o[4] for o in O])
    X = sp_.hstack([ml['cw'].transform(C), ml['cc'].transform(L)]).tocsr()
    P = ml['heads']['label'].predict_proba(X)
    mlp = P.argmax(1)
    mx = P.max(1)
    sw = ((R == 0) | (R == 5)) & (mlp >= 1) & (mlp <= 4) & (mx >= 0.9)
    lab = R.copy()
    lab[sw] = mlp[sw]
    agree = R == mlp
    pf = P[np.arange(len(lab)), lab]
    vset = _vset(models_dir)
    oov = np.array([oov_rate(c, vset) for c in C])
    conv = np.array(['¶' in c for c in C], float)
    is_def = (R == 0).astype(float)
    conf = confidence(agree, pf, sw, oov, conv, calib=calib, mx=mx, is_def=is_def)
    tech = list(RT)
    act = RA.copy()
    if sw.any():  # label switched by ML fallback: derive techniques/action from ML heads, then enforce consistency
        idx = np.where(sw)[0]
        am = ml['heads']['action'].predict(X[idx])
        for j, i in enumerate(idx):
            ts = [f'T{k}' for k in range(1, 7) if ml['heads'][f'T{k}'].predict_proba(X[i])[0, 1] > 0.5]
            tech[i] = '|'.join(ts) or 'NONE'
            act[i] = am[j]
    for i in range(len(lab)):  # consistency: legit/promo => NONE/0
        if lab[i] in (0, 5):
            tech[i] = 'NONE'
            act[i] = 0
    out = pd.DataFrame({'id': df.id.values, 'label': lab, 'techniques': tech, 'action': act, 'confidence': np.round(conf, 4)})
    dt = max(1e-6, time.time() - t0)
    print('processed', len(df), 'rows in %.1fs (%.0f rows/s)' % (dt, len(df) / dt),
          'switched', int(sw.sum()), 'agree %.3f' % agree.mean(), flush=True)
    return out, R, mlp


def validate(sub, ids):
    assert list(sub.columns) == ['id', 'label', 'techniques', 'action', 'confidence']
    assert len(sub) == len(ids) and (sub.id.values == np.asarray(ids)).all() and sub.id.is_unique
    assert sub.label.isin(range(6)).all() and sub.action.isin(range(6)).all()
    assert sub.confidence.between(0, 1).all() and sub.notna().all().all()
    for t in sub.techniques:
        assert t == 'NONE' or all(x in {'T1', 'T2', 'T3', 'T4', 'T5', 'T6'} for x in t.split('|'))
    print('submission valid:', len(sub), 'rows')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default=DATA_DIR)
    ap.add_argument('--test', default=None)
    ap.add_argument('--out', default=SUBMISSION_PATH)
    ap.add_argument('--models-dir', default=MODELS_DIR)
    ap.add_argument('--model', default='ml_final.pkl')
    ap.add_argument('--calibrator', default='calibrator.pkl')
    ap.add_argument('--nproc', type=int, default=2)
    ap.add_argument('--chunk', type=int, default=50000)
    a = ap.parse_args()

    test_path = data_file('test.csv', a.test, a.data_dir)
    df = pd.read_csv(test_path)
    ml = pickle.load(open(model_file(a.model, a.models_dir), 'rb'))
    cal_path = model_file(a.calibrator, a.models_dir)
    calib = pickle.load(open(cal_path, 'rb')) if os.path.exists(cal_path) else None
    sub, R, mlp = run(df, ml, nproc=a.nproc, chunk=a.chunk, models_dir=a.models_dir, calib=calib)
    validate(sub, df.id.values)
    sub.to_csv(a.out, index=False)
    print('wrote', a.out, '(calibrator:' + ('fitted' if calib else 'heuristic') + ')')
    print(sub.label.value_counts(normalize=True).sort_index().round(3).to_dict(), 'mean conf %.3f' % sub.confidence.mean())
    pd.DataFrame({'id': df.id, 'text': df.text, 'R': R, 'ML': mlp}).to_pickle(model_file('pred_debug.pkl', a.models_dir))

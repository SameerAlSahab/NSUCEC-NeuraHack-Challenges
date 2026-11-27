import sys, os, pickle, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
from sklearn.metrics import f1_score
from pipeline import clean_text
from decide import decide, techniques_action
from paths import DATA_DIR, MODELS_DIR, data_file, model_file


def jac(a, b):
    A = set(a.split('|')) - {'NONE'}
    B = set(b.split('|')) - {'NONE'}
    return 1 if not A and not B else len(A & B) / len(A | B)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default=DATA_DIR)
    ap.add_argument('--sample', default=None)
    ap.add_argument('--models-dir', default=MODELS_DIR)
    a = ap.parse_args()

    sp = pickle.load(open(model_file('speller.pkl', a.models_dir), 'rb'))
    s = pd.read_csv(data_file('sample.csv', a.sample, a.data_dir))
    P = []
    for _, r in s.iterrows():
        c = clean_text(r.text, sp)
        l, f = decide(c)
        tech, act = techniques_action(l, f, c)
        P.append((l, '|'.join(tech) or 'NONE', act))
        if l != r.label:
            print('LABEL', r.label, l, '|', c[:150])
    pl = [p[0] for p in P]
    print('macroF1', f1_score(s.label, pl, average='macro'), 'acc', np.mean(s.label == pl),
          'action', np.mean(s.action == [p[2] for p in P]))
    print('tech jac', np.mean([jac(t, p[1]) for t, p in zip(s.techniques, P)]))

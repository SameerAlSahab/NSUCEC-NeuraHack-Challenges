import sys, os, pickle, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from multiprocessing import Pool
from pipeline import clean_text
from decide import decide, techniques_action
from paths import MODELS_DIR, model_file

_sp = None


def _init(sp_path):
    global _sp
    _sp = pickle.load(open(sp_path, 'rb'))


def work(x):
    c = clean_text(x, _sp)
    l, f = decide(c)
    a, b = techniques_action(l, f, c)
    return c, l, '|'.join(a) or 'NONE', b


def sk(x):
    x = re.sub(r'\b(?:bkash|nagad|upay|mcash|surecash|tap|rocket|ok ?wallet|pathao ?pay)\b', 'MFS', x)
    x = re.sub(r'hxxps?[^¶]*?(?=\s[a-z¶]|$)', 'URL', x)
    x = re.sub(r'\d+', 'N', x)
    x = re.sub(r'(?:N\s*[,\.]\s*)+N', 'N', x)
    x = re.sub(r'(?:\bx+\b\s*)+', 'X ', x)
    return x


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--models-dir', default=MODELS_DIR)
    ap.add_argument('--nproc', type=int, default=2)
    a = ap.parse_args()

    sp_path = model_file('speller.pkl', a.models_dir)
    t = pd.read_pickle(model_file('test_norm.pkl', a.models_dir))[['id', 'text']]
    with Pool(a.nproc, initializer=_init, initargs=(sp_path,)) as p:
        O = p.map(work, t.text, chunksize=5000)
    t['c'] = [o[0] for o in O]
    t['rl'] = [o[1] for o in O]
    t['rt'] = [o[2] for o in O]
    t['ra'] = [o[3] for o in O]
    t['sk'] = [sk(x) for x in t.c]
    t.to_pickle(model_file('rules_out.pkl', a.models_dir))
    print(t.rl.value_counts(normalize=True).sort_index())

"""Fit Speller vocabulary strictly on training data (sample.csv + authored heldout + clean augmentations).
Never reads test.csv (compliant with competition rules banning test-text training/domain adaptation)."""
import sys, os, re, pickle, random, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from norm import normalize
from spell import Speller, TOKRE
from corrupt import corrupt
from heldout_eval import HELDOUT
from paths import DATA_DIR, MODELS_DIR, data_file, model_file

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default=DATA_DIR)
    ap.add_argument('--sample', default=None)
    ap.add_argument('--models-dir', default=MODELS_DIR)
    a = ap.parse_args()

    os.makedirs(a.models_dir, exist_ok=True)
    sample_path = data_file('sample.csv', a.sample, a.data_dir)

    clean_texts = [x[1] for x in HELDOUT]
    if os.path.exists(sample_path):
        s = pd.read_csv(sample_path)
        clean_texts += list(s.text)

    pre = lambda x: ' '.join(TOKRE.findall(re.sub(r'(?<=[a-zA-Z])-(?=[a-zA-Z])', ' ', normalize(x))))
    rng = random.Random(42)
    aug_texts = []
    for _ in range(8):
        for txt in clean_texts:
            aug_texts.append(corrupt(txt, rng))

    # Build clean vocab from clean training texts (repeated 5x so clean tokens exceed min_freq=5)
    # while corrupted variants appear mostly <5 times and get repaired into sp.map.
    sp = Speller(min_freq=5, rare_below=5).fit([pre(x) for x in clean_texts] * 5 + [pre(x) for x in aug_texts])
    pickle.dump(sp, open(model_file('speller.pkl', a.models_dir), 'wb'))
    print('speller vocab', len(sp.V), 'Vset', len(sp.Vset), 'map', len(sp.map), '(source: training data only)')

# ScamShield BD — Team BODMAS-EWU

**NSUCEC NeuraHack 2026 Preliminary Round**

## Team & Approach Summary
- **Team Name**: `BODMAS-EWU`
- **Approach**: Multilingual (English, Bangla, Banglish) intent-aware rule system on normalized and spell-repaired text, paired with sparse word+char TF-IDF (`SGDClassifier`) fallback trained strictly on labeled training data (`sample.csv` + competition-compliant synthetic examples + `corrupt.py` adversarial augmentations) and GroupKFold-calibrated logistic confidence.
- **Zero Test Leakage**: `test.csv` is used strictly for inference (`predict.py` / final inference cell in `notebook.ipynb`) and is never used for vocabulary fitting, pseudo-labeling, self-training, or domain adaptation.

## Declarations (Sections 6 & 8)
- **External Datasets**: None.
- **Pretrained Models / Embeddings**: None.
- **Hosted LLMs / External APIs**: None (zero API calls; `.env` is intentionally empty).
- **Required Libraries & Versions** (`requirements.txt`):
  - `numpy`
  - `pandas`
  - `scipy`
  - `scikit-learn==1.9.1`
  - `rapidfuzz>=3.0` (with built-in pure-Python Damerau-Levenshtein fallback)
- **Random Seeds**:
  - `Speller` augmentation seed: `42`
  - Training augmentation seed (`train_ml.py`): `1`
  - Calibration / robustness evaluation seeds: `0`, `7`, `42`
  - `SGDClassifier` `random_state`: `0`

## Validation Strategy & Methodology
1. **Normalization (`src/norm.py`)**: NFKC normalization, zero-width removal, emoji stripping, Cyrillic/Greek lookalike mapping, Bangla digit folding, repeated-character collapsing, noise-token filtering, and email/unit-safe leet repair.
2. **Token & Short-Word Repair (`src/spell.py`, `src/pipeline.py`)**: URL/phone masking, safe short-word typo dictionary (`SHORT_MAP`: `pn->pin`, `snd->send`, `fe->fee`, etc. with context-safe handling of `opt` and `cv`), Banglish suffix splitting, and corpus-driven Damerau-Levenshtein repair + segmentation fit strictly on training data.
3. **Intent-Aware Rules (`src/rules.py`, `src/decide.py`)**: Clause-level credential request detection with negation handling, KYC/account-suspension URL phishing detection, mistaken-transfer detection, prize/lottery, job/visa/investment, parcel/customs vs genuine delivery separation, scam warning/group-chat suppression, and priority-ordered label, `T1`–`T6` technique, and `0`–`5` action prediction.
4. **Sparse ML Fallback & Calibration (`src/train_ml.py`, `src/calib_eval.py`, `src/predict.py`)**: Word (1–2) + char_wb (2–5) TF-IDF with `SGDClassifier(loss='log_loss')` trained on `sample.csv` + authored examples + `corrupt.py` augmentations, evaluated with `GroupKFold(5)` grouped by source message ID to prevent leakage across augmented variants, and calibrated via `LogisticRegression(C=3)` for Brier score optimization.

## v2 changes
- Added a generalised marketing-spam rule (`promo_wide` in `src/rules.py`, used in `src/decide.py`) with guards for transactional, personal-chat, notice and risk signals; recovers promo spam outside the earlier closed phrase list.
- Added a task-scam rule (`complete N tasks`, task + commission/refund) to the job/investment detector.
- Checked on `sample.csv` (rules only: macro-F1 0.934 -> 1.000), on the 160-row clean held-out set (1.000, no regression) and on the corrupted benchmark (0.961 -> 0.963). The sample was visible while writing the rules, so the sample figure is optimistic. No test.csv data was used.

- Inference (`sw` in the final cell): when the rules say legitimate but the TF-IDF model predicts promotional spam with probability >= 0.9, the model's label is used. This is a model prediction; no test text is used for training and no test predictions are edited or pasted.

- Extra training data: `src/gen_data.py` (also embedded in `notebook.ipynb`, section 3b) is a team-authored, seeded (2026) compositional generator of labelled English/Banglish/Bangla examples (about 10.6k base messages, each with 2 corrupted copies). No external data, models or APIs; no test text is read.

## How to Run
### Option A: Reproducible Notebook (Recommended for Verification)
1. Place competition files at `./data/sample.csv` and `./data/test.csv`.
2. Install dependencies: `pip install -r requirements.txt`
3. Open and run `notebook.ipynb` top-to-bottom (`Run All`). It writes `./submission.csv` with schema `id,label,techniques,action,confidence`.

### Option B: CLI Scripts
```bash
SCAMSHIELD_DATA_DIR=./data bash run_train.sh
SCAMSHIELD_DATA_DIR=./data bash run_predict.sh
```
For standalone stdlib-only held-out evaluation on the 160-row clean and 1,600-row corrupted benchmark:
```bash
python3 -I src/heldout_eval.py
```

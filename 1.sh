set -e
cd ~/Desktop/NSUCEC-NeuraHack-Challenges

# 1) environment
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt jupyter nbconvert ipykernel
python -m ipykernel install --sys-prefix --name python3 >/dev/null

# 2) inputs present?
[ -f data/sample.csv ] && [ -f data/test.csv ] || { echo "MISSING data/sample.csv or data/test.csv"; exit 1; }
python - <<'E'
import pandas as pd
n=len(pd.read_csv('data/test.csv')); print('test rows:',n)
assert n>400000, 'data/test.csv is not the full test set'
E

# 3) keep the previous file for comparison, then run the notebook (5-10 min)
cp submission.csv ~/Desktop/submission_v3_scripts.csv
jupyter nbconvert --to notebook --execute notebook.ipynb \
  --output notebook_run.ipynb --ExecutePreprocessor.timeout=-1 \
  --ExecutePreprocessor.kernel_name=python3

# 4) validate the new submission.csv
python - <<'E'
import pandas as pd
a=pd.read_csv('submission.csv'); b=pd.read_csv('/home/sameeralsahab/Desktop/submission_v3_scripts.csv')
t=pd.read_csv('data/test.csv')
assert list(a.columns)==['id','label','techniques','action','confidence']
assert len(a)==len(t) and (a.id.values==t.id.values).all() and a.notna().all().all()
assert a.label.isin(range(6)).all() and a.action.isin(range(6)).all() and a.confidence.between(0,1).all()
ag=(a.label==b.label).mean()
print('rows',len(a),'| label agreement with v3: %.4f'%ag,'| mean conf %.3f'%a.confidence.mean())
print(a.label.value_counts(normalize=True).sort_index().round(3).to_dict())
assert ag>0.99, 'notebook output differs a lot from v3: stop and send me this output'
E

# 5) build the 4-item final zip
cd ~/Desktop && rm -rf pkg && mkdir pkg
cp NSUCEC-NeuraHack-Challenges/{submission.csv,notebook.ipynb,README.md} pkg/
touch pkg/.env
python - <<'E'
import zipfile,os
os.chdir(os.path.expanduser('~/Desktop/pkg'))
out='../NeuraHack_Preli_BODMAS-EWU.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for f in ['submission.csv','notebook.ipynb','README.md','.env']: z.write(f)
print(zipfile.ZipFile(out).namelist())
E
ls -la ~/Desktop/NeuraHack_Preli_BODMAS-EWU.zip
echo "DONE: upload ~/Desktop/NeuraHack_Preli_BODMAS-EWU.zip to Kaggle"

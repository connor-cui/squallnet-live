"""Writes notebooks/experiments_colab.ipynb (run from the repo root).
AI-assisted (Claude), 2026-12-06, see ai_log.md."""
import json

MD0 = r"""# SquallNet-Live experiments on Google Colab (development winters only)
AI-assisted (Claude), 2026-12-06, see ai_log.md. Runs the long commands of `docs/experiments/run_sheet.md` (spline hazard, synthetic truth, cross-fitted offset, region transfer) where the laptop is too slow. **You run it**: under the project's rules every reported number comes from your run.

Nothing here touches the frozen model, the frozen label or the 2025-26 holdout: the bundle holds only development-winter files, and every command refuses holdout and live winters.

**Steps**
1. On the laptop: commit, then `python -m squallnet.cli exp-bundle` (writes `D:\claude\scratch\squallnet_exp.zip`). Upload that zip to **My Drive** (top level). Don't unzip it.
2. Register what you will compare in `results/challengers/protocol.md` **before** running (your section).
3. Open this notebook in Colab (File > Upload notebook), Runtime > Run all, allow Drive access.
4. If Colab stops, Runtime > Run all again: finished tasks are skipped, and finished folds and seeds come from the cache on Drive.
5. When the last cell says `left: 0`, download `My Drive/squallnet_exp_out/` and copy `results/` into the project's `results/challengers/` and `cache/` into `D:\claude\scratch\challenger_cache\`. Then record the commands (the `log` folder has them) in `notebook.md`.
"""

CELL1 = r'''# --- settings: one command per task (edit, then Run all) ---------------------------
TASKS = [
    "challenger-compare --names spline_ssp,spline_flat,v1@3 --extended none --seeds 0,1,2 --tag spline_s3",
    "synth-truth --models v1,spline_ssp,spline_flat,lgbm_tuned --mults 1,3,10",
    "challenger-compare --names hyb_offset_v1 --extended none --seeds 0,1,2 --tag hyb_offset_v1_s3",
    "transfer-region --names spline_ssp,lgbm_tuned --tag region_raw_s0",
    "transfer-region --names spline_ssp,lgbm_tuned --rescale station_z --tag region_z_s0",
]
from google.colab import drive
drive.mount('/content/drive')
import json, os, pathlib, shutil, subprocess, sys, time, zipfile
MYDRIVE = pathlib.Path('/content/drive/MyDrive')
BUNDLE = MYDRIVE / 'squallnet_exp.zip'
OUT = MYDRIVE / 'squallnet_exp_out'
PROJECT = pathlib.Path('/content/squallnet-live')
assert BUNDLE.exists(), 'Upload squallnet_exp.zip to My Drive first'
if not PROJECT.exists():
    with zipfile.ZipFile(BUNDLE) as z:
        z.extractall('/content')
for d in ('results', 'cache', 'log', 'done'):
    (OUT / d).mkdir(parents=True, exist_ok=True)
pkgs = [l.strip() for l in open(PROJECT / 'requirements.txt') if l.split('==')[0].strip().lower() in
        ('lightgbm', 'pandas', 'pyarrow', 'scipy', 'scikit-learn', 'numpy')]
subprocess.run([sys.executable, '-m', 'pip', '-q', 'install', *pkgs], check=True)
print(open(PROJECT / 'BUNDLE_VERSION.json').read())
'''

CELL2 = r'''# --- run every task not yet done; results and cache live on Drive -------------------
env = dict(os.environ, PYTHONPATH=str(PROJECT / 'src'), SQUALLNET_CACHE=str(OUT / 'cache'))
(PROJECT / 'results' / 'challengers').mkdir(parents=True, exist_ok=True)
(PROJECT / 'results' / 'tables').mkdir(parents=True, exist_ok=True)
for i, t in enumerate(TASKS):
    mark = OUT / 'done' / f'task_{i:02d}.json'
    if mark.exists():
        print('done already:', t); continue
    t0 = time.time()
    log = OUT / 'log' / f'task_{i:02d}.log'
    with open(log, 'w') as f:
        f.write('python -m squallnet.cli ' + t + '\n'); f.flush()
        r = subprocess.run([sys.executable, '-m', 'squallnet.cli', *t.split()], cwd=PROJECT, env=env,
                           stdout=f, stderr=subprocess.STDOUT)
    for p in (PROJECT / 'results').rglob('*.json'):
        shutil.copy2(p, OUT / 'results' / p.name)
    for p in (PROJECT / 'results').rglob('*.csv'):
        shutil.copy2(p, OUT / 'results' / p.name)
    if r.returncode == 0:
        mark.write_text(json.dumps({'task': t, 'minutes': round((time.time() - t0) / 60, 1)}))
        print(f'finished in {(time.time() - t0) / 60:.0f} min:', t)
    else:
        print('FAILED (see log; finished folds are cached, so Run all resumes):', t)
        print(open(log).read()[-3000:])
        break
print('left:', sum(not (OUT / 'done' / f'task_{i:02d}.json').exists() for i in range(len(TASKS))))
'''


def cell(src, kind="code"):
    c = {"cell_type": kind, "metadata": {}, "source": src.splitlines(keepends=True)}
    if kind == "code":
        c.update(execution_count=None, outputs=[])
    return c


nb = {"cells": [cell(MD0, "markdown"), cell(CELL1), cell(CELL2)],
      "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
with open("notebooks/experiments_colab.ipynb", "w", encoding="utf-8", newline="\n") as f:
    json.dump(nb, f, indent=1)
print("wrote notebooks/experiments_colab.ipynb")

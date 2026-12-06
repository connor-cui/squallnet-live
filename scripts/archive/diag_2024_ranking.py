# Exploratory diagnostic (not a gate result): ranking vs threshold on 2024-25,
# which is a model-selection winter after G2 attempt 2. Never reads 2025-26.
import sys, json
sys.path.insert(0, "D:/Connor's_Drive/squallnet-live/src")
import numpy as np, pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from squallnet import config
from squallnet.pipeline import features_path, load_bundle, score_frame
from squallnet.evaluate import methods, _sweep, best_csi_threshold, contingency, day_bootstrap, ci

def oracle_csi(s, y, w):
    t, a, b, P = _sweep(s, y, w)
    den = P + b
    c = np.divide(a, den, out=np.zeros_like(a), where=den > 0)
    i = int(np.argmax(c)); return float(c[i]), float(a[i]), float(b[i])

out = {}
for tag, md in [("v1", "models/v1_20261130T105204"), ("C3", "models/v1_20261130T200903")]:
    m, g, cals = load_bundle(config.ROOT / md if hasattr(config, "ROOT") else md)
    for w in (2023, 2024):
        d = score_frame(pd.read_parquet(features_path(w)), m, g, cals)
        for h in (60, 180):
            meths = methods(horizon=h)
            common = d.dropna(subset=[c for k, c in meths.items()])
            y = common[f"y_{h}"].astype(int).to_numpy(); wt = common["weight"].to_numpy()
            for k, c in meths.items():
                if tag == "C3" and k not in ("model",):  # baselines/gbm same-ish; report once from v1
                    if not (k == "lightgbm"): continue
                s = common[c].to_numpy(float)
                key = f"{tag}|{w}|{h}|{k}"
                oc, oa, ob = oracle_csi(s, y, wt)
                out[key] = dict(ap=float(average_precision_score(y, s, sample_weight=wt)),
                                auc=float(roc_auc_score(y, s, sample_weight=wt)),
                                oracle_csi=oc, oracle_hits=oa, oracle_fa=ob, pos=float(wt[y == 1].sum()))
for k, v in out.items():
    print(f"{k:32s} AP {v['ap']:.4f}  AUC {v['auc']:.3f}  oracleCSI {v['oracle_csi']:.3f} ({v['oracle_hits']:.0f}H/{v['oracle_fa']:.0f}FA)  pos {v['pos']:.0f}")
json.dump(out, open("D:/claude/scratch/diag_2024_ranking.json", "w"), indent=1)

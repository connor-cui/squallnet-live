# Exploratory (not a gate result). 2023 and 2024 only; 2025-26 never read.
import sys
sys.path.insert(0, "D:/Connor's_Drive/squallnet-live/src")
import numpy as np, pandas as pd
from sklearn.metrics import average_precision_score
from squallnet.pipeline import features_path, load_bundle, score_frame
from squallnet.evaluate import ap_table, methods, best_csi_threshold, contingency, day_bootstrap, ci, _sweep

m, g, cals = load_bundle("D:/Connor's_Drive/squallnet-live/models/v1_20261130T105204")
D = {}
for w in (2023, 2024):
    d = score_frame(pd.read_parquet(features_path(w)), m, g, cals)
    D[w] = d

def bias_thr(s, y, w, B):
    """threshold whose weighted alarm count = B x weighted event count"""
    t, a, b, P = _sweep(s, y, w)
    k = np.searchsorted(a + b, B * P)
    return float(t[min(k, len(t) - 1)])

for h in (60, 180):
    meths = methods(horizon=h); y = f"y_{h}"
    cols = list(meths.values())
    print(f"\n=== horizon {h} ===")
    # threshold transfer, both directions
    for src, dst in ((2023, 2024), (2024, 2023)):
        a = D[src].dropna(subset=cols); b = D[dst].dropna(subset=cols)
        for k in ("model", "ssp", "lightgbm"):
            c = meths[k]
            line = []
            for rule in ("maxcsi", "B1", "B3", "B10"):
                thr = best_csi_threshold(a[c], a[y], a["weight"]) if rule == "maxcsi" else bias_thr(a[c].to_numpy(float), a[y].to_numpy(bool), a["weight"].to_numpy(float), float(rule[1:]))
                ct = contingency(b[c], b[y], b["weight"], thr)
                line.append(f"{rule}: {ct['hits']:.0f}H/{ct['false_alarms']:.0f}FA csi {ct['csi']:.3f}")
            print(f"{src}->{dst} {k:9s} " + " | ".join(line), flush=True)
    e = D[2024].dropna(subset=cols)
    r = ap_table(e, meths, y, n_boot=300, seed=0)
    for k, v in r["methods"].items():
        print(f"2024 h{h} {k:13s} AP {v['ap']:.4f} {tuple(round(x,4) for x in v['ap_ci95'])}  diff CI {tuple(round(x,4) for x in v.get('model_minus_this_ci95', (0,0)))} beats {v.get('model_beats_with_ci')}", flush=True)
    print('event rate', r['event_rate'], flush=True)

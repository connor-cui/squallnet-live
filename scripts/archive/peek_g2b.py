import json
r = json.load(open("D:/Connor's_Drive/squallnet-live/results/tables/g2_attempt2.json"))
print("G2_pass_skill:", r["G2_pass_skill"], "| model sha", r["model_sha256"][:16])
for k, m in r["methods"].items():
    d = m.get("model_minus_this_ci95")
    print(f"{k:13s} H {m['hits']:.0f} FA {m['false_alarms']:.0f} M {m['misses']:.0f} CSI {m['csi']:.4f} CI {m['csi_ci95'][0]:.4f}-{m['csi_ci95'][1]:.4f}"
          + (f" | diff CI {d[0]:+.4f} to {d[1]:+.4f} beats {m['model_beats_with_ci']}" if d else ""))
p = r["probabilistic_60"]
for k in ("model", "lightgbm"):
    print(k, "brier", f"{p[k]['brier']:.3e}", "clim", f"{p[k]['brier_climatology']:.3e}", "BSS", f"{1-p[k]['brier']/p[k]['brier_climatology']:+.3f}")
print("DM model vs lgbm:", r["dm_brier_model_vs_lightgbm"])
hc = r["high_confidence_subset"]["methods"]
print("fast-fall subset:", {k: (round(v['hits']), round(v['false_alarms']), round(v['csi'], 4), v.get('model_beats_with_ci')) for k, v in hc.items()})
for k, v in r["lead_time"]["methods"].items():
    print("lead", k, v["detected"], "/", v["onsets"], "median", v["median_lead_min"])

# Made-up simulation: AP ceiling of an oracle scored against labels with 70% precision.
import numpy as np
rng = np.random.default_rng(0)
def ap(y, s):
    o = np.argsort(-s); y = y[o]; tp = np.cumsum(y); k = np.arange(1, len(y)+1)
    return (tp[y == 1] / k[y == 1]).sum() / y.sum()
def auc(y, s):
    from scipy.stats import rankdata
    r = rankdata(s); n1 = y.sum(); n0 = len(y)-n1
    return (r[y == 1].sum() - n1*(n1+1)/2) / (n1*n0)
N = 300_000; P = 2370  # labeled positives (~0.8% base rate, x10 the event count to reduce noise)
for prec in (0.7, 0.85, 1.0):
  for miss in (0.0, 0.3):            # missed true squalls as a fraction of true labeled
    for fp_mode in ("random", "lookalike"):
        nt = int(P*prec); nf = P-nt; nm = int(nt*miss)
        y = np.zeros(N, int); y[:P] = 1
        s = rng.random(N)             # negatives
        s[:nt] = 2 + rng.random(nt)   # true labeled squalls: oracle puts on top
        s[P:P+nm] = 2 + rng.random(nm)  # unlabeled true squalls: also on top
        if fp_mode == "lookalike":
            s[nt:P] = 0.95 + 0.05*rng.random(nf)  # false labels look like top-5% negatives
        print(f"prec={prec:.2f} miss={miss:.1f} fp={fp_mode:9s} AP={ap(y,s):.3f} AUC={auc(y,s):.3f}")

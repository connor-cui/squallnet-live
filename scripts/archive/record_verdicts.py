# Records blind hand-check verdicts given as arguments:  B001=squall:"note" ...
# Scratch helper (not project code). Verdicts go through handcheck.record_blind_verdict,
# which enforces id order and one verdict per id.
import sys
import pandas as pd
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
from squallnet import config, handcheck

blind = pd.read_csv(config.PROCESSED / "handcheck_blind.csv")
vp = config.PROCESSED / "handcheck_blind_verdicts.csv"
for arg in sys.argv[1:]:
    bid, rest = arg.split("=", 1)
    verdict, note = rest.split(":", 1)
    handcheck.record_blind_verdict(blind, vp, bid, verdict, note)
    print("recorded", bid, verdict)

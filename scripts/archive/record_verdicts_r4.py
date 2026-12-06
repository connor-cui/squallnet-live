# Records round-4 blind hand-check verdicts:  B001=squall:"note" ...
# Scratch helper (not project code); verdicts go through handcheck.record_blind_verdict,
# which enforces id order and one verdict per id.
import sys
import pandas as pd
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
from squallnet import handcheck

p = handcheck.round_paths(4)
blind = pd.read_csv(p["blind"])[["blind_id", "label_version"]]  # ids only; mapping not printed
for arg in sys.argv[1:]:
    bid, rest = arg.split("=", 1)
    verdict, note = rest.split(":", 1)
    handcheck.record_blind_verdict(blind, p["verdicts"], bid, verdict, note)
    print("recorded", bid, verdict)

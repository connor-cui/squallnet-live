import json
r = json.load(open("D:/Connor's_Drive/squallnet-live/results/tables/g2_attempt1.json"))
print(list(r.keys()))
for k, v in r.items():
    if k in ("methods",): continue
    s = json.dumps(v, default=str)
    print("==", k, s[:1500])

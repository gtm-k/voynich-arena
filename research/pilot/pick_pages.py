"""Seeded choice of pages for the vision test; writes enlarged halves and the truth file."""
import csv, json, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
import cv2, ivtff
root, out = sys.argv[1], sys.argv[2]
L = ivtff.read(root + "/data/transliteration/ZL3b-n.txt")
pages = {}
for l in L:
    pages.setdefault(l.page, []).append(l)
idx = {"f" + r["label"]: r for r in csv.DictReader(open(root + "/data/pages/index.csv", encoding="utf-8"))}
pool = {"H": [], "B": [], "S": []}
for p, ls in pages.items():
    i = ls[0].var.get("I")
    if p in idx and i in pool and all(l.kind[0] == "P" for l in ls) and 6 <= len(ls) <= 48 and p != "f1r":
        pool[i].append(p)
rng = random.Random(408)
pick = rng.sample(sorted(pool["H"]), 3) + rng.sample(sorted(pool["B"]), 1) + rng.sample(sorted(pool["S"]), 1)
os.makedirs(out, exist_ok=True)
truth = {}
for k, p in enumerate(pick):
    im = cv2.imread(root + "/data/pages/" + idx[p]["file"]); h = im.shape[0]
    for j, (a, b) in enumerate([(0, .54), (.46, 1)]):
        c = im[int(a * h):int(b * h)]
        cv2.imwrite("%s/P%d_%s.png" % (out, k + 1, "top" if j == 0 else "bottom"), cv2.resize(c, None, fx=1.8, fy=1.8, interpolation=cv2.INTER_CUBIC))
    truth["P%d" % (k + 1)] = {"folio": p, "lines": [" ".join(l.words()) for l in pages[p]]}
json.dump(truth, open(sys.argv[3], "w"), indent=1)
print({k: len(v) for k, v in pool.items()}, [(k, v["folio"], len(v["lines"])) for k, v in truth.items()])
print(len(L), "loci", len(pages), "pages", sum(len(l.words()) for l in L), "words")
from collections import Counter
print(Counter(l.kind[0] for l in L), Counter((ls[0].var.get("I"), ls[0].var.get("L"), ls[0].var.get("H")) for ls in pages.values()).most_common(40))

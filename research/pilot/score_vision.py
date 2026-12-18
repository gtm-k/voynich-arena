"""Score blind transcriptions against ZL by the rule in research/vision-decision-rule.md."""
import json, re, sys
truth = json.load(open(sys.argv[1]))


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def load(path):
    s = open(path, encoding="utf-8").read()
    return json.loads(s[s.index("{"):s.rindex("}") + 1])


def txt(lines):
    return re.sub(r"[^a-z?]", "", "".join(lines).lower())


def tl(p):
    L = truth[p]["lines"]
    return L[:12] if p in ("P4", "P5") else L


for name, path in [a.split("=", 1) for a in sys.argv[2:]]:
    o = load(path); tot = []; print("==", name)
    for p in sorted(truth):
        g = txt(o[p]["lines"]); c = {q: lev(g, txt(tl(q))) / len(txt(tl(q))) for q in truth}
        wg, wt = " ".join(o[p]["lines"]).split(), " ".join(tl(p)).split()
        tot.append(c[p])
        print(p, truth[p]["folio"], "lines %d/%d" % (len(o[p]["lines"]), len(tl(p))), "CER %.3f" % c[p],
              "WER %.3f" % (lev(wg, wt) / len(wt)), "best wrong-page %.3f" % min(v for q, v in c.items() if q != p))
    print("mean CER %.3f" % (sum(tot) / len(tot)))

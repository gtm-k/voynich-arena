"""Extract each folio image from the Beinecke PDF, named by its bookmark label."""
import csv, re, sys
import fitz
pdf, out = sys.argv[1], sys.argv[2]
d = fitz.open(pdf)
rows = []
for level, title, page in d.get_toc():
    if level < 2:
        continue
    p = d[page - 1]
    # Every page's resource dictionary lists all images, so take the one the content stream draws.
    names = {im[7]: im for im in p.get_images()}
    drawn = [names[n] for n in re.findall(r"/(\w+)\s+Do\b", p.read_contents().decode("latin1")) if n in names]
    if not drawn:
        rows.append([page, title, "", 0, 0]); continue
    best = max(drawn, key=lambda im: im[2] * im[3])
    img = d.extract_image(best[0])
    name = "%03d_%s.%s" % (page, re.sub(r"[^0-9A-Za-z]+", "-", title).strip("-"), img["ext"])
    open(out + "/" + name, "wb").write(img["image"])
    rows.append([page, title, name, img["width"], img["height"]])
with open(out + "/index.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["pdf_page", "label", "file", "w", "h"]); w.writerows(rows)
print(len(rows), "images;", sum(1 for r in rows if not r[2]), "missing")

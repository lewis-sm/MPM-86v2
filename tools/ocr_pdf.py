"""OCR a scanned PDF to a text file, one page marker per page. Usage: ocr_pdf.py in.pdf out.txt"""
import sys, io, warnings
warnings.filterwarnings("ignore")
import pymupdf
from rapidocr_onnxruntime import RapidOCR

src, dst = sys.argv[1], sys.argv[2]
ocr = RapidOCR()
doc = pymupdf.open(src)
with open(dst, "w", encoding="utf-8") as out:
    for i, page in enumerate(doc, 1):
        png = page.get_pixmap(dpi=200).tobytes("png")
        res, _ = ocr(png)
        lines = []
        if res:
            # sort by line (y bucket) then x
            items = sorted(res, key=lambda r: (round(r[0][0][1] / 12), r[0][0][0]))
            cur, y = [], None
            for box, text, _c in items:
                yb = round(box[0][1] / 12)
                if y is not None and yb != y:
                    lines.append(" ".join(cur)); cur = []
                y = yb; cur.append(text)
            if cur: lines.append(" ".join(cur))
        out.write(f"\n=== PAGE {i} ===\n" + "\n".join(lines) + "\n")
        out.flush()
        print(i, flush=True)

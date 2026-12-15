"""กลุ่มย่อยของหน้า funds/category: กลุ่มใหญ่ = AIMC, กลุ่มย่อย = ธีม (ถ้าเป็นกองธีม) ไม่งั้นแบ่งตามดัชนี

กฎอยู่ใน subgroup_rules.csv (ทีมแก้เองได้) อ่านจากบนลงล่าง กฎแรกที่ keywords ตรงชนะ
- aimc ว่าง = ธีม ใช้ได้ทุกหมวด (theme_group = กลุ่มธีมใหญ่) skip_aimc = หมวด AIMC ที่ไม่ใช้กฎนี้
- aimc มีค่า = ใช้กับหมวดนั้นเท่านั้น จับจากดัชนีและชื่อกอง keywords "." = ที่เหลือทั้งหมด
- ไม่ตรงกฎไหนเลย = "ทั่วไป" (หมวดที่มีกฎแต่กองไม่มีดัชนี = "ไม่มีดัชนี")
รันเดี่ยว: python subgroup.py  (ติดกลุ่มย่อยใหม่ให้ funds/category/data.json โดยไม่ต้องดึง SEC)
"""
import csv, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "..", "..", "funds", "category", "data.json")


def load_rules(path=os.path.join(HERE, "subgroup_rules.csv")):
    with open(path, encoding="utf-8-sig") as fp:
        rows = [r for r in csv.DictReader(fp) if (r.get("subgroup") or "").strip() and (r.get("keywords") or "").strip()]
    return [{"aimc": r["aimc"].strip(), "sg": r["subgroup"].strip(), "tg": (r.get("theme_group") or "").strip(),
             "rx": re.compile(r["keywords"].strip(), re.I),
             "skip": re.compile(r["skip_aimc"].strip(), re.I) if (r.get("skip_aimc") or "").strip() else None} for r in rows]


def index_text(f):
    return f["mi"] if "กองทุนหลัก" in f["t"] and f.get("mi") else (f.get("ref") or "")


def tag(funds, rules=None):
    rules = rules or load_rules()
    themes = [r for r in rules if not r["aimc"]]
    by_aimc = {}
    for r in rules:
        if r["aimc"]:
            by_aimc.setdefault(r["aimc"], []).append(r)
    for f in funds:
        idx = index_text(f)
        text = f"{idx} {f.get('mf') or ''} {f.get('en') or ''} {f.get('th') or ''}"
        hit = next((r for r in themes if r["rx"].search(text) and not (r["skip"] and r["skip"].search(f.get("aimc") or ""))), None)
        if hit:
            f["sg"], f["sk"], f["tg"] = hit["sg"], "ธีม", hit["tg"]
            continue
        f["tg"] = ""
        rs = by_aimc.get(f.get("aimc") or "")
        if rs and not idx.strip():
            f["sg"], f["sk"] = "ไม่มีดัชนี", ""
            continue
        if rs:
            r = next((r for r in rs if r["rx"].search(f"{idx} {f.get('en') or ''} {f.get('th') or ''}")), None)
            if r:
                f["sg"], f["sk"] = r["sg"], "ดัชนี"
                continue
        f["sg"], f["sk"] = "ทั่วไป", ""
    return funds


if __name__ == "__main__":
    J = json.load(open(WEB, encoding="utf-8"))
    tag(J["funds"])
    with open(WEB, "w", encoding="utf-8") as fp:
        json.dump(J, fp, ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print(Counter(f["sk"] for f in J["funds"]))

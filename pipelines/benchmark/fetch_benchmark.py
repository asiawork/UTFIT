"""ดัชนีชี้วัด (benchmark) ของทุกกองที่ยัง active จาก SEC Open API

กองที่อ้างอิงผลการดำเนินงานของกองทุนหลัก ใส่ชื่อกองทุนหลัก (feederfund_master_fund) ให้ด้วย
เขียน pipelines/benchmark/out/benchmarks.csv (เปิดใน Excel ได้) และ benchmarks.json
"""
import csv, json, os, re, sys, time
import requests

KEY = os.getenv("SEC_API_KEY") or sys.exit("ไม่พบ SEC_API_KEY")
H = {"Ocp-Apim-Subscription-Key": KEY}
BASE = "https://api.sec.or.th/v2/fund"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def get(url, params, tries=5):
    for i in range(tries):
        try:
            r = requests.get(url, headers=H, params=params, timeout=60)
        except requests.RequestException as e:
            print("  error", e); time.sleep(2 * (i + 1)); continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(float(r.headers.get("Retry-After") or 2 * (i + 1))); continue
        return r
    return r


def paged(path, params):
    items, cur, n = [], None, 0
    while True:
        p = dict(params, page_size="100")
        if cur:
            p["next_cursor"] = cur
        r = get(f"{BASE}/{path}", p)
        if r.status_code == 204:
            break
        if r.status_code != 200:
            print(f"  {path} HTTP {r.status_code}: {r.text[:300]}")
            return items, r.status_code
        d = r.json()
        items += d.get("items", [])
        cur = d.get("next_cursor"); n += 1
        if n % 10 == 0:
            print(f"  {path} {len(items)}")
        if not cur:
            break
    return items, 200


def blank(v):
    return v is None or str(v).strip() in ("", "None", "nan", "-")


# 1) กองที่ยัง active
profiles, _ = paged("general-info/profiles", {})
print("profiles", len(profiles))
from collections import Counter as _C
print("proj_term_flag", _C(str(x.get("proj_term_flag")) for x in profiles))
ABBR = {}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "funds", "masterfund", "amc_abbr.csv"), encoding="utf-8-sig") as fp:
    for r in csv.DictReader(fp):
        ABBR[" ".join(r["name_th"].split())] = r["abbr"]
# บลจ. ที่ชื่อไทยใน SEC ไม่ตรงกับ amc_abbr.csv
ABBR_EN = {"AIA INVESTMENT": "AIA", "BBL ASSET": "BBLAM", "FIRST PLUS": "FPAM", "TISCO ASSET": "TISCOASSET"}
# ดัชนีของกองทุนหลัก (เฉพาะที่ติด tag ไว้ในหน้า Master Fund ส่วนใหญ่เป็นกอง passive)
_MF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "funds", "masterfund")
P2M = {x["proj_id"]: x.get("Master_Fund_Search") for x in json.load(open(os.path.join(_MF, "funds_data.json"), encoding="utf-8"))}
with open(os.path.join(_MF, "master_tags.csv"), encoding="utf-8-sig") as fp:
    MIDX = {r["master_fund"]: (r.get("index") or "").strip() for r in csv.DictReader(fp)}
# ดัชนีของกองทุนหลักที่ไม่มีใน master_tags (หาจาก factsheet ของกองทุนหลัก ทีมแก้ไฟล์นี้ได้)
MKEY = lambda s: re.sub(r"[^0-9a-zก-๙]", "", re.sub(r"^\s*กองทุน(รวม)?\s*", "", s or "").lower())
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "master_index.csv"), encoding="utf-8-sig") as fp:
    MBENCH = {MKEY(r["master_fund"]): (r.get("index") or "").strip() for r in csv.DictReader(fp)}
PVD_RE = re.compile(r"PVD|ส[ำํ]?า?รองเลี้ยงชีพ|provident", re.I)
TRIGGER_RE = re.compile(r"ทริกเกอร์|ทริคเกอร์|ทริกเกอ|trigger", re.I)
funds = {}
for x in profiles:
    if not blank(x.get("cancel_date")) or str(x.get("fund_status", "")).strip() not in ("Registered", "IPO"):
        continue
    # ไม่เอากอง term fund (asia 2026-12-15)
    if str(x.get("proj_term_flag") or "").strip().upper() not in ("", "N", "NONE", "NAN", "0", "FALSE"):
        continue
    # ไม่เอากอง trigger (asia 2026-12-15)
    if TRIGGER_RE.search(f"{x.get('proj_name_th') or ''} {x.get('proj_name_en') or ''}"):
        continue
    # ไม่เอากองของ AIA และกองสำหรับกองทุนสำรองเลี้ยงชีพ (PVD) (asia 2026-12-15)
    if str(x.get("comp_name_en") or "").upper().startswith("AIA INVESTMENT") or PVD_RE.search(
            f"{x.get('proj_abbr_name') or ''} {x.get('proj_name_th') or ''} {x.get('proj_name_en') or ''}"):
        continue
    pid = x["proj_id"]
    f = funds.setdefault(pid, {
        "proj_id": pid, "abbr": x.get("proj_abbr_name"), "name_th": x.get("proj_name_th"),
        "amc": x.get("comp_name_en"), "amc_th": x.get("comp_name_th"),
        "name_en": x.get("proj_name_en"), "status": x.get("fund_status"), "style": x.get("management_style"),
        "master_fund": None, "master_country": None, "classes": []})
    if blank(f["master_fund"]) and not blank(x.get("feederfund_master_fund")):
        f["master_fund"] = str(x["feederfund_master_fund"]).strip()
        f["master_country"] = x.get("feederfund_country")
    c = x.get("fund_class_name")
    if not blank(c) and str(c).lower() != "main" and c not in f["classes"]:
        f["classes"].append(c)
print("active projects", len(funds))

# 2) benchmark ล่าสุด ลองดึงทีเดียวทั้งหมดก่อน ถ้าไม่ได้ค่อยดึงทีละกอง
bench, st = paged("factsheet/benchmarks", {"latest": "true"})
if st != 200 or not bench:
    print("ดึงรวมไม่ได้ ดึงทีละกอง")
    bench = []
    for i, pid in enumerate(funds):
        r = get(f"{BASE}/factsheet/benchmarks", {"proj_id": pid, "latest": "true"})
        if r.status_code == 200:
            bench += r.json().get("items", []) if isinstance(r.json(), dict) else r.json()
        if i % 200 == 0:
            print(f"  {i}/{len(funds)} HTTP {r.status_code}")
        time.sleep(0.1)
print("benchmark rows", len(bench))
for b in bench[:3]:
    print(json.dumps(b, ensure_ascii=False)[:400])

by = {}
for b in bench:
    by.setdefault(b.get("proj_id"), []).append(b)

# กองที่ไม่มีใน latest ลองดึงทีละกองแบบไม่จำกัด latest (เอาชุดล่าสุดที่มี)
miss = [pid for pid in funds if pid not in by]
print("ไม่มีใน latest", len(miss), "ลองดึงทีละกอง")
for i, pid in enumerate(miss):
    r = get(f"{BASE}/factsheet/benchmarks", {"proj_id": pid, "page_size": "100"})
    if r.status_code == 200:
        its = r.json().get("items", [])
        if its:
            by[pid] = its
    time.sleep(0.1)
print("ยังไม่มี", sum(1 for pid in funds if pid not in by))

MASTER_RE = re.compile(r"กองทุน\s*(รวม)?\s*(หลัก|ต่างประเทศที่(กองทุน)?ลงทุน|ปลายทาง)|master\s*fund|underlying\s*fund|target\s*fund", re.I)
NONE_RE = re.compile(r"^\s*(ไม่มี|n/?a\b|none\b)", re.I)
PCT_RE = re.compile(r"สัดส่วน\s*(?:ร้อยละ)?\s*([\d.]+)\s*%?|(?:weight|weighting)\s*([\d.]+)\s*%", re.I)


def norm(t):
    return " ".join(str(t).split())


rows = []
for pid, f in funds.items():
    bs = by.get(pid, [])
    if bs:
        last = max(str(b.get("start_date") or "") for b in bs)
        bs = [b for b in bs if str(b.get("start_date") or "") == last]
        bs.sort(key=lambda b: (b.get("group_seq") or 0))
    parts_n, pcts, kinds, seen, n_master, n_none, master_idx = [], [], [], set(), 0, 0, []
    for b in bs:
        t = "" if blank(b.get("benchmark")) else norm(b["benchmark"])
        rm = "" if blank(b.get("benchmark_remark")) else norm(b["benchmark_remark"])
        if not t:
            continue
        if NONE_RE.search(t):
            n_none += 1
            continue
        is_m = bool(MASTER_RE.search(t))
        n_master += is_m
        mf = re.sub(r"^กองทุน\s*", "", str(f["master_fund"] or "").strip())
        name = (f"กองทุนหลัก: {mf}" if is_m and mf else t)
        if is_m:
            mi = MIDX.get(P2M.get(pid) or "", "") or MBENCH.get(MKEY(f["master_fund"]), "")
            if mi and mi not in master_idx:
                master_idx.append(mi)
        m = PCT_RE.search(rm)
        pct = (m.group(1) or m.group(2)) if m else ""
        # ชื่อเดียวกันหลายแถว (เช่น ส่วนที่ hedge กับไม่ hedge) รวมเป็นแถวเดียว บวกสัดส่วน
        if name in seen:
            i = parts_n.index(name)
            try:
                a, b2 = float(pcts[i]), float(pct)
                v = a + b2 if a + b2 <= 100.01 else max(a, b2)  # แต่ละ class 100% ซ้ำกัน ไม่ใช่แบ่งสัดส่วน
                pcts[i] = f"{v:g}"
            except ValueError:
                pcts[i] = pcts[i] or pct
            continue
        seen.add(name)
        parts_n.append(name); pcts.append(pct)
        kinds.append(is_m)
    if len(parts_n) == 1 and pcts[0] in ("100", ""):
        pcts[0] = ""
    parts = [f"{n} ({p}%)" if p else n for n, p in zip(parts_n, pcts)]
    if parts and all(kinds):
        kind = "อ้างอิงกองทุนหลัก"
    elif n_master:
        kind = "ผสม มีกองทุนหลัก"
    elif parts:
        kind = "ดัชนีของกองเอง"
    elif n_none:
        kind = "กองไม่มีดัชนีชี้วัด"
    else:
        kind = "ไม่มีข้อมูลใน SEC"
    raw = " | ".join(dict.fromkeys(norm(b["benchmark"]) for b in bs if not blank(b.get("benchmark"))))
    rmk = " | ".join(dict.fromkeys(norm(b["benchmark_remark"]) for b in bs if not blank(b.get("benchmark_remark"))))
    ref = {"อ้างอิงกองทุนหลัก": "กองทุนหลัก", "ผสม มีกองทุนหลัก": "ดัชนี + กองทุนหลัก",
           "ดัชนีของกองเอง": "ดัชนี"}.get(kind, kind)
    rows.append({
        "fund_code": f["abbr"], "fund_name_th": f["name_th"], "fund_name_en": f["name_en"] or "",
        "amc_abbr": ABBR.get(" ".join(str(f["amc_th"] or "").split())) or next(
            (v for k, v in ABBR_EN.items() if str(f["amc"] or "").upper().startswith(k)), f["amc"] or ""),
        "ref_type": ref, "ref": " + ".join(parts), "master_index": " + ".join(master_idx),
        "proj_abbr_name": f["abbr"], "proj_name_th": f["name_th"], "amc": f["amc"], "status": f["status"],
        "management_style": f["style"], "classes": " | ".join(f["classes"]),
        "master_fund": f["master_fund"] or "", "master_country": f["master_country"] or "",
        "benchmark_type": kind, "benchmark_use": " + ".join(parts), "benchmark_sec": raw, "benchmark_remark": rmk,
        "start_date": bs[0].get("start_date") if bs else "", "proj_id": pid})


# หมวด AIMC (pipelines/benchmark/aimc_category.csv อัปโหลดใหม่ทุกไตรมาส) จับด้วยชื่อ class
from collections import Counter, defaultdict
NK = lambda t: re.sub(r"[\s\-_()#/.&]", "", str(t or "")).upper()
KEY, RAW = {}, {}
for r in rows:
    names = [r["fund_code"]] + [c.strip() for c in r["classes"].split("|") if c.strip()]
    for n in names:
        KEY.setdefault(NK(n), r)
        KEY.setdefault(NK(re.sub(r"-M$", "", n.strip())), r)
    RAW[str(r["fund_code"]).upper()] = r
cats = defaultdict(list)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "aimc_category.csv"), encoding="utf-8-sig") as fp:
    for a in csv.DictReader(fp):
        code = a["fund_code"].strip()
        r = KEY.get(NK(code))
        if not r:  # class ที่ SEC ไม่มี: ชื่อกอง + ตัวคั่น + ส่วนท้าย
            u, best = code.upper(), ""
            for ab in RAW:
                if u.startswith(ab) and len(u) > len(ab) and u[len(ab)] in "- (" and len(ab) > len(best):
                    best = ab
            r = RAW.get(best)
        if r:
            cats[id(r)].append(a["aimc_category"].strip())
for r in rows:
    c = Counter(cats.get(id(r), [])).most_common()
    r["aimc"] = c[0][0] if c else ""
print("AIMC map ได้", sum(1 for r in rows if r["aimc"]), "จาก", len(rows))

rows.sort(key=lambda r: (r["amc_abbr"] or "", r["fund_code"] or ""))
print("AMC ไม่มีตัวย่อ", sorted({r["amc_abbr"] for r in rows if " " in r["amc_abbr"]}))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "benchmarks.csv"), "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
with open(os.path.join(OUT, "benchmarks.json"), "w", encoding="utf-8") as fp:
    json.dump(rows, fp, ensure_ascii=False, indent=0)
print(Counter(r["benchmark_type"] for r in rows))

# ข้อมูลหน้าเว็บ funds/category/ (จัดประเภทกองทุน)
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "funds", "category", "data.json")
os.makedirs(os.path.dirname(WEB), exist_ok=True)
# วันที่เจอกองครั้งแรก (จำจากไฟล์เดิม) ไว้รีวิวเฉพาะกองใหม่ของแต่ละรอบ
TODAY = time.strftime("%Y-%m-%d")
try:
    OLD = json.load(open(WEB, encoding="utf-8"))
    SEEN = {x["c"]: x.get("new") or OLD.get("base") or "" for x in OLD["funds"]}
    BASE = OLD.get("base") or OLD.get("asof") or TODAY
except (OSError, ValueError, KeyError):
    SEEN, BASE = {}, TODAY
FUNDS = [{
        "new": SEEN.get(r["fund_code"]) if r["fund_code"] in SEEN else (TODAY if SEEN else BASE),
        "c": r["fund_code"], "th": r["fund_name_th"] or "", "en": r["fund_name_en"], "amc": r["amc_abbr"],
        "aimc": r["aimc"], "t": r["ref_type"], "ref": r["ref"].replace("กองทุนหลัก: ", ""),
        "mi": r["master_index"], "mf": r["master_fund"]} for r in rows]
# กลุ่มย่อย (ธีม หรือแบ่งตามดัชนี) จาก subgroup_rules.csv
import subgroup
subgroup.tag(FUNDS)
with open(WEB, "w", encoding="utf-8") as fp:
    json.dump({"asof": TODAY, "base": BASE, "funds": FUNDS}, fp, ensure_ascii=False, separators=(",", ":"))

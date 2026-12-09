"""
กองทุนที่กำลังเสนอขาย (IPO) สำหรับหน้า funds/ipo

- รายชื่อ: SEC general-info/profiles ที่ fund_status = IPO
- ช่วงเสนอขาย: factsheet/subscription-redemption-periods (type subscription, prospectus_type IPO)
  SEC ให้เป็นข้อความ เช่น "25 พฤศจิกายน - 9 ธันวาคม 2569" จึงแปลงเป็นวันที่เอง
- ค่าธรรมเนียม (เรียกเก็บจริง), ระดับความเสี่ยง, ลิงก์หนังสือชี้ชวน (ไฟล์ของ SEC ภาษาไทย)

เก็บกองที่ปิดเสนอขายแล้วไว้อีก 1 เดือน (สถานะใน SEC จะเปลี่ยนจาก IPO เป็น Registered แล้ว)
ผลลัพธ์: funds/ipo/data.json
"""
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "funds" / "ipo" / "data.json"
B = "https://api.sec.or.th/v2/fund"
S = requests.Session()
S.headers.update({"Ocp-Apim-Subscription-Key": os.getenv("SEC_API_KEY") or ""})
TODAY = datetime.now(timezone(timedelta(hours=7))).date()

TH_MONTHS = {m: i + 1 for i, ms in enumerate([
    ("มกราคม", "ม.ค."), ("กุมภาพันธ์", "ก.พ.", "กุมภาพันธ"), ("มีนาคม", "มี.ค."), ("เมษายน", "เม.ย."), ("พฤษภาคม", "พ.ค."),
    ("มิถุนายน", "มิ.ย."), ("กรกฎาคม", "ก.ค."), ("สิงหาคม", "ส.ค."), ("กันยายน", "ก.ย."), ("ตุลาคม", "ต.ค."),
    ("พฤศจิกายน", "พ.ย."), ("ธันวาคม", "ธ.ค.")]) for m in ms}
MONTH_RE = "|".join(sorted((re.escape(m) for m in TH_MONTHS), key=len, reverse=True))


def get(url, params=None, tries=4):
    for i in range(tries):
        r = S.get(url, params=params or {}, timeout=60)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(int(r.headers.get("Retry-After", 0) or 0) or 5 * (i + 1))
            continue
        return r
    return r


def rows_of(r):
    if r.status_code != 200:
        return [], None
    j = r.json()
    if isinstance(j, list):
        return j, None
    return (j.get("items") or j.get("data") or []), j.get("next_cursor")


def ipo_profiles():
    out, cur = [], None
    while True:
        p = {"page_size": "100"}
        if cur:
            p["next_cursor"] = cur
        r = get(f"{B}/general-info/profiles", p)
        if r.status_code != 200:
            raise SystemExit(f"profiles HTTP {r.status_code}: {r.text[:200]}")
        rows, cur = rows_of(r)
        out += [x for x in rows if str(x.get("fund_status") or "").strip().upper() == "IPO" and not x.get("cancel_date")]
        if not rows or not cur:
            return out


def by_proj(path, pid):
    rows, cur, out = None, None, []
    while True:
        p = {"proj_id": pid, "page_size": "100"}
        if cur:
            p["next_cursor"] = cur
        rows, cur = rows_of(get(f"{B}/{path}", p))
        out += rows
        if not rows or not cur:
            return out


def be_year(y, ref):
    if y is None:
        return ref
    y = int(y)
    if y < 100:
        y += 2500 if y >= 50 else 2000
    return y - 543 if y > 2400 else y


def parse_period(txt):
    """'25 พฤศจิกายน - 9 ธันวาคม 2569' / '1 - 9 ธ.ค. 69' / '25/11/2569 - 09/12/2569' -> (start, end)"""
    t = re.sub(r"\s+", " ", str(txt or "")).replace("–", "-").replace("ถึง", "-").replace("\u0e4d\u0e32", "\u0e33")
    nums = re.findall(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", t)
    if len(nums) >= 2:
        try:
            ds = [date(be_year(y, None), int(m), int(d)) for d, m, y in nums[:2]]
            return ds[0], ds[1]
        except ValueError:
            pass
    D = rf"(\d{{1,2}})\s*({MONTH_RE})?\s*(?:พ\.ศ\.)?\s*(\d{{4}}|\d{{2}}(?![\d.:]))?"
    m = re.search(D + r"\s*-\s*" + rf"(\d{{1,2}})\s*({MONTH_RE})\s*(?:พ\.ศ\.)?\s*(\d{{4}}|\d{{2}}(?![\d.:]))?", t)
    if not m:
        return None, None
    d1, m1, y1, d2, m2, y2 = m.groups()
    d1, d2, m2 = int(d1), int(d2), TH_MONTHS[m2]
    m1 = TH_MONTHS.get(m1) or m2
    y2 = be_year(y2 or y1, TODAY.year)
    y1 = be_year(y1, y2 - (1 if m1 > m2 else 0))
    try:
        return date(y1, m1, d1), date(y2, m2, d2)
    except ValueError:
        return None, None


def pdf_period(url):
    """สำรอง: หาช่วงเสนอขายในไฟล์หนังสือชี้ชวน (PDF ของ SEC)"""
    if not url:
        return None, None, ""
    try:
        from pypdf import PdfReader
        import io
        r = requests.get(url, timeout=60)
        if r.status_code != 200:
            return None, None, f"HTTP {r.status_code}"
        text = " ".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(r.content)).pages[:4])
    except Exception as e:  # noqa: BLE001
        return None, None, f"ERR {e}"
    text = re.sub(r"\s+", " ", text)
    for kw in ["IPO", "เสนอขายครั้งแรก", "ระยะเวลาเสนอขาย", "เสนอขาย"]:
        for mm in re.finditer(kw, text):
            seg = text[max(0, mm.start() - 40): mm.end() + 160]
            s0, e0 = parse_period(seg)
            if e0:
                return s0, e0, seg
    i = text.find("IPO")
    return None, None, text[max(0, i - 80): i + 200] if i >= 0 else text[:200]


def num(v):
    try:
        return round(float(v), 4)
    except (TypeError, ValueError):
        return None


def cls_key(c):
    c = str(c or "").strip()
    return "" if c.lower() in ("", "main", "none", "nan") else c.upper()


def tenor(p):
    parts = [(p.get("proj_term_year"), "ปี"), (p.get("proj_term_month"), "เดือน"), (p.get("proj_term_day"), "วัน")]
    s = " ".join(f"{int(v)} {u}" for v, u in parts if num(v))
    return s or None


COUNTRY = {"1": "ต่างประเทศ", "2": "ในและต่างประเทศ", "3": "ในประเทศ"}
HEDGE = [(r"ไม่ป้องกัน|unhedge", "ไม่ป้องกันค่าเงิน"), (r"ดุลยพินิจ|dynamic", "ป้องกันตามดุลยพินิจ"),
         (r"ทั้งหมด|เกือบทั้งหมด|full", "ป้องกันค่าเงินทั้งหมด"), (r"บางส่วน|partial", "ป้องกันค่าเงินบางส่วน")]


def hedge(txt):
    for pat, label in HEDGE:
        if re.search(pat, str(txt or ""), re.I):
            return label
    return None


def build(p):
    pid = p["proj_id"]
    ck = cls_key(p.get("fund_class_name"))
    mine = lambda r: cls_key(r.get("fund_class_name")) == ck  # noqa: E731
    sub = [r for r in by_proj("factsheet/subscription-redemption-periods", pid) if str(r.get("type")).lower() == "subscription"]
    sub = [r for r in sub if mine(r)] or sub
    sub.sort(key=lambda r: (str(r.get("prospectus_type")).upper() == "IPO", str(r.get("start_date") or "")), reverse=True)
    start = end = None
    raw = ""
    for r in sub:
        raw = r.get("redemp_period_oth") or r.get("period") or ""
        start, end = parse_period(raw)
        if end:
            break
    if not start and sub:
        start = (str(sub[0].get("start_date") or "")[:10] or None)
        start = date.fromisoformat(start) if start else None
    fees = {}
    frows = by_proj("factsheet/fees", pid)
    frows = [r for r in frows if mine(r)] or frows
    for r in sorted(frows, key=lambda r: str(r.get("start_date") or "")):
        d = str(r.get("fee_type_desc") or "")
        v = num(r.get("actual_value"))
        v = v if v is not None else num(r.get("rate"))
        if re.search(r"Front-end|การขายหน่วย", d, re.I) and not re.search(r"สับเปลี่ยน|switch", d, re.I):
            fees["fe"] = v
        elif re.search(r"Management|การจัดการ", d, re.I):
            fees["mg"] = v
        elif re.search(r"Total|รวมทั้งหมด", d, re.I):
            fees["ter"] = v
    risk = None
    for r in sorted(by_proj("factsheet/risk-spectrum", pid), key=lambda r: str(r.get("start_date") or "")):
        m = re.search(r"(\d)", str(r.get("risk_spectrum") or ""))
        risk = int(m.group(1)) if m else risk
    pros = None
    for r in sorted(by_proj("factsheet/urls", pid), key=lambda r: str(r.get("as_of_date") or "")):
        if mine(r) or not pros:
            pros = r.get("pdf_factsheet") or r.get("amc_url_factsheet") or pros
    if not end and pros:
        s0, e0, seg = pdf_period(pros)
        print(f"    pdf {p.get('proj_abbr_name')}: {s0} → {e0} | {seg[:220]}")
        if e0:
            start, end, raw = s0, e0, ""
    name = ck or str(p.get("proj_abbr_name") or "").strip()
    amc = re.sub(r"^บริษัท(หลักทรัพย์จัดการ)?(กองทุนรวม|กองทุน)?\s*|\s*จำกัด.*$", "", str(p.get("comp_name_th") or "")).strip()
    master = re.sub(r"<[^>]+>", " ", str(p.get("feederfund_master_fund") or ""))
    master = re.sub(r"^\s*((ชื่อ\s*)?กองทุน\s*(หลัก)?\s*[:：]\s*|master\s*fund\s*[:：]\s*)", "", re.sub(r"\s+", " ", master), flags=re.I).strip()
    master = re.sub(r"^กองทุน\s*(?=[A-Za-z])", "", master)
    term = str(p.get("proj_term_flag") or "N").strip().upper() == "Y"
    where = " ".join(x for x in [str(p.get("policy_desc") or "").strip(),
                                 str(p.get("feederfund_country") or "").strip() or COUNTRY.get(str(p.get("invest_country_flag") or ""), "")] if x)
    return {
        "id": f"{pid}|{ck}", "name": name, "proj": p.get("proj_name_th") or "", "amc": amc,
        "risk": risk, "start": start.isoformat() if start else None, "end": end.isoformat() if end else None,
        "period_txt": raw if not end else None,
        "term": term, "tenor": tenor(p) if term else None, "target": where or None,
        "master": master if master and master not in ("-", "None") else None,
        "fx": hedge(p.get("exchange_rate_protection_policy")),
        "fe": fees.get("fe"), "mg": fees.get("mg"), "ter": fees.get("ter"), "pros": pros,
        "retail": str(p.get("proj_retail_type") or "R").strip().upper() == "R",
        "seen": TODAY.isoformat(),
    }


def main():
    prev = {}
    if OUT.exists():
        try:
            prev = {f["id"]: f for f in json.loads(OUT.read_text()).get("funds", []) if f.get("id")}
        except Exception:  # noqa: BLE001
            prev = {}
    profs = ipo_profiles()
    print(f"กองสถานะ IPO {len(profs)} class")
    cur, skip = {}, set()
    for p in profs:
        try:
            f = build(p)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {p.get('proj_abbr_name')}: {e}")
            continue
        stale = (f["end"] and f["end"] < (TODAY - timedelta(days=45)).isoformat()) or \
                (not f["end"] and f["start"] and f["start"] < (TODAY - timedelta(days=45)).isoformat())
        if stale:                                  # SEC ยังค้างสถานะ IPO ของกองเก่า
            print(f"  - ข้าม {f['name']} (เสนอขายตั้งแต่ {f['start']})")
            skip.add(f["id"])
            continue
        cur[f["id"]] = f
        print(f"  {f['name']:<16} {f['start']} → {f['end']}  risk {f['risk']}  term {f['term']}  fe {f['fe']} mg {f['mg']} ter {f['ter']}"
              + (f"  [อ่านวันไม่ได้: {f['period_txt']}]" if f.get("period_txt") else ""))
    # กองที่หลุดสถานะ IPO แล้ว เก็บไว้ถ้าปิดเสนอขายไม่เกิน 1 เดือน
    last = TODAY.replace(day=1) - timedelta(days=1)          # วันเดียวกันของเดือนก่อน
    month_ago = last.replace(day=min(TODAY.day, last.day))
    for k, f in prev.items():
        if k in cur or k in skip:
            continue
        end = f.get("end") or f.get("seen")
        if end and date.fromisoformat(end) >= month_ago:
            if not f.get("end"):
                f["end"] = f.get("seen")
            cur[k] = f
    funds = sorted(cur.values(), key=lambda f: (f.get("end") or "9999", f["name"]))
    OUT.write_text(json.dumps({"updated": TODAY.isoformat(), "funds": funds}, ensure_ascii=False, indent=0))
    print(f"บันทึก {len(funds)} กอง -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test-parse":
        for s in sys.argv[2:]:
            print(s, "->", parse_period(s))
    else:
        main()

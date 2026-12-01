"""NAV จากแหล่งสำรอง (Finnomena) สำหรับกองที่ SEC API ไม่มี NAV เช่น SCBSFFPLUS-A

รายชื่ออยู่ใน pipelines/atf-compare/alt_nav_funds.csv (fund,group) · เขียนลง atf/compare/data/closed/ (หน้าเว็บอ่านโฟลเดอร์นี้อยู่แล้ว)
รันทุกวันได้ (ดึงใหม่ทั้งชุด กองละ 2 call)
"""
import csv
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_nav as fn  # noqa: E402
import fetch_funds as ff  # noqa: E402

LIST = fn.ROOT / "alt_nav_funds.csv"
OUT = ff.OUT / "closed"
FN = "https://www.finnomena.com/fn3/api/fund/v2/public"
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json"})


def get_json(url):
    r = S.get(url, timeout=60)
    print("GET", url, r.status_code, r.text[:300].replace("\n", " "))
    r.raise_for_status()
    return r.json()


def rows_of(j):
    d = j.get("data", j) if isinstance(j, dict) else j
    if isinstance(d, dict):
        for k in ("navs", "nav", "items", "funds", "data"):
            if isinstance(d.get(k), list):
                return d[k]
    return d if isinstance(d, list) else []


def main():
    with LIST.open(encoding="utf-8-sig") as f:
        wanted = [(r["fund"].strip(), (r.get("group") or "").strip()) for r in csv.DictReader(f) if (r.get("fund") or "").strip()]
    funds = rows_of(get_json(f"{FN}/filter/fundlist"))
    print("fundlist", len(funds), json.dumps(funds[:1], ensure_ascii=False)[:400])
    uni = {f["name"]: f for f in json.loads((ff.DATA / "universe.json").read_text())["funds"]}
    OUT.mkdir(parents=True, exist_ok=True)
    for name, group in wanted:
        hit = next((f for f in funds if fn.norm(f.get("short_code")) == fn.norm(name)), None)
        if not hit:
            print(f"  ! {name}: ไม่พบใน Finnomena")
            continue
        fid = hit.get("fund_id") or hit.get("id")
        navs = rows_of(get_json(f"{FN}/funds/{fid}/nav/q?range=MAX"))
        series = {}
        for r in navs:
            d, v = str(r.get("date") or r.get("nav_date") or "")[:10], r.get("value", r.get("nav"))
            try:
                series[date.fromisoformat(d)] = float(v)
            except (ValueError, TypeError):
                continue
        packed, days = ff.pack(series, ff.START)
        if not days:
            print(f"  ! {name}: ไม่มี NAV", json.dumps(navs[:2], ensure_ascii=False)[:300])
            continue
        base = uni.get(name) or {}
        info = base.get("info") or {"name": name, "proj_abbr_name": hit.get("short_code"), "proj_name_th": hit.get("name_th")}
        (OUT / f"{fn.slug(name)}.json").write_text(json.dumps(
            {"name": name, "group": group or base.get("group") or "เพิ่มเอง", "risk": base.get("risk"), "info": info,
             "sec": base.get("sec") or {}, "x": base.get("x") or {}, "warning": "NAV จาก Finnomena (SEC ไม่มี NAV ของกองนี้)",
             **packed}, ensure_ascii=False, separators=(",", ":")))
        print(f"  {name}: {days[0]} – {days[-1]} ({len(days)} วัน)")
    # index ของโฟลเดอร์ closed (ใช้ร่วมกับ fetch_closed.py)
    import fetch_closed
    fetch_closed.write_index()


if __name__ == "__main__":
    main()

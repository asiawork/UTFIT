"""ดึง NAV จากเว็บ บลจ.ไทยพาณิชย์ (SCBAM) สำหรับกองที่ SEC API ไม่ส่ง NAV (เช่น SCBSFFPLUS-A)

ผลลัพธ์: atf/compare/data/closed/<slug>.json (รูปแบบเดียวกับ fetch_closed.py) + closed/index.json
ข้อมูลกอง (กลุ่ม ความเสี่ยง ข้อมูล SEC) เอาจาก data/universe.json
รัน: python pipelines/atf-compare/scripts/fetch_scbam_nav.py SCBSFFPLUS-A [กลุ่ม]
"""
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_nav as fn  # noqa: E402
import fetch_funds as ff  # noqa: E402
import fetch_closed as fc  # noqa: E402

URLS = ["https://www.scbam.com/funddata/navinc/NAVINC_{code}.json",
        "https://www.scbam.com/fund/funddata/navinc/NAVINC_{code}.json"]
UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json,*/*", "Referer": "https://www.scbam.com/fund"}


def to_day(v):
    s = str(v or "").strip()
    m = re.match(r"/Date\((-?\d+)", s)
    if m:
        return datetime.fromtimestamp(int(m.group(1)) / 1000 + 7 * 3600, timezone.utc).date()   # เวลาไทย
    for fmt, n in (("%Y-%m-%d", 10), ("%d/%m/%Y", 10), ("%Y%m%d", 8)):
        try:
            d = datetime.strptime(s[:n], fmt).date()
            return d.replace(year=d.year - 543) if d.year > 2400 else d
        except ValueError:
            pass
    return None


def rows_of(js):
    if isinstance(js, list):
        return js
    if isinstance(js, dict):
        for v in js.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return v
            if isinstance(v, dict):
                r = rows_of(v)
                if r:
                    return r
    return []


def fetch(code):
    for u in URLS:
        url = u.format(code=code)
        try:
            r = requests.get(url, headers=UA, timeout=60)
        except Exception as e:  # noqa: BLE001
            print("  ERR", url, e)
            continue
        print("  ", r.status_code, url, r.text[:300].replace("\n", " "))
        if r.status_code != 200:
            continue
        try:
            rows = rows_of(r.json())
        except ValueError:
            continue
        if rows:
            print("   keys", list(rows[0]), "rows", len(rows))
            return rows
    return []


def main():
    code = sys.argv[1].strip()
    uni = {f["name"]: f for f in json.loads((ff.DATA / "universe.json").read_text())["funds"]}
    base = uni.get(code, {})
    group = (sys.argv[2].strip() if len(sys.argv) > 2 and sys.argv[2].strip() else "") or base.get("group") or "กองอื่น"
    series = {}
    for r in fetch(code):
        d = to_day(r.get("AsOfDate") or r.get("asOfDate") or r.get("NavDate") or r.get("date"))
        v = r.get("NAV_U") or r.get("NAVU") or r.get("nav_u") or r.get("NAV")
        try:
            v = float(str(v).replace(",", ""))
        except (TypeError, ValueError):
            continue
        if d and v > 0:
            series[d] = v
    packed, days = ff.pack(series, ff.START)
    if not days:
        raise SystemExit(f"! {code}: ไม่ได้ NAV จาก SCBAM")
    info = base.get("info") or {"name": code}
    sec = base.get("sec") or {}
    x = dict(base.get("x") or {})
    if fn.API_KEY and info.get("proj_id"):   # ข้อมูลในตาราง (อายุตราสาร ค่าธรรมเนียม รับเงินขายคืน หนังสือชี้ชวน) จาก SEC
        ex = ff.load_extras(fetch_urls=True)
        pid = info["proj_id"]
        print("   SEC keys", [k for k in ex if k.startswith(pid + "|")])
        mine = ex.get(ff.ckey(pid, info.get("fund_class_name"))) or ex.get(ff.ckey(pid, code)) or {}
        proj = ex.get(ff.ckey(pid, ""), {})
        x = {**({"fs": proj["fs"]} if proj.get("fs") else {}), **x, **mine}
        print("   x", json.dumps(x, ensure_ascii=False)[:600])
    fc.OUT.mkdir(parents=True, exist_ok=True)
    (fc.OUT / f"{fn.slug(code)}.json").write_text(json.dumps(
        {"name": code, "group": group, "risk": base.get("risk"), "info": info, "sec": sec, "x": x,
         "warning": None, "src": "scbam", **packed}, ensure_ascii=False, separators=(",", ":")))
    print(f"  {code}: {days[0]} – {days[-1]} ({len(days)} วัน) ล่าสุด {series[days[-1]]}")
    fc.write_index()


if __name__ == "__main__":
    main()

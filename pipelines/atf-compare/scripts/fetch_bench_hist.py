"""ดึง NAV ย้อนหลังของกองที่ใช้แทนดัชนีเปรียบเทียบในหน้า Rebound after Drawdown (atf/wealthplan) ครั้งเดียว

ข้อมูลรายวันของหน้า atf/compare (data/f/) เริ่ม 1 พ.ย. 2021 จึงเก็บช่วงก่อนหน้านั้นแยกไว้ที่
atf/wealthplan/data/bench/<slug>.json (รูปแบบ s dd v เดียวกับ data/f/) หน้าเว็บต่อสองไฟล์เข้าด้วยกันเอง
รัน: SEC_API_KEY=... python pipelines/atf-compare/scripts/fetch_bench_hist.py
"""
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_nav as fn  # noqa: E402
import fetch_funds as ff  # noqa: E402
import fetch_closed as fc  # noqa: E402

FUNDS = ["SCBS&P500A", "K-USXNDQ-A(A)", "ES-GTECH"]  # KKP S-PLUS starts 27 Apr 2022, inside the daily file
# class that carried the fund before it was split into classes (SCBS&P500A starts Aug 2021)
OLDER = {"SCBS&P500A": "SCBS&P500"}
START = date(2018, 12, 1)
OUT = Path(__file__).resolve().parents[3] / "atf" / "wealthplan" / "data" / "bench"


def main():
    if not fn.API_KEY:
        raise SystemExit("ไม่พบ SEC_API_KEY")
    OUT.mkdir(parents=True, exist_ok=True)
    profiles = fc.all_profiles()
    active = [p for p in profiles if not str(p.get("cancel_date") or "").strip()]
    by_class, by_abbr = fn.build_lookup(active)
    end = ff.START + timedelta(days=7)
    for name in FUNDS:
        res = fn.resolve(name, by_class, by_abbr)
        if res is None or "ambiguous" in res:
            print(f"  ! {name}: {'ไม่พบใน SEC' if res is None else 'มีหลาย class: ' + ', '.join(res['ambiguous'])}")
            continue
        series, older, classes, warn, cur = {}, {}, set(), None, START
        while cur <= end:
            to = min(cur + timedelta(days=fn.CHUNK_DAYS - 1), end)
            rows = fn.call_nav(res["proj_id"], cur, to)
            got, w = fn.parse_rows(rows, res["fund_class_name"])
            series.update(got)
            if name in OLDER:
                older.update(fn.parse_rows(rows, OLDER[name])[0])
            for r in rows:
                k = fn.first_key(r, fn.CLASS_KEYS)
                classes.add(str(r.get(k)) if k else "-")
            warn = warn or w
            cur = to + timedelta(days=1)
            time.sleep(0.15)
        print(f"  {name}: classes seen {sorted(classes)[:12]}")
        # same portfolio before the class existed: chain it on at the first day of the class so the line has no jump
        if series and older:
            d0 = min(series)
            base = [d for d in older if d <= d0]
            if base:
                k = series[d0] / older[max(base)]
                for d, v in older.items():
                    if d < d0:
                        series[d] = v * k
        packed, days = ff.pack(series, START)
        if not days:
            print(f"  ! {name}: ไม่มี NAV ({warn or 'API ไม่ส่งข้อมูล'})")
            continue
        (OUT / f"{fn.slug(name)}.json").write_text(json.dumps({"name": name, **packed}, separators=(",", ":")))
        print(f"  {name} ({res['proj_id']}): {days[0]} – {days[-1]} ({len(days)} วัน)")


if __name__ == "__main__":
    main()

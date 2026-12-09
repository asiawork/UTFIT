"""ตรวจกองที่อยู่ใน universe.json แต่ไม่ขึ้นหน้าเว็บ (ไม่อยู่ใน data/index.json) ว่า SEC ส่ง NAV มาแบบไหน

ไม่บันทึกข้อมูล พิมพ์ผลใน log อย่างเดียว
รัน: SEC_API_KEY=... python pipelines/atf-compare/scripts/diag_missing.py
"""
import collections
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_nav as fn  # noqa: E402
import fetch_funds as ff  # noqa: E402


def deep():
    """ดู response ดิบของบางโครงการ: จำนวนแถว class วันที่ และลองยิงทีละวัน"""
    names = {f["name"]: f for f in json.loads((ff.DATA / "universe.json").read_text())["funds"]}
    pids = {"SCBSFF": None, "SCBSET": None, "K-CASH-I": None, "SCBSFFPLUS-A": None, "SCBFST": None}
    for n in pids:
        pid = (names.get(n) or {}).get("info", {}).get("proj_id")
        print("==", n, pid)
        if not pid:
            continue
        end = date.today() - timedelta(days=1)
        for a, b in ((end - timedelta(days=20), end), (end - timedelta(days=3), end - timedelta(days=3)), (date(2025, 6, 2), date(2025, 6, 6))):
            r = fn.get(fn.NAV_URL, {"proj_id": pid, "start_nav_date": a.isoformat(), "end_nav_date": b.isoformat()})
            hdr = {k: v for k, v in r.headers.items() if k.lower().startswith(("x-", "retry", "ratelimit"))}
            if r.status_code != 200:
                print("  ", a, b, r.status_code, hdr, r.text[:150])
                continue
            js = r.json()
            rows, cur = fn.extract_list(js)
            cls = collections.Counter(str(x.get("fund_class_name")) for x in rows)
            ds = sorted(str(x.get("nav_date"))[:10] for x in rows)
            print("   dates", ds[:1], "...", ds[-3:])
            print("  ", a, b, 200, type(js).__name__, list(js)[:8] if isinstance(js, dict) else "", "rows", len(rows), "cursor", bool(cur), dict(cls), hdr)
            time.sleep(1)


def variants():
    """ลองชื่อพารามิเตอร์วันที่หลายแบบกับ SCBSET ดูว่าแบบไหนได้ข้อมูลหลัง 26 พ.ย."""
    pid = "M0026_2539"
    tries = {
        "ไม่ใส่วันที่": {},
        "start/end_nav_date 2026-12-01..08": {"start_nav_date": "2026-12-01", "end_nav_date": "2026-12-08"},
        "nav_date_start/end 2026-12-01..08": {"nav_date_start": "2026-12-01", "nav_date_end": "2026-12-08"},
        "nav_date_start/end 2026-11-20..12-08": {"nav_date_start": "2026-11-20", "nav_date_end": "2026-12-08"},
        "nav_date 2026-12-08": {"nav_date": "2026-12-08"},
        "start_nav_date only 2026-12-01": {"start_nav_date": "2026-12-01"},
    }
    for label, extra in tries.items():
        for pg in range(5):
            params = {"proj_id": pid, **extra}
            if pg:
                params["next_cursor"] = cur
            r = fn.get(fn.NAV_URL, params)
            if r.status_code != 200:
                print(f"{label} page{pg}: HTTP {r.status_code} {r.text[:120]}")
                break
            rows, cur = fn.extract_list(r.json())
            ds = sorted({str(x.get("nav_date"))[:10] for x in rows})
            upd = sorted({str(x.get("last_upd_date"))[:10] for x in rows})
            print(f"{label} page{pg}: rows {len(rows)} dates {ds[:2]}..{ds[-3:]} upd_max {upd[-1:] } cursor {bool(cur)}")
            time.sleep(1)
            if not cur:
                break


def main():
    if "--variants" in sys.argv:
        return variants()
    if "--deep" in sys.argv:
        return deep()
    uni = json.loads((ff.DATA / "universe.json").read_text())["funds"]
    idx = json.loads((ff.OUT / "index.json").read_text())
    have = {r[idx["cols"].index("name")] for r in idx["funds"]}
    miss = [f for f in uni if f["name"] not in have]
    by_pid = collections.defaultdict(list)
    for f in miss:
        by_pid[f["info"]["proj_id"]].append(f)
    print(f"กองที่ไม่ขึ้นหน้าเว็บ {len(miss)} กอง {len(by_pid)} โครงการ")
    end = date.today()
    start = end - timedelta(days=20)
    kinds = collections.Counter()
    for pid, fs in by_pid.items():
        try:
            rows = fn.call_nav(pid, start, end)
        except Exception as e:  # noqa: BLE001
            rows, err = None, str(e)[:120]
        time.sleep(float(__import__("os").getenv("DIAG_SLEEP", "1")))
        if rows is None:
            kind, got = "error " + err, ""
        elif not rows:
            kind, got = "204 ไม่มี NAV", ""
            print("   204 at", pid)
        else:
            ck = fn.first_key(rows[0], fn.CLASS_KEYS)
            got = sorted({str(r.get(ck)) for r in rows}) if ck else ["(ไม่มี field class)"]
            kind = None
        for f in fs:
            want = f["info"]["fund_class_name"]
            if kind is None:
                ok = any(fn.norm(g) == fn.norm(want) for g in got)
                k = "มี NAV ชื่อ class ตรง" if ok else "มี NAV แต่ชื่อ class ไม่ตรง"
            else:
                k = kind
            kinds[k] += 1
            print(f"ROW\t{k}\t{f['name']}\t{pid}\twant={want!r}\tgot={got}\tkeys={list(rows[0]) if rows else ''}")
    print("สรุป", dict(kinds))


if __name__ == "__main__":
    main()

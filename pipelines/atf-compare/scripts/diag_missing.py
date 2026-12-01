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


def main():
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
        time.sleep(0.15)
        if rows is None:
            kind, got = "error " + err, ""
        elif not rows:
            kind, got = "204 ไม่มี NAV", ""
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

"""ตรวจว่า SEC Open API มีข้อมูลช่วงเสนอขาย (IPO) และลิงก์หนังสือชี้ชวนที่ endpoint ไหน (พิมพ์อย่างเดียว ไม่บันทึก)"""
import json
import os
import sys

import requests

KEY = os.getenv("SEC_API_KEY") or ""
S = requests.Session()
S.headers.update({"Ocp-Apim-Subscription-Key": KEY})
B = "https://api.sec.or.th/v2/fund"


def show(label, url, params=None, n=3):
    try:
        r = S.get(url, params=params or {}, timeout=60)
    except Exception as e:  # noqa: BLE001
        print(f"[{label}] ERR {e}")
        return None
    print(f"\n[{label}] {r.status_code} {url} {params or ''}")
    if r.status_code != 200:
        print("  ", r.text[:200].replace("\n", " "))
        return None
    j = r.json()
    rows = j if isinstance(j, list) else next((j[k] for k in ("items", "data", "result", "results", "value") if isinstance(j, dict) and isinstance(j.get(k), list)), [j])
    print("  keys:", sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else type(rows))
    for x in rows[:n]:
        print("  ", json.dumps(x, ensure_ascii=False)[:900])
    return rows


# 1) profiles: หากองสถานะ IPO และดูทุก field
ipo, cur = [], None
for _ in range(80):
    p = {"page_size": "100"}
    if cur:
        p["next_cursor"] = cur
    r = S.get(f"{B}/general-info/profiles", params=p, timeout=60)
    if r.status_code != 200:
        print("profiles", r.status_code, r.text[:200]); break
    j = r.json()
    rows, cur = (j.get("items") or j.get("data") or []), j.get("next_cursor")
    ipo += [x for x in rows if str(x.get("fund_status") or "").strip().upper() == "IPO"]
    if not rows or not cur:
        break
print(f"profiles IPO = {len(ipo)}")
if ipo:
    print("profile keys:", sorted(ipo[0].keys()))
for x in ipo[:4]:
    print("  ", json.dumps({k: v for k, v in x.items() if k != "investment_policy_desc"}, ensure_ascii=False)[:1500])
for x in ipo:
    print("   IPO:", x.get("proj_id"), x.get("proj_abbr_name"), x.get("fund_class_name"), x.get("proj_term_flag"), x.get("proj_retail_type"), x.get("regis_date"))

pid = ipo[0]["proj_id"] if ipo else "M0035_2560"
pids = [x["proj_id"] for x in ipo[:3]] or [pid]

# 2) เดา endpoint ที่อาจมีวันเสนอขาย
for path in ["factsheet/ipo", "factsheet/ipo-info", "factsheet/initial-public-offering", "general-info/ipo",
             "general-info/ipo-info", "general-info/offering", "factsheet/offering-period", "factsheet/offering",
             "general-info/fund-ipo", "factsheet/fund-ipo"]:
    show(path, f"{B}/{path}", {"proj_id": pid, "page_size": "5"})
# 3) endpoint ที่มีอยู่ ดูเฉพาะกอง IPO
for path in ["factsheet/urls", "factsheet/fees", "factsheet/subscription-redemption-periods", "factsheet/risk-spectrum",
             "factsheet/statistics", "general-info/feeder-funds", "factsheet/feeder-fund", "general-info/fund-documents",
             "factsheet/documents", "factsheet/investment-policy", "factsheet/dividend-policy"]:
    for q in pids[:2]:
        show(f"{path} {q}", f"{B}/{path}", {"proj_id": q, "page_size": "20"}, n=8)
# 4) v1 FundFactsheet IPO
for q in pids[:2]:
    show(f"v1 IPO {q}", f"https://api.sec.or.th/FundFactsheet/fund/{q}/IPO")
    show(f"v1 URLs {q}", f"https://api.sec.or.th/FundFactsheet/fund/{q}/URLs")

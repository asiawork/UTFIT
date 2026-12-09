"""ชั่วคราว: ดู involve-parties ของกอง IPO ทุกกอง และกองทั่วไปบางกอง ว่ามีผู้แทนจำหน่าย (D) ไหม"""
import json, os, requests, collections
S = requests.Session(); S.headers.update({"Ocp-Apim-Subscription-Key": os.getenv("SEC_API_KEY") or ""})
B = "https://api.sec.or.th/v2/fund"
d = json.load(open("funds/ipo/data.json"))
pids = sorted({f["id"].split("|")[0] for f in d["funds"]})
pids += ["M0035_2560", "M0000_2552", "M0016_2536"]   # กองเก่า KFTSTAR HIDIV ONE-MIDSMALL
cnt = collections.Counter()
for pid in pids:
    r = S.get(f"{B}/general-info/involve-parties", params={"proj_id": pid, "page_size": "100"}, timeout=60)
    rows = (r.json().get("items") or []) if r.status_code == 200 else []
    types = collections.Counter(x.get("entity_type") for x in rows); cnt.update(types)
    print(f"{pid} {r.status_code} {dict(types)}")
    for x in rows:
        if x.get("entity_type") not in ("R", "T"):
            print("   ", x.get("entity_type"), x.get("entity_name_th"))
print("รวม", dict(cnt))
# ทั้งตลาดแบบไม่ใส่ proj_id
r = S.get(f"{B}/general-info/involve-parties", params={"page_size": "100"}, timeout=60)
print("all", r.status_code, r.text[:300])

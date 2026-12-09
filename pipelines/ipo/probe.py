"""ชั่วคราว: นับ entity_type ของ involve-parties ทั้งตลาด และตัวอย่างแถว D"""
import os, requests, collections
S = requests.Session(); S.headers.update({"Ocp-Apim-Subscription-Key": os.getenv("SEC_API_KEY") or ""})
B = "https://api.sec.or.th/v2/fund/general-info/involve-parties"
cnt, ex, cur, n, projD = collections.Counter(), {}, None, 0, set()
for _ in range(400):
    p = {"page_size": "100"}
    if cur: p["next_cursor"] = cur
    r = S.get(B, params=p, timeout=60)
    if r.status_code != 200: print("HTTP", r.status_code); break
    j = r.json(); rows = j.get("items") or []; cur = j.get("next_cursor"); n += len(rows)
    for x in rows:
        t = x.get("entity_type"); cnt[t] += 1; ex.setdefault(t, []).append((x.get("proj_id"), x.get("entity_name_th")))
        if t == "D": projD.add(x.get("proj_id"))
    if not rows or not cur: break
print("rows", n, dict(cnt), "projects with D:", len(projD))
for t, xs in ex.items():
    if t not in ("R", "T"):
        for x in xs[:8]: print("  ", t, x)

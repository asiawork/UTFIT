"""ชั่วคราว: หา endpoint รายชื่อผู้สนับสนุนการขาย (selling agent) ใน SEC Open API"""
import json, os, requests
S = requests.Session(); S.headers.update({"Ocp-Apim-Subscription-Key": os.getenv("SEC_API_KEY") or ""})
B = "https://api.sec.or.th/v2/fund"
for pid in ["M1123_2569", "M1075_2569"]:
    for path in ["factsheet/involve-parties", "factsheet/involveparties", "factsheet/involved-parties", "general-info/involve-parties",
                 "general-info/involved-parties", "factsheet/selling-agents", "general-info/selling-agents", "factsheet/selling-agent",
                 "general-info/selling-agent", "factsheet/distributors", "general-info/distributors", "general-info/fund-selling-agents",
                 "factsheet/related-parties", "general-info/related-parties"]:
        r = S.get(f"{B}/{path}", params={"proj_id": pid, "page_size": "100"}, timeout=60)
        print(f"[{path} {pid}] {r.status_code}")
        if r.status_code == 200:
            j = r.json(); rows = j if isinstance(j, list) else (j.get("items") or j.get("data") or [j])
            print("  n", len(rows), "keys", sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else "")
            for x in rows[:40]:
                print("  ", json.dumps(x, ensure_ascii=False)[:300])

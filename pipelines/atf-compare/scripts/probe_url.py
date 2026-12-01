"""ตรวจหน้าเว็บ (ใช้ใน Actions): แสดงสถานะ ลิงก์ script และ URL ที่น่าจะเป็น API ในหน้าและในไฟล์ JS"""
import re
import sys
from urllib.parse import urljoin

import requests

S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
                  "Accept-Language": "th,en;q=0.8"})
url = sys.argv[1]
r = S.get(url, timeout=60)
print("PAGE", r.status_code, len(r.text), r.headers.get("content-type"))
html = r.text
print("TITLE", (re.search(r"<title>(.*?)</title>", html, re.S) or [None, ""])[1][:200])
pat = re.compile(r"""["'`]((?:https?:)?//[^"'`\s]{4,200}|/[A-Za-z0-9_\-/.]*(?:api|nav|Nav|NAV|fund|Fund)[A-Za-z0-9_\-/.?=&{}$]*)["'`]""")
found = set(pat.findall(html))
srcs = [urljoin(url, s) for s in re.findall(r'<script[^>]+src="([^"]+)"', html)]
print("SCRIPTS", len(srcs))
for s in srcs[:40]:
    try:
        js = S.get(s, timeout=60).text
    except Exception as e:  # noqa: BLE001
        print("JSERR", s, e)
        continue
    print("JSFILE", s, len(js))
    for imp in re.findall(r"""(?:import|from)\s*[(]?\s*["']([^"']+\.js)["']""", js):
        u = urljoin(s, imp)
        try:
            sub = S.get(u, timeout=60).text
        except Exception as e:  # noqa: BLE001
            print("IMPERR", u, e)
            continue
        print("IMPORT", u, len(sub))
        i = sub.find("export const CONFIG")
        if i >= 0:
            for ln in sub[i:i + 3000].splitlines():
                print("CFG", ln[:300])
        for m in re.findall(r".{0,200}(?:function fetchFundFile|const fetchFundFile|function fetchList|const fetchList).{0,500}", sub):
            print("FN", m)
        for m in re.findall(r".{0,300}(?:fetchNavHistory|NavHistory|navHistory|nav_history|/nav|fetchFundList|fetchDataFile|CONFIG\s*=|apiBase|API_BASE|baseUrl|dataUrl).{0,400}", sub)[:14]:
            print("IMPCTX", m)
    urls = sorted(set(re.findall(r"https?://[A-Za-z0-9.\-]+[A-Za-z0-9_\-/.]*", js)))
    print("JSURLS", urls[:80])
    for m in sorted(set(re.findall(r"[\"'`](/?[A-Za-z0-9_\-]*(?:api|Api|API)[A-Za-z0-9_\-/.]*)[\"'`]", js)))[:80]:
        print("JSAPI", m)
    for m in re.findall(r".{0,160}(?:[Nn]av[Hh]istory|getNav|/nav|navs|NavHistory|nav_history).{0,160}", js)[:12]:
        print("JSCTX", m)
for m in sorted(found):
    if re.search(r"api|nav", m, re.I):
        print("HTML", m)
for m in re.findall(r".{0,200}SCBSFFPLUS.{0,200}", html)[:5]:
    print("CTX", m)

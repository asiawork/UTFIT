"""
สร้างกราฟ PNG ทีละกอง + ไฟล์สรุปผลตอบแทน สำหรับหน้าเว็บ docs/

อ่าน  : funds.csv, data/nav/*.csv, data/fetch_report.json
เขียน : docs/charts/<กอง>.png, docs/data.json
"""

import csv
import hashlib
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NAV_DIR = ROOT / "data" / "nav"
# NAV ทุกกองของหน้า "Auto Top Funds vs รายกอง" (อัปเดตทุกวันทำการ ย้อนหลังถึง พ.ย. 2021) ใช้เป็นหลัก
COMPARE_DIR = ROOT.parent.parent / "atf" / "compare" / "data" / "f"
OUT = ROOT.parent.parent / "funds" / "weekly"   # หน้าเว็บใน UTFIT
CHARTS = OUT / "charts"

LOOKBACK_DAYS = int(os.getenv("LOOKBACK_DAYS", "365"))   # ใช้เฉพาะกองที่ไม่ได้ใส่วันแนะนำ

# ขนาดเท่ากรอบกราฟในรายงาน: 520 x 212 pt = 7.22 x 2.94 นิ้ว
FIG_W, FIG_H, DPI = 7.22, 2.94, 300

NAVY = "#1b3560"          # เส้นกองที่แนะนำ
PEERS = ["#eb6834", "#1baf7a", "#eda100", "#e87ba4"]   # เส้นเปรียบเทียบ ลำดับคงที่
RED = "#d0273e"
INK, MUTED, GRID, FRAME = "#1f2937", "#6b7280", "#e8eaee", "#d9dde3"


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").upper()


def read_funds():
    with (ROOT / "funds.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        name = (r.get("fund") or "").strip()
        if not name:
            continue
        try:
            rec = date.fromisoformat((r.get("recommend_date") or "").strip())
        except ValueError:
            rec = None
        peers = [p.strip() for p in re.split(r"[;|]", r.get("compare_with") or "") if p.strip()]
        out.append({"name": name, "rec": rec, "peers": peers,
                    "chart_from": (r.get("chart_from") or "").strip().upper()})
    return out


# วันสุดท้ายของข้อมูล: ค่าเริ่มต้น = วันจันทร์ล่าสุด (เวลาไทย) เพราะรายงานใช้ตัวเลขวันจันทร์
# รันวันไหนก็ได้ตัวเลขชุดเดียวกัน ตั้งเองได้ที่ช่อง end_date ตอนกด Run workflow (YYYY-MM-DD หรือ latest = NAV ล่าสุดที่มี)
def _end_date():
    v = os.environ.get("END_DATE", "").strip().lower()
    if v == "latest":
        return None
    if v:
        return date.fromisoformat(v)
    th = (datetime.now(timezone.utc) + timedelta(hours=7)).date()
    return th - timedelta(days=th.weekday())


END_DATE = _end_date()


NEW_FUND_DAYS = 20        # แนะนำมาไม่ถึงกี่วัน (นับถึง NAV ล่าสุด) ถึงย้อนดูก่อนวันแนะนำ ครบแล้วกราฟเริ่มที่วันแนะนำ
NEW_FUND_LOOKBACK = 31    # กองใหม่แสดงย้อนหลังกี่วัน (ประมาณ 1 เดือน)


def chart_from(v, last):
    if not v:
        return None
    m = re.fullmatch(r"(\d+)([MY])", v)
    if m:
        return last - pd.DateOffset(months=int(m.group(1)) * (12 if m.group(2) == "Y" else 1))
    try:
        return pd.Timestamp(date.fromisoformat(v))
    except ValueError:
        print(f"  ! chart_from อ่านไม่ออก: {v}")
        return None


def load_compare_nav(name):
    """NAV จาก atf/compare/data/f/<กอง>.json (s = วันแรก, dd = ระยะห่างวัน, v = NAV)"""
    p = COMPARE_DIR / f"{slug(name)}.json"
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text())
    except ValueError:
        return None
    if slug(d.get("name") or "") != slug(name) or not d.get("s") or not d.get("v"):
        return None
    days = [pd.Timestamp(d["s"])]
    for k in d.get("dd") or []:
        days.append(days[-1] + pd.Timedelta(days=k))
    return pd.Series(d["v"][:len(days)], index=days[:len(d["v"])], name="nav", dtype=float)


def load_nav(name):
    # ใช้ข้อมูลหน้าเทียบรายกองเป็นหลัก แล้วเติมวันที่ดึงเองจาก SEC (มักใหม่กว่า 1–2 วัน หรือกองที่ไม่อยู่ในรายชื่อนั้น)
    parts = []
    c = load_compare_nav(name)
    if c is not None:
        parts.append(c)
    p = NAV_DIR / f"{slug(name)}.csv"
    if p.exists():
        own = pd.read_csv(p, parse_dates=["date"]).set_index("date")["nav"]
        if len(own):
            parts.append(own)
    if not parts:
        return None
    s = pd.concat(parts)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    if END_DATE:   # ตัดข้อมูลให้จบที่วันที่เลือกตอนกด Run workflow
        s = s[s.index <= pd.Timestamp(END_DATE)]
    return s if len(s) else None


def nav_on_or_before(s: pd.Series, d):
    sub = s[s.index <= pd.Timestamp(d)]
    return float(sub.iloc[-1]) if len(sub) else None


def pct(a, b):
    return None if a is None or b is None or b == 0 else (a / b - 1) * 100


def start_date(s: pd.Series, rec):
    """วันเริ่มต้น = วันแนะนำ ถ้าวันนั้นไม่มี NAV ใช้วันทำการถัดไป (แนะนำ 11/11 ไม่มี NAV → เริ่ม 12/11)"""
    after = s[s.index >= pd.Timestamp(rec)]
    return after.index[0] if len(after) else s.index[-1]


def returns(s: pd.Series, rec):
    last_d = s.index[-1]
    last = float(s.iloc[-1])
    out = {"as_of": last_d.date().isoformat(), "nav": round(last, 4)}
    for k, days in [("1W", 7), ("1M", 30), ("3M", 91), ("6M", 182), ("1Y", 365)]:
        out[k] = pct(last, nav_on_or_before(s, last_d - timedelta(days=days)))
    # ตั้งแต่แนะนำ: เทียบกับ NAV วันเริ่มต้น ให้ตรงกับ 0% บนกราฟ
    out["since_rec"] = pct(last, float(s[start_date(s, rec)])) if rec else None
    return out


def fmt_pct(v):
    return "–" if v is None else f"{v:+.2f}%"


def zigzag(v, th):
    """จุดกลับตัวแบบ ZigZag: นับเป็นจุดกลับตัวเมื่อราคาย้อนจากจุดสุดขั้วเกิน th (สัดส่วน เช่น 0.03 = 3%)"""
    piv, trend, ext = [], 0, 0
    for i in range(1, len(v)):
        if trend == 0:
            if v[i] / v[0] - 1 >= th:
                trend, ext = 1, i
            elif v[i] / v[0] - 1 <= -th:
                trend, ext = -1, i
        elif trend == 1:
            if v[i] > v[ext]:
                ext = i
            elif v[i] / v[ext] - 1 <= -th:
                piv.append(ext)
                trend, ext = -1, i
        else:
            if v[i] < v[ext]:
                ext = i
            elif v[i] / v[ext] - 1 >= th:
                piv.append(ext)
                trend, ext = 1, i
    return piv   # ไม่รวมขาสุดท้ายที่ยังไม่ยืนยัน


def find_levels(s: pd.Series):
    """
    แนวรับ–แนวต้านอัตโนมัติจาก NAV ช่วงที่แสดงบนกราฟ

    1) หาจุดกลับตัวด้วย ZigZag ราคาต้องย้อนเกิน th ถึงจะนับ ช่วยตัดการแกว่งเล็กๆ ทิ้ง
       th ≈ ความผันผวน 1 สัปดาห์ × 2 (ไม่เกิน 30% ของกรอบราคา) จำกัดไว้ที่ 1.5%–6%
    2) จุดที่ราคาห่างกันไม่เกินครึ่งหนึ่งของ th ให้รวมเป็นแนวเดียว (นับจำนวนครั้งที่แตะ)
    3) เลือกแนวที่ใกล้ NAV ล่าสุดที่สุด ฝั่งละ 1 เส้น ถ้าฝั่งไหนไม่มีจุดกลับตัว
       ให้ใช้จุดสูงสุด/ต่ำสุดของช่วงแทน
    """
    v = s.values.astype(float)
    n = len(v)
    if n < 15:
        return []
    r = np.diff(np.log(v))
    rng_pct = (v.max() - v.min()) / v.mean()
    th = float(np.clip(min(2 * r.std() * np.sqrt(5), rng_pct * 0.3), 0.015, 0.06))

    last = v[-1]
    tol = last * th / 2
    pts = sorted((v[i], i) for i in zigzag(v, th) if i > 0)

    clusters = []
    for price, i in pts:
        if clusters and price - clusters[-1]["prices"][0] <= tol:
            clusters[-1]["prices"].append(price)
            clusters[-1]["idx"].append(i)
        else:
            clusters.append({"prices": [price], "idx": [i]})
    levels = [{"nav": float(np.mean(c["prices"])), "touches": len(c["prices"]), "i": max(c["idx"])}
              for c in clusters]

    out = []
    for side, below in (("support", True), ("resistance", False)):
        ok = (lambda x: x < last - tol / 2) if below else (lambda x: x > last + tol / 2)
        cand = [lv for lv in levels if ok(lv["nav"])]
        if not cand:
            i = int(v.argmin() if below else v.argmax())
            if ok(v[i]):
                cand = [{"nav": float(v[i]), "touches": 1, "i": i, "extreme": True}]
        if cand:
            lv = min(cand, key=lambda x: abs(x["nav"] - last))
            out.append({"side": side, "nav": round(lv["nav"], 4), "touches": lv["touches"],
                        "last_touch": s.index[lv["i"]].date().isoformat(),
                        "basis": "low" if lv.get("extreme") and below else
                                 "high" if lv.get("extreme") else "swing"})
    return out


def draw(fund, series: dict, start: pd.Timestamp, path: Path, view_from=None, mark_start=True):
    """start = วันที่เป็น 0% (วันแนะนำ) view_from = วันแรกที่แสดงบนกราฟ (กองที่เพิ่งแนะนำย้อนดูก่อนวันแนะนำได้)"""
    view_from = min(view_from, start) if view_from is not None else start
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7})
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    lines = [(fund["name"], NAVY, 1.4, 4)] + [
        (p, PEERS[i % len(PEERS)], 1.1, 3) for i, p in enumerate(fund["peers"]) if p in series
    ]
    tags, lo, hi, x_end = [], 0.0, 0.0, start
    for name, color, lw, z in lines:
        s = series[name]
        base = nav_on_or_before(s, start) or (float(s[s.index >= start].iloc[0]) if (s.index >= start).any() else None)
        s = s[s.index >= view_from]
        if len(s) < 2 or not base:
            continue
        y = (s / base - 1) * 100
        if view_from < start:
            # ช่วงก่อนวันแนะนำ: เส้นจาง ให้เห็นว่าไม่ได้นับรวมในผลตอบแทน
            pre = y[y.index <= start]
            ax.plot(pre.index, pre.values, color=color, lw=lw * 0.85, zorder=z - 1, alpha=0.35,
                    solid_joinstyle="round")
            y_main = y[y.index >= start]
        else:
            y_main = y
        ax.plot(y_main.index, y_main.values, color=color, lw=lw, zorder=z, solid_joinstyle="round")
        tags.append((float(y.iloc[-1]), color, z))
        lo, hi = min(lo, y.min()), max(hi, y.max())
        x_end = max(x_end, y.index[-1])

    ax.axhline(0, color="#9ca3af", lw=0.7, zorder=2)

    # กรอบ + เส้นตาราง (แนวนอนและแนวตั้ง)
    ax.grid(axis="both", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_color(FRAME)
        sp.set_linewidth(0.8)

    # แกน y ด้านขวา
    ax.yaxis.tick_right()
    # grid ลงเลขกลมเท่านั้น (1/2/5/10…) — กันป้ายปัดเศษผิด เช่น -2.5% แสดงเป็น "-2%"
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(7, steps=[1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v:.0f}%" if abs(v - round(v)) < 1e-9 else f"{v:g}%"))

    # แกน x ปรับตามช่วงเวลา
    span = (x_end - view_from).days
    if span <= 75:
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    elif span <= 200:
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    elif span <= 420:
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 3, 5, 7, 9, 11)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    else:
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(colors=MUTED, length=0, labelsize=6.5, pad=3)
    ax.set_xlim(view_from, x_end)

    rng = (hi - lo) or 1
    ax.set_ylim(lo - rng * 0.06, hi + rng * 0.18)

    # ไม่ใส่ชื่อกองในรูป — หน้าเว็บวาดชื่อกองทับให้เองเมื่อติ๊ก "แสดงชื่อกองบนกราฟ"
    # (ตำแหน่ง/ขนาดเดิม: มุมซ้ายบนของกรอบกราฟ 0.012, 0.975 · 8.5pt ตัวหนา สี NAVY)

    # tag ค่าล่าสุดติดแกนขวา
    for v, color, z in tags:
        ax.annotate(f"{v:+.2f}%", xy=(1, v), xycoords=("axes fraction", "data"),
                    xytext=(4, 0), textcoords="offset points", ha="left", va="center",
                    fontsize=7, fontweight="bold", color="white", annotation_clip=False, zorder=10 + z,
                    bbox=dict(boxstyle="round,pad=0.35,rounding_size=0.25", fc=color, ec="none"))

    # จุดเริ่ม (วันแนะนำ) + ป้ายวันที่ใต้แกนซ้ายสุด
    ax.plot([start], [0], marker="o", ms=3.2, color=NAVY, mec="white", mew=0.8,
            zorder=6, clip_on=False)
    lbl = f"{start.day} {start:%b %Y}"
    if view_from < start:   # ย้อนดูก่อนวันแนะนำ: ขีดเส้นตั้งที่วันแนะนำ ป้ายวันที่อยู่ใต้เส้นนั้น
        ax.axvline(start, color=NAVY, lw=0.8, ls=(0, (4, 3)), zorder=3)
        ax.axvspan(view_from, start, color="#f1f2f5", lw=0, zorder=0.5)
    start_txt = ax.annotate(lbl, xy=(start, 0), xycoords=("data", "axes fraction"), xytext=(0, -3),
                            textcoords="offset points", ha="left" if view_from >= start else "center", va="top",
                            fontsize=6.5, fontweight="bold" if mark_start else "normal",
                            color=NAVY if mark_start else MUTED, annotation_clip=False)

    # ซ่อนเฉพาะตัวเลขแกนที่ทับ tag / ป้ายวันแนะนำจริงๆ
    fig.subplots_adjust(left=0.015, right=0.90, top=0.97, bottom=0.10)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    tag_boxes = [c.get_bbox_patch().get_window_extent(r) for c in ax.texts if c.get_bbox_patch()]
    for t in ax.get_yticklabels():
        bb = t.get_window_extent(r).expanded(1.0, 1.3)
        if any(bb.overlaps(b) for b in tag_boxes):
            t.set_visible(False)
    sb = start_txt.get_window_extent(r).expanded(1.6, 1.0)
    for t in ax.get_xticklabels():
        if t.get_text() and t.get_window_extent(r).overlaps(sb):
            t.set_visible(False)

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white")

    # ตำแหน่งกรอบกราฟในรูป (สัดส่วน 0–1 นับจากซ้ายล่าง) + ช่วงแกน y
    # หน้าเว็บใช้แปลงตำแหน่งเมาส์ ↔ % ↔ NAV เพื่อวาดเส้นแนวรับแนวต้านทับรูปให้ตรง
    pos = ax.get_position()
    ymin, ymax = ax.get_ylim()
    plt.close(fig)
    return {"left": round(pos.x0, 5), "right": round(pos.x1, 5),
            "bottom": round(pos.y0, 5), "top": round(pos.y1, 5),
            "ymin": round(ymin, 5), "ymax": round(ymax, 5)}


def chart_entry(f, series, today, suffix=""):
    """กราฟ + ตัวเลขของกองหนึ่ง จาก series ที่ให้มา (suffix "-prev" = ชุด NAV ก่อนหน้า 1 วัน)"""
    e = {}
    # เริ่มกราฟที่ NAV วันแนะนำ ถ้าวันนั้นไม่มี NAV ใช้วันทำการถัดไป
    # ถ้ายังไม่มี NAV ตั้งแต่วันแนะนำ (เพิ่งแนะนำ) ใช้ NAV ล่าสุดที่มีไปก่อน
    s0 = series[f["name"]]
    if f["rec"]:
        start = start_date(s0, f["rec"])
    else:
        start = max(pd.Timestamp(today - timedelta(days=LOOKBACK_DAYS)), s0.index[0])
    view_from = start
    chart_start = start   # วันที่เป็น 0% บนกราฟ
    # chart_from ใน funds.csv: เลือกช่วงกราฟเอง 3M 6M 1Y 2Y 3Y (นับย้อนจาก NAV ล่าสุด) หรือวันที่ YYYY-MM-DD
    cf = chart_from(f["chart_from"], s0.index[-1])
    if cf is not None:
        view_from = min(start, cf)
    elif f["rec"] and (s0.index[-1] - pd.Timestamp(f["rec"])).days < NEW_FUND_DAYS:
        # เพิ่งแนะนำ: กราฟปกติย้อนหลัง 1 เดือนจาก NAV ล่าสุด (0% ที่ต้นกราฟ ไม่มีเส้นวันแนะนำ)
        # แนะนำครบ NEW_FUND_DAYS แล้วค่อยเปลี่ยนเป็นกราฟตั้งแต่วันแนะนำ
        win = s0[s0.index >= s0.index[-1] - pd.Timedelta(days=NEW_FUND_LOOKBACK)]
        chart_start = view_from = win.index[0]
    view_from = max(view_from, s0.index[0])
    img = f"charts/{slug(f['name'])}{suffix}.png"
    # mark_start=False: ต้นกราฟไม่ใช่วันแนะนำ ไม่เน้นวันที่ตรงนั้น
    e["axes"] = draw(f, series, chart_start, OUT / img, view_from, mark_start=chart_start == start)
    if chart_start != start:   # 0% บนกราฟไม่ใช่วันแนะนำ: หน้าเว็บใช้ค่านี้แปลง % ↔ NAV ของเส้นแนวรับแนวต้าน
        e["chart_base_nav"] = round(float(s0[s0.index <= chart_start].iloc[-1]), 4)
    shown = s0[s0.index >= view_from]
    base_s = s0[s0.index <= start]
    e["base_nav"] = round(float(base_s.iloc[-1]), 4)    # NAV ที่ 0% บนกราฟ
    e["base_date"] = base_s.index[-1].date().isoformat()  # วันของ NAV เริ่มต้น (อาจเป็นวันทำการก่อนวันแนะนำ)
    e["last_nav"] = round(float(shown.iloc[-1]), 4)
    e["levels"] = find_levels(shown)
    e["image"] = img
    # เวอร์ชันรูปจากเนื้อไฟล์ — รูปเปลี่ยนเมื่อไร URL เปลี่ยน เบราว์เซอร์จะไม่ใช้รูปเก่าจาก cache
    e["image_ver"] = hashlib.md5((OUT / img).read_bytes()).hexdigest()[:10]
    e["returns"] = returns(series[f["name"]], f["rec"])
    print(f"chart {f['name']}{suffix}: NAV {e['returns']['as_of']} since rec {fmt_pct(e['returns']['since_rec'])}")
    return e


def main():
    funds = read_funds()
    report_p = ROOT / "data" / "fetch_report.json"
    report = json.loads(report_p.read_text()) if report_p.exists() else {"funds": {}, "missing": {}}
    today = END_DATE or date.today()

    CHARTS.mkdir(parents=True, exist_ok=True)
    for old in CHARTS.glob("*.png"):
        old.unlink()

    out = {"updated": date.today().isoformat(), "funds": []}
    for f in funds:
        series = {}
        for n in [f["name"], *f["peers"]]:
            s = load_nav(n)
            if s is not None:
                series[n] = s
        entry = {
            "name": f["name"],
            "recommend_date": f["rec"].isoformat() if f["rec"] else None,
            "peers": [p for p in f["peers"] if p in series],
            "missing": {n: report.get("missing", {}).get(n, "ยังไม่มีข้อมูล NAV")
                        for n in [f["name"], *f["peers"]] if n not in series},
            "warnings": [f"{n}: {report['funds'][n]['warning']}" for n in [f["name"], *f["peers"]]
                         if report.get("funds", {}).get(n, {}).get("warning")],
            "info": report.get("funds", {}).get(f["name"], {}),
        }
        if f["name"] in series:
            entry.update(chart_entry(f, series, today))
            # ชุดสำรอง: ตัด NAV วันล่าสุดของกองนี้ออกทีละวัน (prev = ก่อนหน้า 1 วัน prev2 = 2 วัน)
            # ให้หน้าเว็บเลือกใช้ได้เมื่อไฟล์หลักยังไม่มี NAV วันล่าสุด
            cur = series
            for key in ("prev", "prev2"):
                last = cur[f["name"]].index[-1]
                cur = {n: v[v.index < last] for n, v in cur.items()}
                cur = {n: v for n, v in cur.items() if len(v) >= 2}
                if f["name"] not in cur:
                    break
                entry[key] = chart_entry(f, cur, today, "-" + key)
        out["funds"].append(entry)

    (OUT / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

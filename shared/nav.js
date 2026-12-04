/* แถบนำทางด้านบนของทุกหน้า: โลโก้ UTFIT › หมวด › เครื่องมือ + ลิงก์หมวด
   ใช้: <script src="../../shared/nav.js" data-section="atf" data-title="ชื่อเครื่องมือ"></script> */
(() => {
  // ธีม: light (ค่าเริ่มต้น) / dark — จำไว้ในเบราว์เซอร์
  const THEME_KEY = "utfit-theme";
  // ตอนนี้ใช้ธีมสว่างอย่างเดียว (ธีมมืดยังไม่ครอบคลุมหน้าเครื่องมือ) เปลี่ยนเป็น true เพื่อเปิดปุ่มสลับธีมอีกครั้ง
  const DARK_MODE = false;
  let theme = "light"; if (DARK_MODE) { try { theme = localStorage.getItem(THEME_KEY) || "light"; } catch (e) {} }
  const applyTheme = (t) => { document.documentElement.dataset.theme = t; };
  const me = document.currentScript;
  // หน้าเครื่องมือใช้ธีมสว่างเสมอ (กราฟและไฟล์รายงานเป็นพื้นขาว)
  if (me.dataset.tool) { document.documentElement.dataset.tool = me.dataset.tool; theme = "light"; }
  applyTheme(theme);
  const root = me.src.replace(/shared\/nav\.js.*$/, "");
  const SECT = { atf: ["Auto Top Funds", "atf/"], funds: ["รายกองทุน", "funds/"] };
  const secKey = me.dataset.section, sec = SECT[secKey], title = me.dataset.title;
  const st = document.createElement("style");
  st.textContent = `
  .utfit-nav{--n-bg:#ffffff;--n-ln:#e7e9f2;--n-tx:#0f1a3c;--n-tx2:#4a5272;--n-mu:#868ca6;--n-hov:#eef1f8;--n-on:#0f1a3c;--n-ontx:#fff;--n-mark:#0f1a3c}
  html[data-theme=dark] .utfit-nav{--n-bg:#070d1f;--n-ln:#1b2b4f;--n-tx:#eef3ff;--n-tx2:#c2cce6;--n-mu:#8a97b8;--n-hov:#122347;--n-on:#182c58;--n-ontx:#fff;--n-mark:#2f7bff}
  .utfit-nav{position:sticky;top:0;z-index:60;background:var(--n-bg);border-bottom:1px solid var(--n-ln);
    font:500 14.5px/1 "BLS Text","Anuphan","IBM Plex Sans Thai",system-ui,sans-serif;color:var(--n-tx)}
  .utfit-nav .in{max-width:1120px;margin:0 auto;padding:0 24px;height:60px;display:flex;align-items:center;gap:10px;white-space:nowrap}
  .utfit-nav a{color:inherit;text-decoration:none}
  .utfit-nav .logo{display:flex;align-items:center;gap:9px;font:700 18px/1 "BLS Bold","Anuphan",sans-serif;letter-spacing:.01em}
  .utfit-nav .mark{width:28px;height:28px;border-radius:9px;background:var(--n-mark);color:#fff;display:grid;place-items:center;font-size:14px}
  .utfit-nav .sep{color:var(--n-ln)}
  .utfit-nav .crumb{color:var(--n-mu);overflow:hidden;text-overflow:ellipsis}
  .utfit-nav a.crumb:hover{color:var(--n-tx)}
  .utfit-nav .cur{color:var(--n-tx);font-weight:600;overflow:hidden;text-overflow:ellipsis}
  .utfit-nav .links{margin-left:auto;display:flex;align-items:center;gap:4px}
  .utfit-nav .links a{padding:9px 14px;border-radius:99px;color:var(--n-tx2);transition:background .15s,color .15s}
  .utfit-nav .links a:hover{background:var(--n-hov);color:var(--n-tx)}
  .utfit-nav .links a.on{color:var(--n-ontx);font-weight:600;background:var(--n-on)}
  .utfit-nav .theme{margin-left:6px;width:38px;height:38px;border-radius:50%;border:1px solid var(--n-ln);background:none;color:var(--n-tx);display:grid;place-items:center;cursor:pointer}
  .utfit-nav .theme:hover{background:var(--n-hov)}
  .utfit-nav .theme svg{width:18px;height:18px}
  .utfit-nav .home-only{display:none}
  @media (max-width:720px){.utfit-nav .links a{display:none}}
  .utfit-nav .back{display:inline-flex;align-items:center;gap:6px;height:36px;padding:0 12px 0 9px;margin-right:6px;border:1px solid var(--n-ln);border-radius:11px;color:var(--n-tx2);font-size:14px;transition:background .15s,color .15s}
  .utfit-nav .back:hover{background:var(--n-hov);color:var(--n-tx)}
  @media (max-width:720px){.utfit-nav .back span{display:none}.utfit-nav .back{padding:0 9px}}
  @media print{.utfit-nav{display:none}}`;
  document.head.appendChild(st);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // ปุ่มย้อนกลับ (ทุกหน้ายกเว้นหน้าแรก): กลับหน้าก่อนหน้าในเว็บนี้ ถ้าเปิดมาจากที่อื่นให้ไปหน้าหมวด/หน้าแรก
  const up = sec && title ? root + sec[1] : root;
  const backBtn = sec ? `<a class="back" href="${up}" title="ย้อนกลับ" aria-label="ย้อนกลับ"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"/><path d="m11 18-6-6 6-6"/></svg><span>ย้อนกลับ</span></a>` : "";
  const parts = [backBtn + `<a class="logo" href="${root}" title="หน้าแรก"><span class="mark"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 10.5 12 3.5l8.5 7"/><path d="M5.5 9v10.5h4.5v-6h4v6h4.5V9"/></svg></span>UTFIT</a>`];
  if (sec && title) parts.push(`<span class="sep">/</span><a class="crumb" href="${root}${sec[1]}">${esc(sec[0])}</a>`);
  if (title) parts.push(`<span class="sep">/</span><span class="cur">${esc(title)}</span>`);
  const ICON = { light: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10Z"/></svg>', dark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>' };
  const themeBtn = title || !DARK_MODE ? "" : `<button class="theme" type="button" aria-label="สลับธีมสว่าง/มืด">${ICON[theme] || ICON.light}</button>`;
  // หน้าแรก: ปุ่มธีมอย่างเดียว · หน้าหมวด: ลิงก์หมวด + ปุ่มธีม · หน้าเครื่องมือ: ไม่มีฝั่งขวา (ใช้ลำดับหน้าทางซ้าย)
  const catLinks = sec && !title ? Object.entries(SECT).map(([k, [n, p]]) => `<a href="${root}${p}"${k === secKey ? ' class="on"' : ""}>${esc(n)}</a>`).join("") : "";
  if (catLinks || themeBtn) parts.push(`<span class="links">${catLinks}${themeBtn}</span>`);
  const bar = document.createElement("nav");
  bar.className = "utfit-nav"; bar.setAttribute("aria-label", "เมนู UTFIT");
  bar.innerHTML = `<div class="in">${parts.join("")}</div>`;
  const bb = bar.querySelector(".back");
  if (bb) bb.onclick = (e) => {
    let same = false; try { same = !!document.referrer && new URL(document.referrer).origin === location.origin && document.referrer.startsWith(root); } catch (err) {}
    if (same && history.length > 1) { e.preventDefault(); history.back(); }
  };
  const tb = bar.querySelector(".theme");
  if (tb) tb.onclick = () => {
    theme = theme === "dark" ? "light" : "dark";
    applyTheme(theme); tb.innerHTML = ICON[theme];
    try { localStorage.setItem(THEME_KEY, theme); } catch (e) {}
  };
  if (!document.querySelector('link[rel="icon"]')) {
    const ic = document.createElement("link"); ic.rel = "icon"; ic.type = "image/svg+xml";
    ic.href = "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="9" fill="#0f1a3c"/><g fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7 15 16 7.5l9 7.5"/><path d="M9.5 13.5V25h5v-6.5h3V25h5V13.5"/></g></svg>');
    document.head.appendChild(ic);
  }
  const put = () => { document.body.prepend(bar); showUpdates(); };
  document.body ? put() : document.addEventListener("DOMContentLoaded", put);

  // แถบ "อัปเดตล่าสุด" ใต้หัวข้อหน้า: ข้อความอยู่ใน shared/updates.json (แก้บน GitHub ได้) โชว์ตามวันที่แล้วหายเอง
  function showUpdates() {
    if (window.top !== window) return;   // หน้าที่ถูกเปิดใน iframe ของหน้าอื่น ไม่ต้องโชว์ซ้ำ
    const page = location.pathname.slice(new URL(root).pathname.length).replace(/index\.html$/, "").replace(/\/+$/, "") || "home";
    fetch(root + "shared/updates.json?v=" + Date.now()).then(r => r.ok ? r.json() : null).then(cfg => {
      const now = Date.now(), TH = ["ม.ค.","ก.พ.","มี.ค.","เม.ย.","พ.ค.","มิ.ย.","ก.ค.","ส.ค.","ก.ย.","ต.ค.","พ.ย.","ธ.ค."];
      const list = (cfg?.updates || []).filter(u => {
        const t0 = new Date(u.date + "T00:00:00+07:00").getTime();
        const pages = [].concat(u.pages || "all").map(p => String(p).replace(/^\/+|\/+$/g, ""));
        return u.text && t0 <= now && now < t0 + (+u.days || 7) * 864e5 && (pages.includes("all") || pages.includes(page));
      }).sort((a, b) => String(b.date).localeCompare(String(a.date)));
      if (!list.length) return;
      const css = document.createElement("style");
      css.textContent = `.utfit-upd{display:flex;flex-direction:column;gap:6px;margin:12px 0 4px;max-width:100%}
      .utfit-upd p{display:inline-flex;align-items:baseline;gap:10px;align-self:flex-start;margin:0;padding:8px 14px;border-radius:8px;background:#fbf4e2;border-left:3px solid #b8892b;color:#2b2414;opacity:1;font:400 14px/1.5 "BLS Text","Anuphan","IBM Plex Sans Thai",system-ui,sans-serif}
      .utfit-upd b{color:#8a6414;font-weight:700;white-space:nowrap}
      .utfit-upd span{color:#8c7d5a;white-space:nowrap;margin-left:auto}
      @media print{.utfit-upd{display:none}}`;
      document.head.appendChild(css);
      const box = document.createElement("div"); box.className = "utfit-upd";
      box.innerHTML = list.map(u => { const [y, m, d] = u.date.split("-"); return `<p><b>อัปเดตล่าสุด</b>${esc(u.text)}<span>${+d} ${TH[+m - 1]} ${(+y + 543) % 100}</span></p>`; }).join("");
      // วางใต้หัวข้อหน้า (h1 และบรรทัดข้อมูลใต้หัวข้อ) ถ้าหัวข้ออยู่ในแถวเดียวกับของอื่น วางต่อท้ายแถวนั้น
      const h1 = document.querySelector("h1");
      if (!h1) { bar.after(box); return; }
      let at = h1; while (at.nextElementSibling && /asof|sub|lead|desc/i.test(at.nextElementSibling.className) && at.nextElementSibling.tagName !== "DIV") at = at.nextElementSibling;
      if (h1.nextElementSibling?.id === "asof") at = h1.nextElementSibling;
      const par = at.parentElement;
      if (par && getComputedStyle(par).display.includes("flex") && getComputedStyle(par).flexDirection !== "column") par.after(box); else at.after(box);
    }).catch(() => {});
  }
})();

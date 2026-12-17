/* ไฟล์ Model Performance (Tableau) ที่อัปโหลดครั้งเดียว ใช้ร่วมกันทุกเครื่องมือในหมวด Auto Top Funds
   เก็บใน IndexedDB ของเบราว์เซอร์เครื่องนั้นเท่านั้น ไม่ถูกส่งขึ้นเว็บ จำไว้จนกว่าจะอัปโหลดไฟล์ใหม่หรือกดล้าง */
window.UTFIT_ATF = (() => {
  const DB = "utfit", OS = "kv", KEY = "atf-file";
  const open = () => new Promise((ok, no) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(OS);
    r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error);
  });
  async function run(mode, fn) {
    const db = await open();
    return new Promise((ok, no) => {
      const t = db.transaction(OS, mode), req = fn(t.objectStore(OS));
      t.oncomplete = () => { db.close(); ok(req && req.result); };
      t.onerror = () => { db.close(); no(t.error); };
    });
  }

  /* ---------- ไฟล์จาก Tableau ภาษาไทย: แปลงให้เป็นรูปแบบเดียวกับไฟล์ภาษาอังกฤษก่อนเก็บ ทุกเครื่องมือจึงอ่านได้เหมือนเดิม
     รองรับ: UTF-16 (ไฟล์ Crosstab) คั่นด้วย tab หรือ ; ชื่อคอลัมน์ไทย เดือนไทย ปี พ.ศ. และเลขไทย */
  const TH_DIGIT = /[๐-๙]/g, thDigit = (s) => s.replace(TH_DIGIT, (c) => String(c.charCodeAt(0) - 0x0E50));
  const TH_MON = [["มกราคม", "ม.ค."], ["กุมภาพันธ์", "ก.พ."], ["มีนาคม", "มี.ค."], ["เมษายน", "เม.ย."], ["พฤษภาคม", "พ.ค."], ["มิถุนายน", "มิ.ย."],
                  ["กรกฎาคม", "ก.ค."], ["สิงหาคม", "ส.ค."], ["กันยายน", "ก.ย."], ["ตุลาคม", "ต.ค."], ["พฤศจิกายน", "พ.ย."], ["ธันวาคม", "ธ.ค."]];
  const thMonth = (w) => { w = w.replace(/\s/g, ""); const n = w.replace(/\./g, ""); return TH_MON.findIndex(([f, a]) => w === f || w === a || n === a.replace(/\./g, "") || (n.length >= 3 && f.startsWith(n))) + 1; };
  const pad = (n) => String(n).padStart(2, "0");
  const ce = (y) => { if (y < 100) y += y > 50 ? 2500 : 2000; return y > 2400 ? y - 543 : y; };   // 62 = 2562 = 2019
  function thaiDate(raw) {                       // คืน yyyy-mm-dd หรือ null (ไม่ใช่วันที่แบบไทย ให้ตัวอ่านเดิมจัดการ)
    const s = thDigit(String(raw).trim()).replace(/^"|"$/g, "");
    let x;
    if ((x = s.match(/^(\d{1,2})\s*([ก-๛.]+)\s*(\d{2,4})/))) { const m = thMonth(x[2]); if (m) return `${ce(+x[3])}-${pad(m)}-${pad(+x[1])}`; }
    if ((x = s.match(/^([ก-๛.]+)\s*(\d{1,2}),?\s*(\d{2,4})/))) { const m = thMonth(x[1]); if (m) return `${ce(+x[3])}-${pad(m)}-${pad(+x[2])}`; }
    if ((x = s.match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})/)) && +x[3] > 2400) return `${+x[3] - 543}-${pad(+x[2])}-${pad(+x[1])}`;   // ไทยเรียง วัน/เดือน/พ.ศ.
    if ((x = s.match(/^(\d{4})[/.-](\d{1,2})[/.-](\d{1,2})/)) && +x[1] > 2400) return `${+x[1] - 543}-${pad(+x[2])}-${pad(+x[3])}`;
    return null;
  }
  function splitRows(text, d) {
    const out = []; let row = [], cur = "", q = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (q) { if (ch === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; }
      else if (ch === '"') q = true;
      else if (ch === d) { row.push(cur.trim()); cur = ""; }
      else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; row.push(cur.trim()); if (row.some(Boolean)) out.push(row); row = []; cur = ""; }
      else cur += ch;
    }
    row.push(cur.trim()); if (row.some(Boolean)) out.push(row);
    return out;
  }
  function normalize(text) {
    if (typeof text !== "string") return text;
    text = text.replace(/^﻿/, "").replace(/\u0000/g, "");
    const nl = text.search(/\r?\n/), first = text.slice(0, nl < 0 ? 4000 : nl);
    const delim = [",", "\t", ";"].sort((a, b) => first.split(b).length - first.split(a).length)[0];
    if (delim === "," && !/[฀-๿]/.test(text.slice(0, 20000))) return text;          // ไฟล์ภาษาอังกฤษปกติ ไม่แตะ
    const rows = splitRows(text, delim); if (rows.length < 2) return text;
    const head = rows[0].map(h => thDigit(h));
    const lo = head.map(h => h.toLowerCase());
    const has = (re) => lo.findIndex(h => re.test(h));
    let iM = lo.indexOf("model name"); if (iM < 0) iM = has(/model|โมเดล|พอร์ต/);
    let iD = lo.indexOf("day of date"); if (iD < 0) iD = lo.indexOf("date"); if (iD < 0) iD = has(/date|วันที่|^วัน/);
    let iV = has(/difference|ความแตกต่าง|ผลต่าง|เปลี่ยนแปลง/);
    if (iV < 0) iV = head.findIndex((h, i) => i !== iM && i !== iD && rows.slice(1, 30).some(r => /%/.test(r[i] || "")));
    if (iM >= 0) head[iM] = "Model Name";
    if (iD >= 0) head[iD] = "Day of Date";
    if (iV >= 0) head[iV] = "% Difference in port_value";
    const q = (c) => /[",\n]/.test(c) ? `"${c.replace(/"/g, '""')}"` : c;
    const body = rows.slice(1).map(r => r.map((c, i) => {
      c = thDigit(c);
      if (i === iV) c = c.replace(/\s/g, "").replace(/^−/, "-");
      else c = thaiDate(c) || c;   // every date column (the tools read "date" before "Day of Date"): 1/9/2565 → 2022-09-01
      return q(c);
    }).join(","));
    return [head.map(q).join(","), ...body].join("\n");
  }
  function decode(buf) {
    const b = new Uint8Array(buf);
    if (b[0] === 0xFF && b[1] === 0xFE) return new TextDecoder("utf-16le").decode(b.subarray(2));
    if (b[0] === 0xFE && b[1] === 0xFF) return new TextDecoder("utf-16be").decode(b.subarray(2));
    let z = 0; for (let i = 1; i < Math.min(b.length, 400); i += 2) if (b[i] === 0) z++;
    if (z > 50) return new TextDecoder("utf-16le").decode(b);
    const u = new TextDecoder("utf-8").decode(b);
    return u.includes("�") && !/[฀-๿]/.test(u) ? new TextDecoder("windows-874").decode(b) : u;   // ไฟล์ไทยแบบเก่า (TIS-620)
  }
  const listeners = [];
  return {
    /** {text, name, savedAt(ms)} หรือ null */
    async get() {
      try { const o = (await run("readonly", s => s.get(KEY))) || null; if (o) o.text = normalize(o.text); return o; } catch (e) { return null; }
    },
    async set(text, name) {
      const o = { text: normalize(text), name, savedAt: Date.now() };
      try { await run("readwrite", s => s.put(o, KEY)); } catch (e) {}
      listeners.forEach(f => f(o)); return o;
    },
    async clear() { try { await run("readwrite", s => s.delete(KEY)); } catch (e) {} listeners.forEach(f => f(null)); },
    onChange(f) { listeners.push(f); },
    /** อ่านไฟล์ที่อัปโหลด (UTF-8/UTF-16/TIS-620) แล้วแปลงไฟล์ภาษาไทยให้เป็นรูปแบบภาษาอังกฤษ */
    async readFile(file) { return normalize(decode(await file.arrayBuffer())); },
    normalize,
  };
})();

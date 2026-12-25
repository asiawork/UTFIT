# UTFIT

เว็บรวมเครื่องมือของทีม Mutual Fund (ใช้ในทีมเท่านั้น) — GitHub Pages: https://asiawork.github.io/UTFIT/

## วิธีทำงาน
- แก้แล้ว push ขึ้น main ได้เลย commit ด้วยชื่อ `asiawork` อีเมล `asiawork@users.noreply.github.com`
- ก่อนส่งงาน เปิดหน้าดูจริงทุกครั้ง (เปิด local server แล้วแคปหน้าจอเช็ก) ถ้ามีดาวน์โหลด PowerPoint/PDF ให้ลองสร้างไฟล์ดูด้วย
- ไลบรารีจาก CDN (pptxgenjs, html-to-image) อาจโหลดไม่ได้ในเครื่องที่ทดสอบ ให้ติดตั้งผ่าน npm แล้ว route แทนตอนทดสอบ

## โครงสร้าง
- `index.html` หน้าแรก 2 หมวด
- `atf/` หมวด Auto Top Funds: อัปโหลดไฟล์ Model Performance ครั้งเดียวใช้ทุกเครื่องมือในหมวด (`shared/atf-store.js`, IndexedDB)
  - `atf/wealthplan/` Wealth Solution Plan
  - `atf/wealthplan/monthly/` รายงานประจำเดือน (ใช้คนเดียว ห้ามใส่ลิงก์จากหน้าอื่น) ใช้โค้ดของ wealthplan ผ่าน `window.WPAPI` ใน iframe
  - `atf/wealthplan/rebound/` Rebound after Drawdown (แผน 1-5 และ 8 โมเดล) ใช้ `WPAPI.reboundPage` ใน iframe โค้ดวาดอยู่ที่ `reboundInto` ใน wealthplan ใช้ร่วมกับ section ท้ายหน้าผลลัพธ์
  - `atf/compare/` Auto Top Funds vs รายกอง
  - `atf/cashbalance/` FIXEDSP & Cash Balance (เงินพักรอซื้อหุ้น แบ่งไป FIXEDSP) รายงานใช้แม่แบบ Ver. SP Only ของ compare ผ่าน `window.CMPAPI` ใน iframe แทรกหน้า 2–3
  - `atf/aumcard/` รูปสรุป AUM และ Net Cash (หน้าซ่อน ห้ามใส่ลิงก์จากหน้าอื่น) วางข้อความแล้วได้รูป หรืออ่านจากรูป Tableau ในเบราว์เซอร์ ห้ามใส่ตัวเลขจริงไว้ใน repo ตัวเลขเก็บใน localStorage
- `funds/` หมวดรายกองทุน (ข้อมูล SEC): `funds/weekly/` กราฟ Weekly, `funds/masterfund/` ค้นหาด้วย Master Fund, `funds/category/` Fund Type (แท็บ "ปัจจุบัน" ใช้ `current.json` จากไฟล์ Fund_type ของทีม แท็บ "แนวทางปรับ" `#plan` ใช้ `data.json` จาก `pipelines/benchmark/`), `funds/ipo/` กองทุน IPO (`pipelines/ipo/fetch_ipo.py` ทุกวัน ช่วงเสนอขายจาก SEC ถ้าไม่มีอ่านจาก PDF หนังสือชี้ชวน)
- `shared/` nav, สไตล์ร่วม (`utfit.css`, `tool-theme.css`), ไอคอน (`ui.js`), รูปตัวอย่าง (`previews/`)
- `pipelines/` + `.github/workflows/` ดึงข้อมูล SEC Open API (secret `SEC_API_KEY`)

## ดีไซน์และข้อความ
- ธีมสว่างอย่างเดียว สีหลักกรมท่าเข้ม `#0f1a3c` ไม่เอาเอฟเฟกต์ดู AI (glow, glass, gradient เยอะ)
- ข้อความบนเว็บ: ไม่ใช้ "·" คั่น ไม่เขียนลิสต์คั่นด้วยจุลภาค ไม่เขียนบอกผู้ใช้ว่าให้กดตรงไหน
- สไลด์/PowerPoint ใช้ฟอนต์ `BLS ExtraBold` (หัวข้อใหญ่), `BLS Bold`, `BLS Text`, `BLS Text Bold` ห้ามกดตัวหนา (bold) ซ้ำ ให้เลือกฟอนต์ตามน้ำหนักแทน
- ไฟล์ Model Performance ของจริงห้ามขึ้น repo ภาพตัวอย่างห้ามใช้ข้อมูลจริงของโมเดล

## หมายเหตุ
- ช่องที่ขึ้น "—" บนสไลด์ (เช่นแผน 3 Median Drawdown/Recovery Period) ไม่ใช่บั๊ก จะหายเมื่อโหลดข้อมูลเข้ามาแล้ว
- รายงานประจำเดือน: PowerPoint เรียง section TH (ไทย กรมท่า) › EN (อังกฤษ กรมท่า) › P (ไทย ขาว) › ENP (อังกฤษ ขาว) pie แบบกรมท่าห้ามมีสีทอง ชื่อแผนบนหัวสไลด์กรมท่าเป็นตัวหนังสือไล่สีซ้ายไปขวา ขาวไปทอง (ใน PowerPoint แก้ XML หลังสร้างผ่าน `goldTextGradient`) แบบพื้นขาวไม่ใช้ gradient ช่วงข้อมูลเริ่ม 1 เม.ย. 2019 (SLIDE_PERIOD.start) วันสิ้นสุดเลือกได้ ค่าเริ่มต้นเป็นสิ้นเดือนล่าสุดที่จบแล้ว ทีมเอาไฟล์ไปเติมตัวเลขต่อด้วย Power Automate จึงวาง pie ป้าย % ชื่อโมเดล legend และสีตามไฟล์ต้นฉบับ Private Exclusive Wealth Solution Plan.pptx (`REP_LAYOUT` `REP_COL` ใน wealthplan, XML กราฟเขียนใหม่ใน `repChartXML`) ห้ามขยับพิกัดเหล่านี้ ปุ่มที่สอง "พื้นขาว 10 ล้านบาท" ได้เฉพาะ P กับ ENP ใส่ 10 กลางวงและ (บาท) ใต้ป้าย % ของแต่ละโมเดล และต่อท้ายด้วยหน้ารายละเอียดแผน 4 พื้นขาว section "P Plan 4" "ENP Plan 4" ปุ่ม "หน้าพอร์ต PowerPoint" มีแค่สไลด์พอร์ต 20 หน้า ปุ่ม "Return & Drawdown PowerPoint" เป็นไฟล์แยกของหน้ารายละเอียดทุกแผน section ละแผน "Plan 1"–"Plan 5" ในแต่ละแผนเรียง TH EN P ENP (ผลตอบแทน Drawdown ระยะเวลาถือครอง แบบกรมท่าใช้หัวกล่องทองและชื่อแผนไล่สีเหมือนหน้าพอร์ต หัวข้อสั้นแค่ "ผลตอบแทน: Wealth Plan 4" `detailSlideHTML` `addDetailSlide`) ข้อความและตารางแก้ได้ กราฟเป็นรูป หน้า wealthplan หลักใช้หน้าแบบเดียวกันใน PDF และ PowerPoint (ภาษาไทย ผ่าน `withDetailSlide`)

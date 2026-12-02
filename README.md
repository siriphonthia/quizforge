# QuizForge — AI Educational Quiz & Assignment Generator (IT232 หัวข้อ 21)

## รันบนเครื่อง
    pip install -r requirements.txt
    streamlit run app.py
ขอ API key ที่ https://aistudio.google.com แล้ววางในแถบด้านซ้าย

## ทำเป็นลิงก์ส่งอาจารย์ (Streamlit Community Cloud)
1. อัปโหลดโฟลเดอร์นี้ขึ้น GitHub (ห้ามใส่ API key ในโค้ด)
2. share.streamlit.io > New app > เลือก repo และ app.py
3. ถ้าใส่ GEMINI_API_KEY ใน Secrets ทุกคนที่เปิดลิงก์จะใช้โควตาของคุณ ควรจำกัดผู้เข้าถึง หรือให้กรอก key เอง

## ทดสอบตรรกะ (ไม่ใช้ API)
    python -m unittest -v

## วิธีเก็บผลสำหรับ System Validation
1. เลือกสไลด์จริง 3 บท บทละ 10 ข้อ (รวม 30 ข้อ)
2. จับเวลาออกข้อสอบเอง 1 ชุด และจับเวลาใช้ระบบจนตรวจเสร็จ
3. ให้ผู้รู้เนื้อหาตรวจทุกข้อในแท็บ ② แล้วดาวน์โหลด CSV ทุกบท
4. ให้ผู้ทดลองใช้ 5-10 คนให้คะแนนความพึงพอใจ 1-5

## ข้อจำกัด
- AI ผู้ตรวจใช้โมเดลตระกูลเดียวกัน อาจผิดพร้อมกันได้ อาจารย์ต้องตรวจก่อนใช้จริง
- PDF ไม่เกิน 15 MB ถ้าเป็น PowerPoint ให้บันทึกเป็น PDF ก่อน
- โควตาและชื่อโมเดลของ Gemini เปลี่ยนได้ แก้รายชื่อใน core.py (MODELS)

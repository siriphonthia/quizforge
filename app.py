import os, time
import streamlit as st
import core

st.set_page_config(page_title="QuizForge", page_icon="📝", layout="wide")
ss = st.session_state
VERDICTS = ["ยังไม่ตรวจ", "ใช้ได้ทันที", "แก้ก่อนใช้", "ทิ้ง"]

st.title("📝 QuizForge: ผู้ช่วยอาจารย์ออกข้อสอบจาก PDF")
st.caption("อัปโหลด → AI วิเคราะห์ → สร้าง → AI ตรวจแบบไม่เห็นเฉลย → อาจารย์อนุมัติ → ส่งออก")

def secret_key():
    try:
        return st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        return ""

with st.sidebar:
    st.header("ตั้งค่า")
    typed = st.text_input("Gemini API key", type="password", help="ขอได้ที่ aistudio.google.com")
    api_key, source = "", ""
    for value, name in ((typed, "ช่อง API key ด้านบน"), (os.getenv("GEMINI_API_KEY", ""), "ตัวแปรระบบ GEMINI_API_KEY"),
                        (secret_key(), "Secrets")):
        if str(value).strip():
            api_key, source = str(value).strip(), name
            break
    if api_key and not core.valid_key(api_key):
        st.error(f"key ใน{source} ไม่ถูกต้อง: มีตัวอักษรไทย ช่องว่าง หรือสัญลักษณ์ที่ใช้ไม่ได้ ให้ก๊อป key จริงจาก AI Studio มาใส่ใหม่")
        api_key = ""
    elif api_key:
        st.caption(f"✅ ใช้ key จาก{source}")
    model = st.selectbox("โมเดล", core.MODELS)
    language = st.selectbox("ภาษาข้อสอบ", ["ไทย", "อังกฤษ"])
    st.info("เนื้อหาใน PDF จะถูกส่งไปประมวลผลที่ Gemini API อย่าอัปโหลดข้อมูลส่วนบุคคลหรือเอกสารลับ")

def ai(pdf, prompt, schema):
    return core.call_gemini(api_key, model, pdf, prompt, schema)

def reset_quiz():
    for k in [k for k in ss if k.startswith(("q_", "quiz", "stats"))]:
        del ss[k]

t1, t2, t3 = st.tabs(["① สร้างข้อสอบ", "② ตรวจและอนุมัติ", "③ วัดผลและส่งออก"])

with t1:
    up = st.file_uploader("เอกสารประกอบการสอน (PDF)", type="pdf")
    if up:
        pdf = up.getvalue()
        if ss.get("file_id") != (up.name, hash(pdf)):
            reset_quiz(); ss.pop("topics", None)
            ss.file_id, ss.started = (up.name, hash(pdf)), time.time()
        try:
            n_pages = core.page_count(pdf)
            st.success(f"อ่านไฟล์ได้ {n_pages} หน้า")
            if st.button("วิเคราะห์เนื้อหา", disabled=not api_key):
                with st.spinner("AI กำลังอ่านเอกสาร"):
                    ss.topics = core.analyze_topics(ai, pdf)
            if not api_key:
                st.warning("ใส่ API key ที่แถบด้านซ้ายก่อน")
            if ss.get("topics"):
                for t in ss.topics:
                    st.markdown(f"**{t['title']}** (หน้า {', '.join(map(str, t['pages']))}) — {t['summary']}")
                chosen = st.multiselect("หัวข้อที่จะออกสอบ", [t["title"] for t in ss.topics],
                                        default=[t["title"] for t in ss.topics])
                a, b = st.columns(2)
                n_mcq = a.number_input("ปรนัย (ข้อ)", 0, 30, 7)
                n_short = b.number_input("อัตนัยสั้น (ข้อ)", 0, 10, 3)
                total = int(n_mcq + n_short)
                c, d, e = st.columns(3)
                d_easy = round(total * 0.3)
                d_med = min(round(total * 0.5), total - d_easy)
                easy = int(c.number_input("ง่าย", 0, 40, d_easy))
                med = int(d.number_input("ปานกลาง", 0, 40, d_med))
                hard = int(e.number_input("ยาก", 0, 40, total - d_easy - d_med))
                diff_sum = easy + med + hard
                if diff_sum != total:
                    st.warning(f"ระดับความยากรวม {diff_sum} ข้อ ต้องเท่ากับ {total}")
                if st.button("🚀 สร้างข้อสอบ", type="primary", disabled=not api_key or total == 0 or diff_sum != total):
                    with st.status("กำลังทำงาน", expanded=True) as status:
                        t0 = time.time()
                        qs, stats = core.generate_quiz(ai, pdf, n_pages, chosen, int(n_mcq), int(n_short),
                            {"ง่าย": int(easy), "ปานกลาง": int(med), "ยาก": int(hard)}, language, st.write)
                        stats.update(seconds=round(time.time() - t0, 1), model=model, file=up.name)
                        reset_quiz(); ss.quiz, ss.stats = qs, stats
                        status.update(label=f"เสร็จแล้ว ผ่านการตรวจ {stats['final_pass']}/{len(qs)} ข้อ ไปที่แท็บ ②", state="complete")
        except core.QuizError as ex:
            st.error(str(ex))

with t2:
    if not ss.get("quiz"):
        st.info("ยังไม่มีข้อสอบ")
    else:
        s = ss.stats
        m = st.columns(4)
        m[0].metric("สร้างได้", f"{s['generated']}/{s['requested']}")
        m[1].metric("ผ่านตั้งแต่รอบแรก", s["first_pass"])
        m[2].metric("ซ่อมสำเร็จ", s["repaired"])
        m[3].metric("เวลา AI (วินาที)", s["seconds"])
        for i, q in enumerate(ss.quiz):
            icon = "✅" if q["passed"] else "⚠️"
            with st.expander(f"{icon} ข้อ {i+1} [{q['difficulty']}] {q['question'][:80]}", expanded=not q["passed"]):
                for issue in q["issues"]:
                    st.warning(issue)
                q["question"] = st.text_area("คำถาม", q["question"], key=f"q_text{i}")
                if q["type"] == "mcq":
                    opts = (q["options"] + [""] * 4)[:4]
                    q["options"] = [st.text_input(core.LETTERS[j], opts[j], key=f"q_o{i}_{j}") for j in range(4)]
                    idx = q["answer_index"] if 0 <= q["answer_index"] < 4 else 0
                    q["answer_index"] = st.radio("เฉลย", range(4), index=idx, horizontal=True,
                                                 format_func=lambda j: core.LETTERS[j], key=f"q_a{i}")
                else:
                    q["model_answer"] = st.text_area("แนวคำตอบ", q["model_answer"], key=f"q_m{i}")
                q["explanation"] = st.text_area("เหตุผล", q["explanation"], key=f"q_e{i}")
                st.caption(f"📄 หน้า {q['page']}: “{q['evidence']}”")
                st.radio("ผลการตรวจของอาจารย์", VERDICTS, horizontal=True, key=f"q_v{i}")
                st.checkbox("เฉลยที่ AI ให้มาตอนแรกถูกต้อง", key=f"q_k{i}")

with t3:
    if not ss.get("quiz"):
        st.info("ยังไม่มีข้อสอบ")
    else:
        verdicts = [ss.get(f"q_v{i}", VERDICTS[0]) for i in range(len(ss.quiz))]
        reviews = [{"verdict": v, "key_correct": ss.get(f"q_k{i}", False)}
                   for i, v in enumerate(verdicts) if v != VERDICTS[0]]
        approved = [q for q, v in zip(ss.quiz, verdicts) if v in ("ใช้ได้ทันที", "แก้ก่อนใช้")]
        st.subheader("ตัวชี้วัด")
        a, b = st.columns(2)
        manual = a.number_input("เวลาออกข้อสอบชุดเดียวกันด้วยมือ (นาที, จับเวลาจริง)", 0.0, 600.0, 0.0)
        used = b.number_input("เวลาที่ใช้ระบบจนตรวจเสร็จ (นาที, จับเวลาจริง)", 0.0, 600.0, 0.0)
        res = core.metrics(reviews, manual, used)
        cols = st.columns(4)
        for col, (label, key) in zip(cols, [("ใช้ได้ทันที", "usable_as_is_pct"), ("เฉลยถูก", "key_accuracy_pct"),
                                            ("ถูกทิ้ง", "rejected_pct"), ("ประหยัดเวลา", "time_saved_pct")]):
            col.metric(label, "—" if res[key] is None else f"{res[key]}%")
        st.caption(f"ตรวจแล้ว {len(reviews)}/{len(ss.quiz)} ข้อ")
        log = {**ss.stats, **res, "manual_min": manual, "system_min": used}
        st.download_button("ดาวน์โหลดบันทึกการทดลอง (CSV)", core.to_csv([log]), "experiment_log.csv")
        st.subheader(f"ส่งออกข้อสอบที่อนุมัติแล้ว ({len(approved)} ข้อ)")
        if not approved:
            st.warning("ต้องอนุมัติอย่างน้อย 1 ข้อในแท็บ ② ก่อนส่งออก")
        else:
            title = st.text_input("ชื่อชุดข้อสอบ", "แบบทดสอบท้ายบท")
            x, y, z = st.columns(3)
            x.download_button("ข้อสอบ (Word)", core.to_docx(approved, title), "quiz.docx")
            y.download_button("เฉลย (Word)", core.to_docx(approved, title, True), "answer_key.docx")
            z.download_button("คลังข้อสอบ (CSV)", core.to_csv(core.quiz_rows(approved)), "quiz.csv")

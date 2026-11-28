import streamlit as st
import pandas as pd
import os
import psycopg2
import base64
from datetime import datetime
import pytz  # 🌍 مكتبة التوقيت العالمي لضبط توقيت القاهرة

# إعدادات الصفحة
st.set_page_config(page_title="بورتال مسابقة الكتاب المقدس", page_icon="⛪", layout="centered")

# دالة لتحويل اللوجو وعمله خلفية مائية خفيفة
def set_watermark_and_logo(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            b64_string = base64.b64encode(img_file.read()).decode()
        
        st.markdown(
            f"""
            <style>
            .stApp {{
                background-image: linear-gradient(rgba(255, 255, 255, 0.90), rgba(255, 255, 255, 0.90)), url("data:image/png;base64,{b64_string}");
                background-size: 380px;
                background-position: center;
                background-repeat: no-repeat;
                background-attachment: fixed;
            }}
            </style>
            """,
            unsafe_allow_html=True
        )
        return b64_string
    return None

logo_b64 = set_watermark_and_logo("logo.png")

# 🔒 رابط الـ Transaction pooler الحقيقي لمشروعك
DB_CONN_STRING = "postgresql://postgres.krcowyrafgznvpdhenvw:P%40ssw0rd_123654e@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"

# 1. دالة التحقق الرباعي الصارم من ملف students.csv (الاسم + التليفون + المرحلة + الباسورد)
def strict_authenticate_student(username, phone, stage, password):
    file_name = "students.csv"
    if os.path.exists(file_name):
        try:
            df = pd.read_csv(file_name, dtype=str, encoding='utf-8-sig')
            match = df[
                (df['الاسم'].str.strip() == username.strip()) & 
                (df['التليفون'].str.strip() == phone.strip()) & 
                (df['المرحلة'].str.strip() == stage.strip()) &
                (df['الباسورد'].str.strip() == password.strip())
            ]
            return not match.empty
        except Exception as e:
            st.error(f"خطأ في قراءة قاعدة بيانات الطلاب: {e}")
    return False

# 2. دالة لحفظ النتيجة والهيستوري والموبايل في السيرفر أونلاين
def save_result_to_postgres(name, group, mobile, chapter, score, total, history_string):
    try:
        conn = psycopg2.connect(DB_CONN_STRING, client_encoding='utf8')
        cursor = conn.cursor()
        
        score_string = f"{score}from {total}"
        full_history = f"الموبايل: {mobile.strip()} | {history_string}"
        
        insert_query = """
        INSERT INTO kpis_bible_study (name, group_name, chapter, score, user_history) 
        VALUES (%s, %s, %s, %s, %s);
        """
        cursor.execute(insert_query, (str(name).strip(), str(group).strip(), str(chapter).strip(), score_string, str(full_history).strip()))
        
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        st.error(f"🚨 خطأ في ضخ البيانات للسيرفر: {e}")
        return False

# 3. دالة صارمة لمنع التكرار (تفحص رقم التليفون جوه الهيستوري + اسم الإصحاح)
def check_if_already_solved_postgres(mobile, chapter):
    try:
        conn = psycopg2.connect(DB_CONN_STRING, client_encoding='utf8')
        cursor = conn.cursor()
        
        clean_mobile = str(mobile).strip()
        clean_chapter = str(chapter).strip()
        
        select_query = "SELECT id FROM kpis_bible_study WHERE user_history LIKE %s AND TRIM(chapter) = %s;"
        cursor.execute(select_query, (f"%الموبايل: {clean_mobile}%", clean_chapter))
        
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return len(result) > 0
    except Exception as e:
        st.error(f"⚠️ تعذر التحقق من قاعدة البيانات: {e}")
        return True

# 4. دالة ذكية لتحديد شيت الأسئلة بناءً على مرحلة الطالب بتوقيت القاهرة
def get_today_questions(target_group):
    if target_group == "تانية إعدادي":
        file_name = "questions_bank.csv"
    elif target_group == "تالتة إعدادي":
        file_name = "questions_bank_g3.csv"
    else:
        return None, []
        
    egypt_timezone = pytz.timezone("Africa/Cairo")
    today_str = datetime.now(egypt_timezone).strftime("%Y-%m-%d")
    
    if os.path.exists(file_name):
        try:
            df = pd.read_csv(file_name, encoding='utf-8-sig', on_bad_lines='skip')
            today_df = df[df['التاريخ'].str.strip() == today_str]
            
            if not today_df.empty:
                # استخدام values لجلب النص النظيف بدون أي كائنات
                current_chapter = str(today_df["الإصحاح"].values[0]).strip()
                questions_list = []
                for _, row in today_df.iterrows():
                    questions_list.append({
                        "question": row['السؤال'],
                        "options": str(row['الاختيارات']).split('|'),
                        "answer": str(row['الإجابة الصحيحة']).strip()
                    })
                return current_chapter, questions_list
        except Exception as e:
            st.error(f"خطأ في قراءة بنك الأسئلة من ملف {file_name}: {e}")
    return None, []

# واجهة الموقع (الهيدر الرسمي + اللوجو)
if logo_b64:
    st.markdown(
        f"""
        <div style="display: flex; justify-content: space-between; align-items: center; padding-bottom: 10px;">
            <img src="data:image/png;base64,{logo_b64}" style="width: 110px;">
            <div style="text-align: center; font-weight: bold; line-height: 1.6; color: #1E1E1E;">
                <div style="font-size: 18px; color: #1f4e78;">كنيسة الشهيدة دميانه</div>
                <div style="font-size: 15px; color: #1f4e78;">بالوايلي الكبير</div>
                <div style="font-size: 16px; color: #1f4e78;">مدرسة ميني كينونيا</div>
                <div style="font-size: 16px; color: #1f4e78;">لدراسة الكتاب المقدس</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
if logo_b64:
    st.markdown(
        f"""
        <h1 style="display: flex; align-items: center; gap: 15px; font-size: 2.2rem;">
            <img src="data:image/png;base64,{logo_b64}" style="width: 40px;">
            <span>مسابقة الكتاب المقدس اليومية</span>
        </h1>
        """,
        unsafe_allow_html=True
    )
else:
    st.title("⛪ مسابقة الكتاب المقدس اليومية")
st.write("---")

# تهيئة متغيرات حالة الطالب
if "user_logged_in" not in st.session_state:
    st.session_state.user_logged_in = False
if "user_name" not in st.session_state:
    st.session_state.user_name = ""
if "user_group" not in st.session_state:
    st.session_state.user_group = "اختر المرحلة"
if "user_mobile" not in st.session_state:
    st.session_state.user_mobile = ""

# 1️⃣ شاشة تسجيل الدخول الرباعية الصارمة
if not st.session_state.user_logged_in:
    st.markdown("### 🔐 تسجيل الدخول ")
    col1, col2 = st.columns(2)
    with col1:
        input_name = st.text_input("1️⃣ الاسم المسجل", key="login_name_input")
        input_group = st.selectbox("3️⃣ المرحلة الدراسية", ["اختر المرحلة", "أولى إعدادي", "تانية إعدادي", "تالتة إعدادي"], key="login_group_input")
    with col2:
        input_mobile = st.text_input("2️⃣ رقم الموبايل المسجل", key="login_mobile_input", max_chars=11)
        input_pass = st.text_input("4️⃣ كلمة السر الخاصة بك", type="password", key="login_pass_input")
        
    if st.button("🔑 تسجيل الدخول وبدء المسابقة", type="primary"):
        if not input_name.strip() or not input_mobile.strip() or not input_pass.strip():
            st.error("⚠️ من فضلك املا جميع الخانات أولاً!")
        elif input_group == "اختر المرحلة":
            st.error("⚠️ من فضلك اختر مرحلتك الدراسية!")
        elif strict_authenticate_student(input_name, input_mobile, input_group, input_pass):
            # التحقق الفوري قبل الدخول لو كان حل مسابقة النهاردة قبل كده
            stage_chapter, _ = get_today_questions(input_group)
            if stage_chapter and check_if_already_solved_postgres(input_mobile, stage_chapter):
                st.error(f"🚨 يا {input_name}، إنت حليت مسابقة ({stage_chapter}) قبل كده! مسموح بالحل مرة واحدة فقط.")
            else:
                st.session_state.user_name = input_name.strip()
                st.session_state.user_group = input_group
                st.session_state.user_mobile = input_mobile.strip()
                st.session_state.user_logged_in = True
                st.rerun()
        else:
            st.error("❌ فشل الدخول! تأكد من تطابق الاسم، رقم الموبايل، المرحلة، وكلمة السر بدقة شديدة.")
# 2️⃣ شاشة المسابقة (تظهر فقط بعد نجاح تسجيل الدخول)
else:
    welcome_col, logout_col = st.columns(2)
    with welcome_col:
        st.success(f"👋 مرحباً يا بطل: **{st.session_state.user_name}** | مرحلة: **{st.session_state.user_group}**")
    with logout_col:
        if st.button("🚪 تسجيل الخروج", type="secondary", use_container_width=True):
            st.session_state.user_logged_in = False
            st.session_state.user_name = ""
            st.session_state.user_group = "اختر المرحلة"
            st.session_state.user_mobile = ""
            st.session_state.quiz_submitted = False
            st.rerun()
            
    st.write("---")

    if st.session_state.user_group == "أولى إعدادي":
        st.warning(f"✨ مسابقة مرحلة ({st.session_state.user_group}) مش متوفرة لسه، بنجهزها وهتنزل قريب جداً يا بطل! ✨")
    else:
        chapter_name, today_questions = get_today_questions(st.session_state.user_group)

        if "current_loaded_chapter" not in st.session_state:
            st.session_state.current_loaded_chapter = chapter_name

        if st.session_state.current_loaded_chapter != chapter_name:
            st.session_state.quiz_submitted = False
            st.session_state.calculated_score = 0
            st.session_state.submitted_chapter = ""
            st.session_state.saved_user_answers = {}
            st.session_state.current_loaded_chapter = chapter_name

        if today_questions:
            st.subheader(f"📖 جاهز لمسابقة اليوم؟ إصحاح: ({chapter_name}) ✨")
            
            if "quiz_submitted" not in st.session_state:
                st.session_state.quiz_submitted = False
            if "calculated_score" not in st.session_state:
                st.session_state.calculated_score = 0
            if "submitted_chapter" not in st.session_state:
                st.session_state.submitted_chapter = ""
            if "saved_user_answers" not in st.session_state:
                st.session_state.saved_user_answers = {}

            st.markdown("### 📖 أسئلة إصحاح اليوم:")
            user_answers = {}
            for i, q in enumerate(today_questions):
                is_disabled = st.session_state.quiz_submitted and st.session_state.submitted_chapter == chapter_name
                user_answers[i] = st.radio(q["question"], q["options"], index=None, key=f"q_{i}", disabled=is_disabled)
                st.write("")
                
            st.write("---")
            
            # زر الإرسال وحساب النتيجة
            if not (st.session_state.quiz_submitted and st.session_state.submitted_chapter == chapter_name):
                if st.button("🚀 إرسال الإجابات وعرض الدرجة", type="primary"):
                    if None in user_answers.values():
                        st.error("⚠️ فيه أسئلة لسه محلتهاش، جاوب على كل الأسئلة الأول!")
                    else:
                        if check_if_already_solved_postgres(st.session_state.user_mobile, chapter_name):
                            st.error(f"🚨 يا {st.session_state.user_name}، إنت حليت مسابقة ({chapter_name}) قبل كده! مسموح بمرة واحدة بس.")
                        else:
                            score = 0
                            total_questions = len(today_questions)
                            temp_answers = {}
                            history_parts = []
                            
                            for i, q in enumerate(today_questions):
                                chosen = str(user_answers[i]).strip()
                                correct_ans = q["answer"]
                                temp_answers[i] = chosen
                                
                                if chosen == correct_ans:
                                    history_parts.append(f"س{i+1}: {chosen} (صح ✅)")
                                    score += 1
                                else:
                                    history_parts.append(f"س{i+1}: {chosen} [والصح ❌: {correct_ans}]")

                            final_history_string = " | ".join(history_parts)
                            
                            if save_result_to_postgres(st.session_state.user_name, st.session_state.user_group, st.session_state.user_mobile, chapter_name, score, total_questions, final_history_string):
                                st.session_state.quiz_submitted = True
                                st.session_state.calculated_score = score
                                st.session_state.submitted_chapter = chapter_name
                                st.session_state.saved_user_answers = temp_answers
                                st.rerun()
                            
            if st.session_state.quiz_submitted and st.session_state.submitted_chapter == chapter_name:
                total_questions = len(today_questions)
                st.success(f"🎉 ممتاز يا {st.session_state.user_name}! تم حفظ إجاباتك بنجاح في قاعدة البيانات أونلاين.")
                st.metric(label="درجتك النهائية هي:", value=f"{st.session_state.calculated_score}from {total_questions}")
                if st.session_state.calculated_score == total_questions:
                    st.balloons()
                    st.success("🌟 عاش يا بطل! إنت جاوبت على كل الأسئلة صح ومفيش عندك ولا غلطة.")
                else:
                    st.write("---")
                    st.markdown("### 📋 نموذج تصحيح أخطائك ومراجعة الآيات:")
                    
                    for i, q in enumerate(today_questions):
                        student_ans = st.session_state.saved_user_answers.get(i, "")
                        correct_ans = q["answer"]
                        
                        if student_ans != correct_ans:
                            with st.container():
                                st.markdown(f"**{q['question']}**")
                                st.markdown(f"🔴 **إجابتك:** {student_ans} (غلط للأسف ❌)")
                                st.markdown(f"🔵 **الإجابة الصحيحة هي:** `{correct_ans}`")
                                st.write("")
        else:
            st.subheader(f"✨ مفيش مسابقة متوفرة للنهاردة لمرحلة {st.session_state.user_group}، ارجع بكرة يا بطل! ✨")


# 3️⃣ لوحة تحكم الخادم (تابتين منفصلين للمرحلتين)
st.write("---")
with st.expander("🔐 لوحة تحكم الخادم (خاص بالخدام فقط)"):
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        admin_user = st.text_input("اسم المستخدم (Username):", key="admin_user_input")
        admin_pass = st.text_input("كلمة السر (Password):", type="password", key="admin_pass_input")
        if st.button("🔓 تسجيل الدخول"):
            if admin_user == "admin" and admin_pass == "P@ssw0rd_123654":
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("❌ اسم المستخدم أو كلمة السر غير صحيحة!")
    else:
        st.success("🔓 مرحباً يا غالي، تم تسجيل الدخول بنجاح!")
        if st.button("🔒 تسجيل الخروج", type="primary", key="logout_admin_btn"):
            st.session_state.admin_logged_in = False
            st.rerun()
            
        st.write("---")
        st.subheader("📊 لوحة متابعة درجات الطلاب الحيّة")
        
        try:
            conn = psycopg2.connect(DB_CONN_STRING, client_encoding='utf8')
            cursor = conn.cursor()
            
            query = """
            SELECT 
                name AS "الاسم", 
                group_name AS "المرحلة", 
                chapter AS "الإصحاح", 
                score AS "الدرجة", 
                user_history AS "تفاصيل الإجابات [الموبايل والولد والصح]",
                to_char(created_at + interval '2 hours', 'YYYY-MM-DD HH24:MI:SS') AS "تاريخ ووقت التسجيل" 
            FROM kpis_bible_study 
            ORDER BY created_at DESC;
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            
            colnames = [desc.name for desc in cursor.description]
            cursor.close()
            conn.close()
            
            df_all = pd.DataFrame(rows, columns=colnames)
            
            tab_g2, tab_g3 = st.tabs(["📋 مرحلة ثانية إعدادي", "📋 مرحلة تالتة إعدادي"])
            
            with tab_g2:
                if not df_all.empty:
                    df_g2 = df_all[df_all["المرحلة"] == "تانية إعدادي"]
                    if not df_g2.empty:
                        st.dataframe(df_g2, width="stretch")
                        st.download_button(
                            label="📥 تحميل شيت درجات ثانية إعدادي كـ Excel",
                            data=df_g2.to_csv(index=False).encode('utf-8-sig'),
                            file_name=f"results_g2_{datetime.now().strftime('%Y-%m-%d')}.csv",
                            mime="text/csv",
                            key="download_btn_g2"
                        )
                    else:
                        st.info("مفيش أي بيانات مسجلة لطلاب ثانية إعدادي حتى الآن.")
                else:
                    st.info("قاعدة البيانات فاضية بالكامل لسه.")
            
            with tab_g3:
                if not df_all.empty:
                    df_g3 = df_all[df_all["المرحلة"] == "تالتة إعدادي"]
                    if not df_g3.empty:
                        st.dataframe(df_g3, width="stretch")
                        st.download_button(
                            label="📥 تحميل شيت درجات تالتة إعدادي كـ Excel",
                            data=df_g3.to_csv(index=False).encode('utf-8-sig'),
                            file_name=f"results_g3_{datetime.now().strftime('%Y-%m-%d')}.csv",
                            mime="text/csv",
                            key="download_btn_g3"
                        )
                    else:
                        st.info("مفيش أي بيانات مسجلة لطلاب تالتة إعدادي حتى الآن.")
                else:
                    st.info("قاعدة البيانات فاضية بالكامل لسه.")
                    
        except Exception as e:
            st.error(f"حدث خطأ أثناء الاتصال المباشر بـ Postgres: {e}")

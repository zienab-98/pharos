# نشر Pharos على لينك عام (Streamlit Community Cloud)

## 1) GitHub (مرة واحدة)
1. اعملي حساب على github.com.
2. New repository ← الاسم `pharos` ← Public ← Create.
3. اضغطي "uploading an existing file" واسحبي **محتوى** الفولدر (app.py, agent.py, common.py, simulate.py, detector.py, requirements.txt, requirements-detector.txt, .gitignore, مجلد .streamlit) ← Commit.
   - لا ترفعي أي توكن أو مفتاح. الملف `secrets.toml.example` فيه أمثلة فاضية بس.

## 2) النشر
1. ادخلي share.streamlit.io وسجّلي بحساب GitHub.
2. Create app ← اختاري الـ repo ← Branch: main ← Main file: `app.py`.
3. Advanced settings ← Python version: **3.12**.
4. في خانة Secrets الصقي (بقيمك أنتِ):
   TELEGRAM_TOKEN = "..."
   TELEGRAM_CHAT_ID = "..."
   ANTHROPIC_API_KEY = "..."   (اختياري)
   ADMIN_CODE = "..."          (اختياري)
5. Deploy. بعد دقيقتين يطلع لينك زي `https://pharos-xxxx.streamlit.app`.

## 3) تجربة
افتحي اللينك ← اضغطي "Hazmat truck stops on bridge" ← بعد ثواني يظهر إنذار ويوصل تليجرام، وبعد 60 ثانية يتصعّد لو محدش ضغط Confirm.

## ملاحظات
- التطبيق بينام بعد فترة من غير استخدام، وأول زيارة بتصحّيه (30 ثانية تقريباً).
- البيانات بتتمسح لما التطبيق يتعمله restart، وكل الزوار بيشوفوا نفس الداشبورد.
- كاشف الفيديو (YOLO) بيشتغل على اللابتوب بس، والنسخة الأونلاين محاكاة.
- لو التوكن اتسرّب: اعملي له revoke من BotFather.

## بديل سريع من اللابتوب (لينك مؤقت)
    python -m streamlit run app.py
    cloudflared tunnel --url http://localhost:8501

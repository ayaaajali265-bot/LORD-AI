# Lord AI Flask Backend

حزمة جاهزة لرفع خادم **Flask** الدائم لربط واجهة **Lord AI Workspace** بالمحركات والأدوات الخلفية.

## الملفات المضمنة
- `app.py`: خادم Flask متكامل مع دعم CORS ونقاط `/health`، `/api/chat`، `/api/image`، `/api/music`، `/api/video/json2video`، و`/api/file/inspect`.
- `requirements.txt`: حزم التشغيل (`flask`, `gunicorn`, `requests`).
- `Procfile`: أمر التشغيل المناسب لمنصات الاستضافة مثل Render.

## خطوات الرفع السريعة
1. ارفع هذه الملفات إلى مستودع Git أو خدمة ويب تدعم Python/Flask.
2. اضبط متغيرات البيئة في الاستضافة (مثل `OPENROUTER_API_KEY`، `GEMINI_API_KEY`، `GROQ_API_KEY`، `SERO_API_URL`، `SERO_API_KEY`، `JSON2VIDEO_API_KEY`).
3. بعد اكتمال النشر، انسخ رابط الخدمة (`https://...`) واستخدمه في واجهة الموقع.

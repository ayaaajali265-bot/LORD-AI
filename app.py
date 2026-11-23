import os
import json
import base64
import tempfile
import requests
from flask import Flask, jsonify, request

flask_app = Flask(__name__)

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()

SERO_API_URL = os.environ.get("SERO_API_URL", "").strip()
SERO_API_KEY = os.environ.get("SERO_API_KEY", "").strip()

MUSIC_API_URL = os.environ.get("MUSIC_API_URL", "http://175.155.64.171:21891/music").strip()
JSON2VIDEO_API_KEY = os.environ.get("JSON2VIDEO_API_KEY", "").strip()


@flask_app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
    return response


def _call_openrouter(prompt: str, model: str = "openrouter/free", system_prompt: str = "") -> str:
    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY غير مضبوط في متغيرات البيئة.")
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    resp = requests.post(
        OPENROUTER_API_URL,
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": os.environ.get("APP_URL", "https://localhost"),
            "X-Title": "Lord AI Workspace",
        },
        json={"model": model or "openrouter/free", "messages": messages},
        timeout=(20, 120),
    )
    resp.raise_for_status()
    data = resp.json()
    return (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()


def _call_gemini(prompt: str, model: str = "gemini-2.5-flash") -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY غير مضبوط في متغيرات البيئة.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
    resp = requests.post(
        url,
        headers={"Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=(20, 120),
    )
    resp.raise_for_status()
    data = resp.json()
    parts = (((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
    return "".join(p.get("text", "") for p in parts).strip()


def _call_groq(prompt: str, model: str = "llama-3.3-70b-versatile") -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY غير مضبوط في متغيرات البيئة.")
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"model": model, "messages": [{"role": "user", "content": prompt}]},
        timeout=(20, 120),
    )
    resp.raise_for_status()
    data = resp.json()
    return (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()


def _call_sero(prompt: str, user_id: int = 1) -> str:
    if not SERO_API_URL:
        raise RuntimeError("SERO_API_URL غير مضبوط في متغيرات البيئة.")
    headers = {"Content-Type": "application/json"}
    if SERO_API_KEY:
        headers["Authorization"] = f"Bearer {SERO_API_KEY}"
    resp = requests.post(
        SERO_API_URL,
        headers=headers,
        json={"prompt": prompt, "user_id": user_id},
        timeout=(20, 120),
    )
    resp.raise_for_status()
    data = resp.json()
    return (data.get("reply") or data.get("response") or data.get("text") or json.dumps(data, ensure_ascii=False)).strip()


@flask_app.route("/", methods=["GET"])
@flask_app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "Lord AI Flask Backend",
        "engines_configured": {
            "openrouter": bool(OPENROUTER_API_KEY),
            "gemini": bool(GEMINI_API_KEY),
            "groq": bool(GROQ_API_KEY),
            "sero": bool(SERO_API_URL),
            "music": bool(MUSIC_API_URL),
            "json2video": bool(JSON2VIDEO_API_KEY),
        },
    })


@flask_app.route("/api/chat", methods=["POST", "OPTIONS"])
def api_chat():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    engine = (data.get("engine") or "openrouter").strip().lower()
    model = (data.get("model") or "").strip()
    system_prompt = (data.get("system_prompt") or "").strip()
    user_id = int(data.get("user_id") or 1)

    if not prompt:
        return jsonify({"error": "يرجى إرسال نص السؤال أو الطلب."}), 400

    try:
        if engine == "gemini":
            reply = _call_gemini(prompt, model or "gemini-2.5-flash")
        elif engine == "groq":
            reply = _call_groq(prompt, model or "llama-3.3-70b-versatile")
        elif engine == "sero":
            reply = _call_sero(prompt, user_id)
        else:
            reply = _call_openrouter(prompt, model or "openrouter/free", system_prompt)

        return jsonify({
            "ok": True,
            "engine": engine,
            "model": model or engine,
            "reply": reply or "لم يرد النموذج بنص.",
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@flask_app.route("/api/image", methods=["POST", "OPTIONS"])
def api_image():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    width = int(data.get("width") or 1024)
    height = int(data.get("height") or 1024)
    seed = int(data.get("seed") or 42)

    if not prompt:
        return jsonify({"error": "يرجى إدخال وصف الصورة."}), 400

    encoded_prompt = requests.utils.quote(prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&seed={seed}&nologo=true"
    return jsonify({
        "ok": True,
        "prompt": prompt,
        "image_url": image_url,
    })


@flask_app.route("/api/music", methods=["POST", "OPTIONS"])
def api_music():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    batch_infer_num = str(data.get("batch_infer_num") or "1")

    if not prompt:
        return jsonify({"error": "يرجى كتابة وصف الموسيقى."}), 400

    try:
        resp = requests.post(
            MUSIC_API_URL,
            json={"prompt": prompt, "batch_infer_num": batch_infer_num},
            timeout=(20, 180),
        )
        resp.raise_for_status()
        payload = resp.json() if "application/json" in resp.headers.get("Content-Type", "") else {}
        audio_b64 = payload.get("audio_base64") or payload.get("audio") or ""
        if audio_b64:
            return jsonify({
                "ok": True,
                "audio_base64": audio_b64,
                "mime_type": "audio/wav",
            })
        return jsonify({"ok": True, "raw": payload})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@flask_app.route("/api/video/json2video", methods=["POST", "OPTIONS"])
def api_video_json2video():
    if request.method == "OPTIONS":
        return ("", 204)

    if not JSON2VIDEO_API_KEY:
        return jsonify({"ok": False, "error": "JSON2VIDEO_API_KEY غير مضبوط في متغيرات البيئة."}), 400

    data = request.get_json(silent=True) or {}
    scenes = data.get("scenes") or []
    if not scenes:
        return jsonify({"ok": False, "error": "يرجى إرسال مشاهد الفيديو."}), 400

    try:
        resp = requests.post(
            "https://api.json2video.com/v2/movies",
            headers={
                "x-api-key": JSON2VIDEO_API_KEY,
                "Content-Type": "application/json",
            },
            json={"scenes": scenes},
            timeout=(20, 120),
        )
        resp.raise_for_status()
        return jsonify({"ok": True, "result": resp.json()})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@flask_app.route("/api/file/inspect", methods=["POST", "OPTIONS"])
def api_file_inspect():
    if request.method == "OPTIONS":
        return ("", 204)

    if "file" not in request.files:
        data = request.get_json(silent=True) or {}
        content = data.get("content") or ""
        filename = data.get("filename") or "snippet.txt"
        size_bytes = len(content.encode("utf-8"))
        lines = content.splitlines()
        return jsonify({
            "ok": True,
            "filename": filename,
            "size_bytes": size_bytes,
            "line_count": len(lines),
            "preview": content[:500],
        })

    uploaded = request.files["file"]
    filename = uploaded.filename or "uploaded_file"
    raw_bytes = uploaded.read()
    size_bytes = len(raw_bytes)
    text_preview = ""
    try:
        text_preview = raw_bytes.decode("utf-8", errors="replace")[:500]
    except Exception:
        text_preview = base64.b64encode(raw_bytes[:120]).decode("ascii")

    return jsonify({
        "ok": True,
        "filename": filename,
        "size_bytes": size_bytes,
        "preview": text_preview,
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    flask_app.run(host="0.0.0.0", port=port, debug=False)

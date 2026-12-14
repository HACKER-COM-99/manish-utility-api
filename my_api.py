from flask import Flask, request, jsonify, Response
import requests
import re
import io
import qrcode
import qrcode.image.svg
from youtube_transcript_api import YouTubeTranscriptApi

app = Flask(__name__)

# Apni custom API keys
VALID_API_KEYS = {"manish_secret_123", "demo_key_999"}

def check_key():
    # Header ya URL parameter (?key=...) dono se key check karega
    key = request.headers.get("x-api-key") or request.args.get("key")
    if key not in VALID_API_KEYS:
        return False
    return True

@app.route("/")
def home():
    return jsonify({
        "status": "API is Live",
        "endpoints": [
            "/youtube/info?video_id=VIDEO_ID&key=manish_secret_123",
            "/india/ifsc/SBIN0000001?key=manish_secret_123",
            "/india/validate?pan=ABCDE1234F&key=manish_secret_123",
            "/tools/qr?text=HelloManish&key=manish_secret_123"
        ]
    })

# 1. YouTube Transcript & Metadata API
@app.route("/youtube/info")
def youtube_info():
    if not check_key():
        return jsonify({"error": "Invalid API Key"}), 401
    video_id = request.args.get("video_id")
    if not video_id:
        return jsonify({"error": "video_id is required"}), 400
    try:
        meta = requests.get(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json").json()
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=['hi', 'en'])
        full_text = " ".join([t['text'] for t in transcript_list])
        return jsonify({
            "title": meta.get("title"),
            "author": meta.get("author_name"),
            "thumbnail": meta.get("thumbnail_url"),
            "transcript": full_text[:1000] + "..." if len(full_text) > 1000 else full_text
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# 2. Indian Utility API (IFSC + PAN/GST)
@app.route("/india/ifsc/<code>")
def check_ifsc(code):
    if not check_key():
        return jsonify({"error": "Invalid API Key"}), 401
    res = requests.get(f"https://ifsc.razorpay.com/{code.upper()}")
    if res.status_code != 200:
        return jsonify({"error": "Invalid IFSC Code"}), 404
    return jsonify(res.json())

@app.route("/india/validate")
def validate_id():
    if not check_key():
        return jsonify({"error": "Invalid API Key"}), 401
    pan = request.args.get("pan")
    gst = request.args.get("gst")
    result = {}
    if pan:
        result["pan_valid"] = bool(re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$", pan.upper()))
    if gst:
        result["gst_valid"] = bool(re.match(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$", gst.upper()))
    return jsonify(result)

# 3. QR Code Generator API (SVG)
@app.route("/tools/qr")
def generate_qr():
    if not check_key():
        return jsonify({"error": "Invalid API Key"}), 401
    text = request.args.get("text", "Manish API")
    img = qrcode.make(text, image_factory=qrcode.image.svg.SvgImage)
    buf = io.BytesIO()
    img.save(buf)
    return Response(buf.getvalue(), mimetype="image/svg+xml")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)

"""Local prototype. All paid calls happen here, outside the browser."""
import base64
from getpass import getpass
import os
import sys

from flask import Flask, jsonify, render_template, request, Response
import requests

from scoring import score, suggest

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
API = "https://api.sarvam.ai"
AUDIO = {"audio/webm": "webm", "audio/mp4": "m4a", "audio/ogg": "ogg", "audio/wav": "wav"}


@app.before_request
def local_post():
    if request.method == "POST" and request.headers.get("X-GullyCast") != "scorer":
        return jsonify(error="Refresh the scoreboard and try again."), 403


def sarvam(endpoint, **kwargs):
    key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not key:
        raise ValueError("Voice is off. Restart with python app.py --voice to enable Sarvam.")
    response = requests.post(API + endpoint, headers={"api-subscription-key": key},
                             timeout=(5, 22), allow_redirects=False, **kwargs)
    if response.status_code in (401, 403):
        raise ValueError("Check your Sarvam key and model access.")
    if response.status_code == 429:
        raise ValueError("Sarvam is busy or your limit was reached. Try again later.")
    response.raise_for_status()
    try:
        data = response.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise ValueError("Sarvam returned an unexpected response.")
    return data


@app.errorhandler(413)
def too_long(_):
    return jsonify(error="Clip too large. Record a shorter call."), 413


@app.errorhandler(ValueError)
def invalid(err):
    return jsonify(error=str(err)), 400


@app.errorhandler(requests.RequestException)
def unavailable(_):
    return jsonify(error="Couldn’t reach Sarvam. Keep scoring with the keypad."), 502


@app.get("/")
def index():
    return render_template("index.html", voice=bool(os.getenv("SARVAM_API_KEY", "").strip()))


def read_state():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("Missing score details.")
    return score(data.get("balls"), data.get("target"), data.get("language"))


@app.post("/api/score")
def scoreboard():
    return jsonify(read_state())


@app.post("/api/suggest")
def typed_call():
    data = request.get_json(silent=True)
    text = data.get("text") if isinstance(data, dict) else None
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 160:
        raise ValueError("Enter one short delivery call.")
    return jsonify(event=suggest(text))


@app.post("/api/transcribe")
def transcribe():
    audio = request.files.get("file")
    if audio is None or audio.mimetype not in AUDIO:
        raise ValueError("Use a short WebM, MP4, OGG or WAV recording.")
    clip = audio.read()
    if not clip:
        raise ValueError("No audio received. Try again.")
    data = sarvam("/speech-to-text",
                  files={"file": ("call." + AUDIO[audio.mimetype], clip, audio.mimetype)},
                  data={"model": "saaras:v4", "mode": "codemix", "language_code": "unknown"})
    text = data.get("transcript")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("No words detected. Try again or tap a result.")
    return jsonify(text=text, event=suggest(text))


@app.post("/api/speak")
def speak():
    state = read_state()
    language = request.get_json()["language"]
    data = sarvam("/text-to-speech", json={
        "model": "bulbul:v3", "language_code": language,
        "speaker": {"kn-IN": "neha", "en-IN": "ratan", "hi-IN": "shubh"}[language],
        "text": state["commentary"], "output_audio_codec": "wav",
    })
    files = data.get("audios")
    if not isinstance(files, list) or not files or not isinstance(files[0], str):
        raise ValueError("No commentary audio returned.")
    try:
        audio = base64.b64decode(files[0], validate=True)
    except ValueError:
        raise ValueError("Invalid commentary audio.") from None
    if not audio.startswith(b"RIFF"):
        raise ValueError("Expected WAV audio.")
    return Response(audio, mimetype="audio/wav", headers={"Cache-Control": "no-store"})


if __name__ == "__main__":
    if "--voice" in sys.argv and not os.getenv("SARVAM_API_KEY"):
        os.environ["SARVAM_API_KEY"] = getpass("Sarvam API key (hidden, this session only): ").strip()
    app.run(host="127.0.0.1", port=5086, debug=False)

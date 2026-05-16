from flask import Blueprint, request, jsonify
import uuid
import requests
from gtts import gTTS
import whisper
import os

assistant_blueprint = Blueprint("assistant", __name__)

# 🔥 Ollama API
OLLAMA_URL = "http://localhost:11434/api/generate"

# 🔥 Load Whisper model
whisper_model = whisper.load_model("base")

# 🔥 Session memory
user_sessions = {}

# ---------------- SESSION ----------------
def get_session_id(data):
    return data.get("session_id") or str(uuid.uuid4())

# ---------------- SPEECH TO TEXT ----------------
def speech_to_text(audio_path):
    result = whisper_model.transcribe(audio_path)
    return result["text"]

# ---------------- TEXT TO SPEECH ----------------
def text_to_speech(text):
    file_path = "response.mp3"
    tts = gTTS(text, lang='en')
    tts.save(file_path)
    return file_path

# ---------------- RULE-BASED AGRI HELP ----------------
def get_agri_advice(text):
    text = text.lower()

    if "cotton" in text and "white fly" in text:
        return ("Spray Imidacloprid 0.3 ml per liter of water. "
                "Use yellow sticky traps and avoid excess nitrogen fertilizer. "
                "Check infestation regularly.")

    if "tomato" in text and "leaf curl" in text:
        return ("Spray neem oil or Thiamethoxam. Remove infected plants early. "
                "Control whiteflies to prevent spread.")

    if "best crop" in text or "profitable crop" in text:
        return ("For high profit, consider soybean, cotton, or chili depending on season. "
                "Check market demand before planting.")

    return None

# ---------------- CALL OLLAMA ----------------
def call_ollama(prompt):
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": "mistral",
            "prompt": prompt,
            "stream": False
        })

        if response.status_code == 200:
            return response.json().get("response")

        return None

    except Exception as e:
        print("Ollama Error:", e)
        return None

# ---------------- AI RESPONSE ----------------
def get_ai_response(text, session_id):
    history = user_sessions.get(session_id, [])

    conversation = "\n".join(history)

    prompt = f"""
You are an experienced agriculture expert.

Rules:
- Respond only in English
- Keep answers short (3–5 lines)
- Give practical advice
- Suggest pesticides/fertilizers if needed
- Ask one follow-up question

Conversation:
{conversation}

Farmer: {text}
Agriculture Expert:
"""

    ai_text = call_ollama(prompt)

    if not ai_text:
        return None

    ai_text = ai_text.split("Agriculture Expert:")[-1].strip()

    # Save memory
    history.append(f"Farmer: {text}")
    history.append(f"Expert: {ai_text}")

    user_sessions[session_id] = history[-10:]

    return ai_text

# ---------------- SMART RESPONSE ----------------
def smart_response(text, session_id):
    rule = get_agri_advice(text)
    if rule:
        return rule

    return get_ai_response(text, session_id)

# ---------------- ROUTE ----------------
@assistant_blueprint.route("/assistant", methods=["POST"])
def assistant():
    session_id = str(uuid.uuid4())

    # 🎤 Voice input
    if "audio" in request.files:
        audio_file = request.files["audio"]
        audio_path = "temp_audio.wav"
        audio_file.save(audio_path)

        user_text = speech_to_text(audio_path)

    # 💬 Text input
    else:
        data = request.get_json()
        if not data or "text" not in data:
            return jsonify({"error": "Missing input"}), 400

        user_text = data["text"]

    ai_response = smart_response(user_text, session_id)

    if not ai_response:
        return jsonify({"error": "AI failed"}), 500

    # 🔊 Convert to voice
    audio_output = text_to_speech(ai_response)

    return jsonify({
        "user_text": user_text,
        "text_response": ai_response,
        "audio_response": audio_output,
        "session_id": session_id
    })
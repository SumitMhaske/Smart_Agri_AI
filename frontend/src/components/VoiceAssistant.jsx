import { useState, useEffect, useRef } from "react";
import axios from "axios";
import { Mic, MicOff, VolumeX, Minus, Square } from "lucide-react";
import { ResizableBox } from "react-resizable";
import "react-resizable/css/styles.css";

const API_BASE = "http://127.0.0.1:5001/api";

const VoiceAssistant = () => {
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [recognizedText, setRecognizedText] = useState("");
  const [chatHistory, setChatHistory] = useState([]);
  const [error, setError] = useState("");
  const [inputText, setInputText] = useState("");
  const [isMinimized, setIsMinimized] = useState(false);

  const [sessionId, setSessionId] = useState(
    localStorage.getItem("session_id") || null
  );

  const recognitionRef = useRef(null);
  const chatEndRef = useRef(null);

  // ---------------- INIT SPEECH ----------------
  useEffect(() => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setError("Browser not supported");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = false;

    recognition.onstart = () => {
      setIsListening(true);
      setError("");
    };

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      setRecognizedText(transcript);
      processInput(transcript);
    };

    recognition.onerror = () => {
      setError("Voice error");
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;

    return () => recognition.stop();
  }, []);

  // ---------------- AUTO SCROLL ----------------
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatHistory]);

  // ---------------- API CALL ----------------
  const processInput = async (text) => {
    try {
      setIsSpeaking(true);

      const res = await axios.post(`${API_BASE}/assistant`, {
        text: text,
        session_id: sessionId,
      });

      const data = res.data;

      if (data.session_id) {
        setSessionId(data.session_id);
        localStorage.setItem("session_id", data.session_id);
      }

      setChatHistory((prev) => [
        ...prev,
        { role: "user", text },
        { role: "ai", text: data.text_response },
      ]);

      speak(data.text_response);
    } catch (err) {
      setError("Server error");
      setIsSpeaking(false);
    }
  };

  // ---------------- SPEAK ----------------
  const speak = (text) => {
    const utterance = new SpeechSynthesisUtterance(text);

    const voices = window.speechSynthesis.getVoices();
    const englishVoice = voices.find((v) => v.lang.includes("en"));

    if (englishVoice) utterance.voice = englishVoice;

    utterance.lang = "en-US";

    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  };

  // ---------------- CONTROLS ----------------
  const toggleMic = () => {
    if (isListening) {
      recognitionRef.current.stop();
    } else {
      recognitionRef.current.start();
    }
  };

  const stopSpeaking = () => {
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  };

  const newChat = () => {
    setChatHistory([]);
    setSessionId(null);
    localStorage.removeItem("session_id");
  };

  const handleTextSubmit = (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;

    processInput(inputText);
    setInputText("");
  };

  // ---------------- UI ----------------
  return (
    <div className="fixed bottom-4 right-4 z-50">

      {/* MINIMIZED BUTTON */}
      {isMinimized && (
        <button
          onClick={() => setIsMinimized(false)}
          className="bg-green-500 text-white p-3 rounded-full shadow-lg"
        >
          🌾
        </button>
      )}

      {!isMinimized && (
        <ResizableBox
          width={320}
          height={420}
          minConstraints={[280, 350]}
          maxConstraints={[600, 700]}
          resizeHandles={["nw"]}
        >
          <div className="bg-white p-4 rounded-lg shadow-lg w-full h-full flex flex-col">

            {/* HEADER */}
            <div className="flex justify-between mb-2">
              <h3 className="font-semibold">🌾 Agriculture Assistant</h3>
              <div className="flex gap-2">
                <button
                  onClick={() => setIsMinimized(true)}
                  className="text-xs bg-gray-500 text-white px-2 py-1 rounded"
                >
                  <Minus size={14} />
                </button>
                <button
                  onClick={newChat}
                  className="text-xs bg-red-500 text-white px-2 py-1 rounded"
                >
                  New
                </button>
              </div>
            </div>

            {/* MIC BUTTON */}
            <div className="flex justify-center mb-3">
              <button
                onClick={toggleMic}
                className={`p-4 rounded-full ${
                  isListening ? "bg-red-500" : "bg-green-500"
                } text-white`}
              >
                {isListening ? <MicOff /> : <Mic />}
              </button>
            </div>

            {/* STOP SPEAK */}
            {isSpeaking && (
              <div className="flex justify-center mb-2">
                <button
                  onClick={stopSpeaking}
                  className="p-2 bg-gray-500 text-white rounded-full"
                >
                  <VolumeX size={16} />
                </button>
              </div>
            )}

            {/* CHAT */}
            <div className="flex-1 overflow-y-auto border rounded p-2 mb-2 bg-gray-50">
              {chatHistory.map((msg, index) => (
                <div key={index} className="mb-2">
                  <div className="text-xs font-semibold">
                    {msg.role === "user" ? "You" : "AI"}
                  </div>
                  <div className="text-sm">{msg.text}</div>
                </div>
              ))}
              <div ref={chatEndRef}></div>
            </div>

            {/* INPUT */}
            <form onSubmit={handleTextSubmit} className="mb-2">
              <input
                type="text"
                placeholder="Ask about crops, pests, fertilizers..."
                className="w-full border p-2 rounded"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
              />
            </form>

            {/* VOICE TEXT */}
            {recognizedText && (
              <div className="text-sm text-gray-700 mb-2">
                🎤 {recognizedText}
              </div>
            )}

            {/* ERROR */}
            {error && (
              <div className="text-red-500 text-xs text-center">
                {error}
              </div>
            )}

            {/* HELP */}
            <div className="text-xs text-center text-gray-500">
              Example: "Which crop is profitable in Pune?"
            </div>
          </div>
        </ResizableBox>
      )}
    </div>
  );
};

export default VoiceAssistant;
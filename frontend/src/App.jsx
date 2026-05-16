import { useEffect, useState } from "react";

import axios from "axios";

import {
  Activity,
  Leaf,
  Map as MapIcon,
  Sprout,
  Stethoscope,
  Upload,
} from "lucide-react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  useMapEvents,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

// Import Voice Assistant component
import VoiceAssistant from "./components/VoiceAssistant";

// Default: talk to Flask on port 5001 (matches `python app.py`). Requires `flask-cors` + `CORS(app)` on the backend.
// Alternative: set to '' and use Vite's proxy so requests go to /api on port 5173 (no cross-origin).
const API_BASE = "http://127.0.0.1:5001";

function formatApiError(err) {
  const data = err.response?.data;
  if (data) {
    const piece = data.error ?? data.detail ?? data.message;
    const body = typeof piece === "string" ? piece : JSON.stringify(data);
    return `HTTP ${err.response.status}: ${body}`;
  }
  if (err.code === "ERR_NETWORK" || err.message === "Network Error") {
    return "Cannot reach Flask — start it from the backend folder: python app.py (port 5001).";
  }
  return err.message || String(err);
}

const defaultCropState = () => ({
  n: 50,
  p: 50,
  k: 50,
  ph: 6.4,
  rainfall: 750,
  temperature: 24.5,
  district: "Pune",
});

function LocationMarker({ onPick }) {
  useMapEvents({
    click(e) {
      onPick(e.latlng);
    },
  });
  return null;
}

function App() {
  const [activeTab, setActiveTab] = useState("crop");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState(null);
  const [backendWarning, setBackendWarning] = useState(null);

  const switchTab = (tabName) => {
  setActiveTab(tabName);
  setResult(null);
  setApiError(null);

  // ✅ ADD THIS LINE
  setPreviewImage(null);
};

  const [districts, setDistricts] = useState({});
  const [cropData, setCropData] = useState(defaultCropState);
  const [mapPin, setMapPin] = useState(null);
  const [previewImage, setPreviewImage] = useState(null);

  useEffect(() => {
    let cancelled = false;
    axios
      .get(`${API_BASE}/api/districts`)
      .then((res) => {
        if (!cancelled) setDistricts(res.data || {});
      })
      .catch(() => {
        if (!cancelled) setDistricts({});
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    axios
      .get(`${API_BASE}/api/health`)
      .then((res) => {
        if (cancelled) return;
        const d = res.data || {};
        const parts = [];
        if (d.crop_model_loaded === false) {
          parts.push(
            `Crop model not loaded. Put crop_model.pkl in backend/models/. ${d.crop_model_error ? `(${d.crop_model_error})` : ""}`,
          );
        }
        if (d.disease_model_loaded === false) {
          parts.push(
            `Disease model not loaded. Put disease_model.h5 in backend/models/. ${d.disease_model_error ? `(${d.disease_model_error})` : ""}`,
          );
        }
        setBackendWarning(parts.length ? parts.join(" ") : null);
      })
      .catch(() => {
        if (!cancelled) {
          setBackendWarning(
            "Backend unreachable — open a terminal, cd backend, run: python app.py",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const profile = districts[cropData.district];
    if (!profile) return;
    setCropData((prev) => ({
      ...prev,
      n: profile.n ?? prev.n,
      p: profile.p ?? prev.p,
      k: profile.k ?? prev.k,
      ph: profile.ph ?? prev.ph,
      rainfall: profile.rainfall ?? prev.rainfall,
      temperature: profile.temperature ?? prev.temperature,
    }));
  }, [cropData.district, districts]);

  // Dynamic page title based on active tab
  useEffect(() => {
    const pageName = 
      activeTab === "crop" 
        ? "Crop Recommendation" 
        : activeTab === "disease" 
          ? "Disease Detection" 
          : "Satellite Insights";
    document.title = `ADAIS - ${pageName}`;
  }, [activeTab]);

  useEffect(() => {
  return () => {
    if (previewImage) URL.revokeObjectURL(previewImage);
  };
}, [previewImage]);

  const handleCropSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setResult(null);
    setApiError(null);
    try {
      const res = await axios.post(`${API_BASE}/api/predict-crop`, {
        n: Number(cropData.n),
        p: Number(cropData.p),
        k: Number(cropData.k),
        ph: Number(cropData.ph),
        rainfall: Number(cropData.rainfall),
        temperature: Number(cropData.temperature),
        district: cropData.district,
      });
      setResult({ type: "crop", data: res.data });
    } catch (err) {
      console.error(err);
      setApiError(formatApiError(err));
    }
    setLoading(false);
  };

  const handleFileUpload = async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;

  // ✅ ADD THIS (preview creation)
  const imageUrl = URL.createObjectURL(file);
  setPreviewImage(imageUrl);

  const formData = new FormData();
  formData.append("file", file);

  setLoading(true);
  setResult(null);
  setApiError(null);

  try {
    const res = await axios.post(`${API_BASE}/api/predict-disease`, formData);
    setResult({ type: "disease", data: res.data });
  } catch (err) {
    console.error(err);
    setApiError(formatApiError(err));
  }

  setLoading(false);
};

  const handleMapClick = async (latlng) => {
    setMapPin(latlng);
    setLoading(true);
    setResult(null);
    setApiError(null);
    try {
      const res = await axios.post(`${API_BASE}/api/get-health`, {
        lat: latlng.lat,
        lon: latlng.lng,
      });
      setResult({ type: "satellite", data: res.data });
    } catch (err) {
      console.error(err);
      setApiError(formatApiError(err));
    }
    setLoading(false);
  };

  const tabTitle =
    activeTab === "crop"
      ? "Crop advice"
      : activeTab === "disease"
        ? "Plant doctor"
        : "Field health";

  const districtNames = Object.keys(districts).length
    ? Object.keys(districts).sort()
    : ["Pune", "Kolhapur", "Nashik", "Nagpur"];

  return (
    <div className="flex min-h-screen bg-gray-50 font-sans text-gray-900">
      <div className="w-full shrink-0 bg-green-800 p-4 text-white shadow-xl md:w-64 md:p-6">
        <div className="mb-6 flex flex-col gap-1 md:mb-10">
          <h1 className="flex items-center gap-2 text-xl font-bold md:text-2xl">
            <Leaf className="text-green-400" aria-hidden />
            AgriSmart AI
          </h1>
          <p className="text-xs text-green-200 md:text-sm">
            AI-Driven District Agriculture Intelligence System
          </p>
        </div>
        <nav className="flex gap-2 overflow-x-auto pb-2 md:flex-col md:space-y-4 md:overflow-visible md:pb-0">
          <button
            type="button"
            onClick={() => switchTab("crop")}
            className={`flex min-w-[10rem] items-center gap-3 rounded-lg p-3 md:min-w-0 md:w-full ${
              activeTab === "crop" ? "bg-green-700" : "hover:bg-green-700"
            }`}
          >
            <Sprout size={20} aria-hidden />
            Crop Advice
          </button>
          <button
            type="button"
            onClick={() => switchTab("disease")}
            className={`flex min-w-[10rem] items-center gap-3 rounded-lg p-3 md:min-w-0 md:w-full ${
              activeTab === "disease" ? "bg-green-700" : "hover:bg-green-700"
            }`}
          >
            <Stethoscope size={20} aria-hidden />
            Plant Doctor
          </button>
          <button
            type="button"
            onClick={() => switchTab("map")}
            className={`flex min-w-[10rem] items-center gap-3 rounded-lg p-3 md:min-w-0 md:w-full ${
              activeTab === "map" ? "bg-green-700" : "hover:bg-green-700"
            }`}
          >
            <MapIcon size={20} aria-hidden />
            Field Health
          </button>
        </nav>
      </div>

      <div className="max-h-screen flex-1 overflow-y-auto p-4 sm:p-8 md:p-10">
        <header className="mb-6 flex flex-col gap-4 sm:mb-10 sm:flex-row sm:items-center sm:justify-between">
          <h2 className="text-2xl font-bold capitalize text-gray-800 sm:text-3xl">
            {tabTitle}
          </h2>
          <div className="flex items-center gap-2 self-start rounded-full bg-green-100 px-4 py-2 font-semibold text-green-700">
            <Activity size={18} aria-hidden />
            System online
          </div>
        </header>

        {backendWarning && (
          <div
            className="mb-4 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950"
            role="status"
          >
            <strong className="font-semibold">Setup:</strong> {backendWarning}
          </div>
        )}

        {apiError && (
          <div
            className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900"
            role="alert"
          >
            <strong className="font-semibold">Request failed:</strong>{" "}
            {apiError}
          </div>
        )}

        <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm sm:p-8">
          {activeTab === "crop" && (
            <form
              onSubmit={handleCropSubmit}
              className="grid grid-cols-1 gap-6 md:grid-cols-2"
            >
              <div className="md:col-span-2">
                <label
                  htmlFor="district"
                  className="block text-sm font-medium text-gray-700"
                >
                  District (Maharashtra)
                </label>
                <select
                  id="district"
                  className="mt-1 block w-full max-w-md rounded-md border border-gray-300 p-2 shadow-sm"
                  value={cropData.district}
                  onChange={(e) =>
                    setCropData({ ...cropData, district: e.target.value })
                  }
                >
                  {districtNames.map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </div>

              {["n", "p", "k"].map((nut) => (
                <div key={nut}>
                  <label
                    htmlFor={nut}
                    className="text-xs font-bold text-gray-500"
                  >
                    {nut.toUpperCase()} (kg/ha)
                  </label>
                  <input
                    id={nut}
                    type="number"
                    step="0.1"
                    className="mt-1 w-full rounded border p-2"
                    value={cropData[nut]}
                    onChange={(e) =>
                      setCropData({ ...cropData, [nut]: e.target.value })
                    }
                  />
                </div>
              ))}

              <div className="md:col-span-2 grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div>
                  <label
                    htmlFor="ph"
                    className="text-xs font-bold text-gray-500"
                  >
                    pH
                  </label>
                  <input
                    id="ph"
                    type="number"
                    step="0.1"
                    className="mt-1 w-full rounded border p-2"
                    value={cropData.ph}
                    onChange={(e) =>
                      setCropData({ ...cropData, ph: e.target.value })
                    }
                  />
                </div>
                <div>
                  <label
                    htmlFor="rainfall"
                    className="text-xs font-bold text-gray-500"
                  >
                    Rainfall (mm)
                  </label>
                  <input
                    id="rainfall"
                    type="number"
                    step="1"
                    className="mt-1 w-full rounded border p-2"
                    value={cropData.rainfall}
                    onChange={(e) =>
                      setCropData({ ...cropData, rainfall: e.target.value })
                    }
                  />
                </div>
                <div>
                  <label
                    htmlFor="temperature"
                    className="text-xs font-bold text-gray-500"
                  >
                    Temperature (°C)
                  </label>
                  <input
                    id="temperature"
                    type="number"
                    step="0.1"
                    className="mt-1 w-full rounded border p-2"
                    value={cropData.temperature}
                    onChange={(e) =>
                      setCropData({ ...cropData, temperature: e.target.value })
                    }
                  />
                </div>
              </div>

              <div className="md:col-span-2">
                <button
                  type="submit"
                  disabled={loading}
                  className="cursor-pointer rounded-lg bg-green-600 px-6 py-2 text-white hover:bg-green-700"
                >
                  {loading ? "Analyzing..." : "Get Recommendations"}
                </button>
              </div>
            </form>
          )}

          {activeTab === "disease" && (
            <div className="space-y-6">
              <div>
                <label
                  htmlFor="file-upload"
                  className="block text-sm font-medium text-gray-700 mb-2"
                >
                  Upload Plant Leaf Image
                </label>
                <input
                  id="file-upload"
                  type="file"
                  accept="image/*"
                  onChange={handleFileUpload}
                  className="block w-full text-sm text-gray-500 file:mr-4 file:rounded-md file:border-0 file:text-sm file:font-semibold"
                />
                
{previewImage && (
  <div className="mt-4">
    <p className="text-sm font-semibold mb-2">Uploaded Image:</p>
    <img
      src={previewImage}
      alt="Uploaded leaf"
      className="w-64 rounded-lg border shadow"
    />
  </div>
)}
              </div>
              <div>
                <label
                  htmlFor="image-upload"
                  className="cursor-pointer rounded-lg bg-green-600 px-6 py-2 text-white hover:bg-green-700"
                >
                  Select image
                </label>
              </div>
            </div>
          )}

          {activeTab === "map" && (
            <div className="relative h-[400px] w-full overflow-hidden rounded-xl border">
              <p className="absolute right-2 top-2 z-[1000] rounded bg-white p-2 text-xs font-bold text-green-800 shadow">
                Click on your farm plot to fetch NDVI health
              </p>
              <MapContainer
                center={[18.5204, 73.8567]}
                zoom={10}
                className="h-full w-full z-0"
                scrollWheelZoom
              >
                <TileLayer
                  attribution="&copy; OpenStreetMap"
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                <LocationMarker onPick={handleMapClick} />
                {mapPin && (
                  <CircleMarker
                    center={[mapPin.lat, mapPin.lng]}
                    radius={9}
                    pathOptions={{
                      color: "#15803d",
                      fillColor: "#4ade80",
                      fillOpacity: 0.85,
                    }}
                  />
                )}
              </MapContainer>
            </div>
          )}
        </div>

        {/* --- Results Section --- */}
        {loading && (
          <div className="mt-10 text-center animate-pulse text-green-700 font-bold">
            AI is analyzing district data... Please wait.
          </div>
        )}

        {result && !loading && (
          <div className="mt-10 space-y-6 fade-in">
            {/* 1. Crop Recommendation: Show Top 5 Cards */}
            {result.type === "crop" && (
              <div>
                <h3 className="text-xl font-bold text-gray-800 mb-4">
                  Top 5 Recommended Crops for {result.data.district}:
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
                  {result.data.recommendations.map((item, i) => (
                    <div
                      key={i}
                      className={`p-4 rounded-xl border-2 shadow-sm transition ${
                        i === 0 ? "border-green-500 bg-green-50 scale-105" : "border-gray-100 bg-white"
                      }`}
                    >
                      <div className="flex justify-between items-start mb-2">
                        <h4 className="font-bold text-lg text-gray-800">
                          {item.crop}
                        </h4>
                        {i === 0 && (
                          <span className="bg-green-600 text-white text-[10px] px-2 py-0.5 rounded-full">
                            Best Fit
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-green-700 font-bold">
                        Match: {item.confidence}
                      </p>
                      <p className="text-[10px] text-gray-400 mt-1 uppercase">
                        Suitability: {item.suitability}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* 2. Plant Doctor: Show Detailed Analysis */}
            {result.type === "disease" && (
              <div className="bg-white border rounded-2xl p-8 shadow-sm">
                <div className="flex items-center gap-4 mb-6">
                  <div className="h-12 w-12 bg-red-100 rounded-full flex items-center justify-center text-red-600 font-bold">
                    !
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-red-700">
                      {result.data.disease}
                    </h3>
                    <p className="text-sm text-gray-500 font-medium">
                      Confidence: {result.data.confidence}
                    </p>
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="p-4 bg-red-50 rounded-xl border border-red-100">
                    <p className="text-xs font-bold text-red-400 uppercase mb-1">
                      🔍 Cause Details
                    </p>
                    <p className="text-sm text-red-800">
                      {result.data.cause_details}
                    </p>
                  </div>
                  <div className="p-4 bg-blue-50 rounded-xl border border-blue-100">
                    <p className="text-xs font-bold text-blue-400 uppercase mb-1">
                      💊 Recommended Measures
                    </p>
                    <p className="text-sm text-blue-800">
                      {result.data.measures}
                    </p>
                  </div>
                  <div className="p-4 bg-blue-50 rounded-xl border border-blue-100">
                    <p className="text-xs font-bold text-blue-400 uppercase mb-1">
                      🔍 Why This Happened
                    </p>
                    <p className="text-sm text-blue-800">
                      {result.data.why_occurred}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* 3. Field Health: Show Analysis Report */}
            {result.type === "satellite" && result.data.status === "ok" && (
              <div className="bg-blue-900 text-white rounded-2xl p-8 shadow-lg">
                <div className="flex justify-between items-start mb-6">
                  <div>
                    <h3 className="text-2xl font-bold">
                      {result.data.health_label}
                    </h3>
                    <p className="text-blue-300">
                      Satellite Analysis for {result.data.district} Field
                    </p>
                  </div>
                  <div className="text-right">
                    <span className="text-4xl font-black text-blue-400">
                      {result.data.ndvi}
                    </span>
                    <p className="text-[10px] uppercase tracking-widest text-blue-400">
                      NDVI Index
                    </p>
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 border-t border-blue-800 pt-6">
                  <div>
                    <p className="text-xs font-bold text-blue-400 uppercase mb-2">
                      Observation Report
                    </p>
                    <p className="text-sm">{result.data.description}</p>
                  </div>
                  <div>
                    <p className="text-xs font-bold text-blue-400 uppercase mb-2">
                      Expert Advice
                    </p>
                    <p className="text-sm font-semibold">
                      {result.data.advice}
                    </p>
                  </div>
                </div>
                <p className="mt-6 text-[10px] text-blue-500 italic text-center">
                  Data fetched via Sentinel-2 Harmonized Collection on{" "}
                  {result.data.date}
                </p>
              </div>
            )}

            {result.data.status === "error" && (
              <div className="p-4 bg-orange-50 border border-orange-200 text-orange-800 rounded-lg">
                <strong>Map Error:</strong> {result.data.message}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Voice Assistant Component */}
      <VoiceAssistant />
    </div>
  );
}

export default App;

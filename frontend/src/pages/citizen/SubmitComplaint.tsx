import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import {
  MapPin,
  Upload,
  Sparkles,
  AlertCircle,
  Send,
  Crosshair,
  X,
} from "lucide-react";
import { Layout } from "@/components/Layout";
import { complaintsAPI } from "@/services/api";

const MAX_FILE_BYTES = 5 * 1024 * 1024;
const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];

export default function SubmitComplaint() {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("");
  const [locationText, setLocationText] = useState("");
  const [lat, setLat] = useState<number | null>(null);
  const [lng, setLng] = useState<number | null>(null);
  const [gpsStatus, setGpsStatus] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleUseLocation = () => {
    if (!navigator.geolocation) {
      setGpsStatus("Geolocation is not supported by your browser.");
      return;
    }
    setGpsStatus("Requesting location…");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(Number(pos.coords.latitude.toFixed(6)));
        setLng(Number(pos.coords.longitude.toFixed(6)));
        setGpsStatus(
          `Captured GPS (${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)})`
        );
      },
      () => {
        setGpsStatus("Location permission denied or unavailable. Please enter address manually.");
      }
    );
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError("");
    const selected = e.target.files?.[0];
    if (!selected) return;

    if (!ALLOWED_TYPES.includes(selected.type)) {
      setError("Only JPEG, PNG, and WebP images are permitted.");
      return;
    }
    if (selected.size > MAX_FILE_BYTES) {
      setError("File size must not exceed 5MB.");
      return;
    }

    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  };

  const removeFile = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");

    if (title.trim().length < 3) {
      setError("Please enter a concise title (at least 3 characters).");
      return;
    }
    if (description.trim().length < 5) {
      setError("Please describe the issue in detail (at least 5 characters).");
      return;
    }

    const formData = new FormData();
    formData.append("title", title.trim());
    formData.append("description", description.trim());
    if (category) formData.append("category", category);
    if (locationText.trim()) formData.append("location_text", locationText.trim());
    if (lat !== null) formData.append("location_lat", String(lat));
    if (lng !== null) formData.append("location_lng", String(lng));
    if (file) formData.append("file", file);

    setLoading(true);
    try {
      const created = await complaintsAPI.create(formData);
      navigate(`/complaints/${created.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to submit complaint.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout>
      <div className="page-container max-w-3xl">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Submit a Grievance</h1>
          <p className="mt-1 text-sm text-gray-500">
            Provide clear details. Our AI assistant will suggest the appropriate category and
            priority if left blank.
          </p>
        </div>

        <div className="card">
          {error && (
            <div
              className="mb-6 flex items-start gap-2 rounded-lg bg-red-50 p-4 text-sm text-red-700"
              role="alert"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label htmlFor="title" className="mb-1.5 block text-sm font-medium text-gray-700">
                Subject / Title <span className="text-red-500">*</span>
              </label>
              <input
                id="title"
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="input-field"
                placeholder="e.g., Large pothole near Central Bus Stand"
                disabled={loading}
              />
            </div>

            <div>
              <label
                htmlFor="description"
                className="mb-1.5 block text-sm font-medium text-gray-700"
              >
                Detailed Description <span className="text-red-500">*</span>
              </label>
              <textarea
                id="description"
                rows={4}
                required
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="input-field"
                placeholder="Describe the exact problem, duration, and any immediate safety risks…"
                disabled={loading}
              />
            </div>

            <div>
              <label htmlFor="category" className="mb-1.5 block text-sm font-medium text-gray-700">
                Category (Optional)
              </label>
              <select
                id="category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="input-field"
                disabled={loading}
              >
                <option value="">Let AI suggest the category automatically</option>
                <option value="roads_transport">Roads & Transport</option>
                <option value="water_supply">Water Supply</option>
                <option value="electricity">Electricity</option>
                <option value="sanitation">Sanitation</option>
                <option value="public_safety">Public Safety</option>
                <option value="other">Other</option>
              </select>
              <p className="mt-1.5 flex items-center gap-1.5 text-xs text-indigo-600">
                <Sparkles className="h-3.5 w-3.5" />
                AI categorisation & priority triage run automatically upon submission.
              </p>
            </div>

            <div>
              <label
                htmlFor="locationText"
                className="mb-1.5 block text-sm font-medium text-gray-700"
              >
                Location / Landmark
              </label>
              <div className="flex flex-col gap-2 sm:flex-row">
                <div className="relative flex-1">
                  <MapPin className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
                  <input
                    id="locationText"
                    type="text"
                    value={locationText}
                    onChange={(e) => setLocationText(e.target.value)}
                    className="input-field pl-9"
                    placeholder="Street name, sector, or landmark"
                    disabled={loading}
                  />
                </div>
                <button
                  type="button"
                  onClick={handleUseLocation}
                  disabled={loading}
                  className="btn-secondary gap-2 whitespace-nowrap"
                >
                  <Crosshair className="h-4 w-4" />
                  Use My GPS
                </button>
              </div>
              {gpsStatus && <p className="mt-1.5 text-xs text-gray-500">{gpsStatus}</p>}
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700">
                Photo Evidence (Optional, Max 5MB — JPEG, PNG, WebP)
              </label>
              {previewUrl && file ? (
                <div className="relative inline-block rounded-xl border border-gray-200 p-2">
                  <img
                    src={previewUrl}
                    alt="Evidence preview"
                    className="max-h-48 rounded-lg object-contain"
                  />
                  <button
                    type="button"
                    onClick={removeFile}
                    className="absolute -right-2 -top-2 rounded-full bg-red-600 p-1 text-white shadow hover:bg-red-700"
                    aria-label="Remove uploaded image"
                  >
                    <X className="h-4 w-4" />
                  </button>
                  <p className="mt-1 text-xs text-gray-500">
                    {file.name} ({(file.size / 1024).toFixed(1)} KB)
                  </p>
                </div>
              ) : (
                <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 bg-gray-50 px-6 py-8 transition-colors hover:border-indigo-400 hover:bg-indigo-50/30">
                  <Upload className="mb-2 h-8 w-8 text-gray-400" />
                  <span className="text-sm font-medium text-gray-700">
                    Click to select an image
                  </span>
                  <span className="mt-1 text-xs text-gray-500">JPEG, PNG, or WebP up to 5MB</span>
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={handleFileChange}
                    className="hidden"
                    disabled={loading}
                  />
                </label>
              )}
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => navigate("/dashboard")}
                className="btn-secondary"
                disabled={loading}
              >
                Cancel
              </button>
              <button type="submit" disabled={loading} className="btn-primary gap-2">
                <Send className="h-4 w-4" />
                {loading ? "Submitting…" : "Submit Grievance"}
              </button>
            </div>
          </form>
        </div>
      </div>
    </Layout>
  );
}

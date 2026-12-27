import { useEffect, useState } from "react";

// Opens the phone camera directly (capture="environment"); falls back to file picker on desktop.
export default function PhotoInput({ file, onChange, label = "Photo of the batch" }) {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    if (!file) return setUrl(null);
    const u = URL.createObjectURL(file);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);
  return (
    <div>
      <label className="label">{label}</label>
      <input type="file" accept="image/*" capture="environment" required={!file}
        onChange={(e) => onChange(e.target.files[0] || null)}
        className="block w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-leaf-600 file:px-4 file:py-2 file:font-semibold file:text-white" />
      {url && <img src={url} alt="preview" className="mt-2 h-40 rounded-lg object-cover" />}
    </div>
  );
}

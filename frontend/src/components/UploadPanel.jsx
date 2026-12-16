import { useEffect, useMemo, useRef } from "react";
import "./UploadPanel.css";

const MAX_FILES = 2;
const PREVIEWABLE = ["image/png", "image/jpeg"];

export default function UploadPanel({ entries, onChange }) {
  const inputRef = useRef(null);

  const previews = useMemo(
    () => entries.map((entry) => (PREVIEWABLE.includes(entry.file.type) ? URL.createObjectURL(entry.file) : null)),
    [entries]
  );

  useEffect(() => () => previews.forEach((url) => url && URL.revokeObjectURL(url)), [previews]);

  const addFiles = (fileList) => {
    const incoming = Array.from(fileList).map((file) => ({ file, modality: "" }));
    onChange([...entries, ...incoming].slice(0, MAX_FILES));
  };

  const handleDrop = (event) => {
    event.preventDefault();
    addFiles(event.dataTransfer.files);
  };

  const setModality = (index, modality) =>
    onChange(entries.map((entry, position) => (position === index ? { ...entry, modality } : entry)));

  const removeEntry = (index) => onChange(entries.filter((entry, position) => position !== index));

  return (
    <section className="upload-panel">
      <h2>1. Upload images</h2>
      <div
        className="upload-panel__drop"
        onDragOver={(event) => event.preventDefault()}
        onDrop={handleDrop}
        onClick={() => inputRef.current.click()}
      >
        <strong>Drop images here or click to browse</strong>
        <span>GeoTIFF, PNG or JPG · up to {MAX_FILES} images · first image is the earlier date</span>
        <input
          ref={inputRef}
          type="file"
          accept=".tif,.tiff,.png,.jpg,.jpeg"
          multiple
          hidden
          onChange={(event) => {
            addFiles(event.target.files);
            event.target.value = "";
          }}
        />
      </div>
      <ul className="upload-panel__list">
        {entries.map((entry, index) => (
          <li key={`${entry.file.name}-${index}`} className="upload-panel__item">
            <div className="upload-panel__thumb">
              {previews[index] ? <img src={previews[index]} alt={entry.file.name} /> : <span>TIF</span>}
            </div>
            <div className="upload-panel__meta">
              <span className="upload-panel__name">
                {index + 1}. {entry.file.name}
              </span>
              <span className="upload-panel__size">{(entry.file.size / 1024).toFixed(0)} KB</span>
            </div>
            <select value={entry.modality} onChange={(event) => setModality(index, event.target.value)}>
              <option value="">Sensor: auto</option>
              <option value="optical">Optical</option>
              <option value="sar">SAR</option>
            </select>
            <button type="button" className="upload-panel__remove" onClick={() => removeEntry(index)}>
              ✕
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

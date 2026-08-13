import { useRef, useState } from "react";

export default function Dropzone({ onFiles, busy }) {
  const [over, setOver] = useState(false);
  const inputRef = useRef(null);

  const handleDrop = (event) => {
    event.preventDefault();
    setOver(false);
    const files = Array.from(event.dataTransfer.files).filter((f) =>
      f.name.toLowerCase().endsWith(".pdf")
    );
    if (files.length) onFiles(files);
  };

  return (
    <div
      className={`dropzone ${over ? "dropzone-over" : ""} ${busy ? "dropzone-busy" : ""}`}
      onDragOver={(e) => {
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={handleDrop}
      onClick={() => !busy && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept="application/pdf"
        multiple
        hidden
        onChange={(e) => {
          if (e.target.files?.length) onFiles(Array.from(e.target.files));
          e.target.value = "";
        }}
      />
      <p className="dropzone-title">
        {busy ? "Envoi en cours…" : "Glissez vos PDF ici pour créer un lot"}
      </p>
      <p className="dropzone-hint">plusieurs fichiers acceptés — ou cliquez pour parcourir</p>
    </div>
  );
}
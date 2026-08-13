import { useEffect, useState } from "react";
import { api } from "../api";

export default function ModelBanner() {
  const [info, setInfo] = useState(null);

  useEffect(() => {
    api.getModel().then(setInfo).catch(() => setInfo(null));
  }, []);

  if (!info) return null;

  return (
    <section className="model-banner">
      <div>
        <span className="model-label">Modèle d'embedding utilisé :</span>{" "}
        <strong className="model-name">{info.name}</strong>
      </div>
      <div className="model-source">
        Source :{" "}
        <a href={info.url} target="_blank" rel="noreferrer">
          {info.source} — {info.url}
        </a>
      </div>
      <div className="model-source">
        Titres / contextes : <strong>{info.llm_provider}</strong> ({info.llm_model})
        {!info.llm_configured && <span className="warn"> — clé API absente</span>}
      </div>
    </section>
  );
}
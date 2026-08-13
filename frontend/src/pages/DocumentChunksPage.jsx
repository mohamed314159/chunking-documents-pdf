import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";

export default function DocumentChunksPage() {
  const { lotId, docId } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    api.listChunks(lotId, docId).then(setData).catch((e) => setError(e.message));
  }, [lotId, docId]);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="empty">Chargement…</p>;

  return (
    <>
      <Link to={`/lots/${lotId}`} className="back-link">
        ← Retour au lot
      </Link>

      <h2 className="section-title">{data.document.filename}</h2>
      <p className="subtitle">
        {data.chunks.length} chunk(s) — seuil{" "}
        {data.document.threshold ? data.document.threshold.toFixed(4) : "—"}
      </p>

      {data.chunks.length === 0 ? (
        <p className="empty">Aucun chunk pour ce document.</p>
      ) : (
        <div className="chunk-list">
          {data.chunks.map((chunk) => (
            <article key={chunk.id} className="chunk-card">
              <header className="chunk-head">
                <span className="chunk-index">#{chunk.order_index + 1}</span>
                <span className={`tag tag-${chunk.kind}`}>{chunk.kind}</span>
                <span className="chunk-size">{chunk.size} caractères</span>
                {chunk.page > 0 && <span className="chunk-size">page {chunk.page}</span>}
              </header>

              {chunk.title && <h3 className="chunk-title">{chunk.title}</h3>}
              <p className="chunk-content">{chunk.content}</p>

              <button
                className="button"
                onClick={() => navigate(`/lots/${lotId}/pdf/${docId}/chunk/${chunk.id}`)}
              >
                Voir l'embedding
              </button>
            </article>
          ))}
        </div>
      )}
    </>
  );
}
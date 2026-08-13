import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";

const PREVIEW = 256;

export default function ChunkEmbeddingPage() {
  const { lotId, docId, chunkId } = useParams();
  const [chunk, setChunk] = useState(null);
  const [error, setError] = useState("");
  const [full, setFull] = useState(false);

  useEffect(() => {
    api.getEmbedding(chunkId).then(setChunk).catch((e) => setError(e.message));
  }, [chunkId]);

  if (error) return <p className="error">{error}</p>;
  if (!chunk) return <p className="empty">Chargement…</p>;

  const shown = full ? chunk.vector : chunk.vector.slice(0, PREVIEW);

  const copy = () => navigator.clipboard.writeText(JSON.stringify(chunk.vector));

  const download = () => {
    const blob = new Blob([JSON.stringify(chunk.vector)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `embedding_${chunk.id}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <>
      <Link to={`/lots/${lotId}/pdf/${docId}`} className="back-link">
        ← Retour aux chunks
      </Link>

      <h2 className="section-title">Embedding du chunk #{chunk.order_index + 1}</h2>

      {chunk.title && <h3 className="chunk-title">{chunk.title}</h3>}
      <p className="chunk-content chunk-content-boxed">{chunk.content}</p>

      <div className="meta-grid">
        <div>
          <span className="meta-label">Dimension</span>
          <span className="meta-value">{chunk.dimension}</span>
        </div>
        <div>
          <span className="meta-label">Norme L2</span>
          <span className="meta-value">{chunk.norm.toFixed(6)}</span>
        </div>
        <div>
          <span className="meta-label">Type</span>
          <span className="meta-value">{chunk.kind}</span>
        </div>
        <div>
          <span className="meta-label">Taille</span>
          <span className="meta-value">{chunk.size} car.</span>
        </div>
      </div>

      <div className="cell-actions">
        <button className="button" onClick={copy}>
          Copier le vecteur
        </button>
        <button className="button" onClick={download}>
          Télécharger en JSON
        </button>
        {chunk.vector.length > PREVIEW && (
          <button className="button" onClick={() => setFull(!full)}>
            {full ? "Réduire" : `Tout afficher (${chunk.vector.length})`}
          </button>
        )}
      </div>

      <div className="vector-grid">
        {shown.map((value, index) => (
          <div key={index} className="vector-cell">
            <span className="vector-index">{index}</span>
            <span className="vector-value">{value.toFixed(6)}</span>
          </div>
        ))}
      </div>
    </>
  );
}
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import StatusBadge from "../components/StatusBadge.jsx";

const FINAL = ["termine", "erreur"];

export default function LotDetailPage() {
  const { lotId } = useParams();
  const [lot, setLot] = useState(null);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const timer = useRef(null);

  const load = useCallback(async () => {
    try {
      setLot(await api.getLot(lotId));
    } catch (e) {
      setError(e.message);
    }
  }, [lotId]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const running = lot?.documents?.some((d) => !FINAL.includes(d.status));
    clearInterval(timer.current);
    if (running) timer.current = setInterval(load, 3000);
    return () => clearInterval(timer.current);
  }, [lot, load]);

  if (error) return <p className="error">{error}</p>;
  if (!lot) return <p className="empty">Chargement…</p>;

  return (
    <>
      <Link to="/" className="back-link">
        ← Retour aux lots
      </Link>

      <h2 className="section-title">{lot.name}</h2>
      <p className="subtitle">
        {lot.pdf_count} fichier(s) — {lot.chunk_count} chunk(s) au total
      </p>

      <table className="table">
        <thead>
          <tr>
            <th>Nom du PDF</th>
            <th>Chunks</th>
            <th>Phrases</th>
            <th>Seuil calculé</th>
            <th>Statut</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {lot.documents.map((doc) => (
            <tr
              key={doc.id}
              className="row-clickable"
              onClick={() => navigate(`/lots/${lotId}/pdf/${doc.id}`)}
            >
              <td className="cell-strong">{doc.filename}</td>
              <td>{doc.chunk_count}</td>
              <td>{doc.sentence_count}</td>
              <td>{doc.threshold ? doc.threshold.toFixed(4) : "—"}</td>
              <td>
                <StatusBadge status={doc.status} />
                {doc.error && <div className="error-inline">{doc.error}</div>}
              </td>
              <td className="cell-actions">
                <a
                  className="button"
                  href={api.downloadDocumentUrl(lotId, doc.id)}
                  onClick={(e) => e.stopPropagation()}
                >
                  PDF
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
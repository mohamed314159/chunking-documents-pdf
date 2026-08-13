import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import Dropzone from "../components/Dropzone.jsx";
import ModelBanner from "../components/ModelBanner.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const FINAL = ["termine", "erreur"];

export default function LotsPage() {
  const [lots, setLots] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const timer = useRef(null);

  const load = useCallback(async () => {
    try {
      setLots(await api.listLots());
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const running = lots.some((lot) => !FINAL.includes(lot.status));
    clearInterval(timer.current);
    if (running) timer.current = setInterval(load, 3000);
    return () => clearInterval(timer.current);
  }, [lots, load]);

  const handleUpload = async (files) => {
    setBusy(true);
    try {
      await api.uploadLot(files);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (event, lot) => {
    event.stopPropagation();
    if (!window.confirm(`Supprimer « ${lot.name} » et tous ses chunks ?`)) return;
    try {
      await api.deleteLot(lot.id);
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const formatDate = (iso) => (iso ? new Date(iso).toLocaleString("fr-FR") : "—");

  return (
    <>
      <ModelBanner />
      <Dropzone onFiles={handleUpload} busy={busy} />

      {error && <p className="error">{error}</p>}

      <h2 className="section-title">Lots de PDF déjà ajoutés</h2>

      {lots.length === 0 ? (
        <p className="empty">Aucun lot pour le moment.</p>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th>Nom du lot</th>
              <th>Fichiers</th>
              <th>Chunks</th>
              <th>Date d'ajout</th>
              <th>Statut</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {lots.map((lot) => (
              <tr key={lot.id} className="row-clickable" onClick={() => navigate(`/lots/${lot.id}`)}>
                <td className="cell-strong">{lot.name}</td>
                <td>
                  <span className="filename">{lot.first_filename || "—"}</span>
                  {lot.pdf_count > 1 && (
                    <button
                      className="link-button"
                      onClick={(e) => {
                        e.stopPropagation();
                        navigate(`/lots/${lot.id}`);
                      }}
                    >
                      voir plus ({lot.pdf_count - 1})
                    </button>
                  )}
                </td>
                <td>{lot.chunk_count}</td>
                <td>{formatDate(lot.created_at)}</td>
                <td>
                  <StatusBadge status={lot.status} />
                </td>
                <td className="cell-actions">
                  <a
                    className="button"
                    href={api.downloadLotUrl(lot.id)}
                    onClick={(e) => e.stopPropagation()}
                  >
                    Télécharger
                  </a>
                  <button className="button button-danger" onClick={(e) => handleDelete(e, lot)}>
                    Supprimer
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
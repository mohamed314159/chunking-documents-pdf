const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${BASE}${path}`, options);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Erreur ${response.status}`);
  }
  return response.json();
}

export const api = {
  base: BASE,

  getModel: () => request("/api/model"),

  listLots: () => request("/api/lots"),

  getLot: (lotId) => request(`/api/lots/${lotId}`),

  listChunks: (lotId, docId) => request(`/api/lots/${lotId}/documents/${docId}/chunks`),

  getEmbedding: (chunkId) => request(`/api/chunks/${chunkId}/embedding`),

  deleteLot: (lotId) => request(`/api/lots/${lotId}`, { method: "DELETE" }),

  uploadLot: (files) => {
    const form = new FormData();
    Array.from(files).forEach((file) => form.append("files", file));
    return request("/api/lots", { method: "POST", body: form });
  },

  downloadLotUrl: (lotId) => `${BASE}/api/lots/${lotId}/download`,

  downloadDocumentUrl: (lotId, docId) => `${BASE}/api/lots/${lotId}/documents/${docId}/download`,
};
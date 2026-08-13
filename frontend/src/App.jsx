import { Link, Route, Routes } from "react-router-dom";
import LotsPage from "./pages/LotsPage.jsx";
import LotDetailPage from "./pages/LotDetailPage.jsx";
import DocumentChunksPage from "./pages/DocumentChunksPage.jsx";
import ChunkEmbeddingPage from "./pages/ChunkEmbeddingPage.jsx";

export default function App() {
  return (
    <div className="app">
      <header className="app-header">
        <Link to="/" className="app-title">
          Chunking de documents PDF
        </Link>
      </header>

      <main className="app-main">
        <Routes>
          <Route path="/" element={<LotsPage />} />
          <Route path="/lots/:lotId" element={<LotDetailPage />} />
          <Route path="/lots/:lotId/pdf/:docId" element={<DocumentChunksPage />} />
          <Route path="/lots/:lotId/pdf/:docId/chunk/:chunkId" element={<ChunkEmbeddingPage />} />
        </Routes>
      </main>
    </div>
  );
}
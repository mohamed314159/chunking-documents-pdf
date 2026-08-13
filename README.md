# Chunking sémantique de documents PDF

Application web de **découpage sémantique (semantic chunking)** de documents PDF, avec
indexation vectorielle dans Weaviate.

Un lot de PDF est déposé depuis l'interface, puis traité par un pipeline asynchrone :
extraction du texte et des tableaux → segmentation en phrases → embeddings → regroupement
sémantique → génération d'un titre par chunk → indexation vectorielle.

---

## Sommaire

- [Architecture](#architecture)
- [Pipeline de traitement](#pipeline-de-traitement)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Lancement](#lancement)
- [Configuration](#configuration)
- [API](#api)
- [Structure du projet](#structure-du-projet)

---

## Architecture

| Couche | Technologie |
|---|---|
| Frontend | React 18 + Vite + React Router |
| Backend | FastAPI + Uvicorn |
| Base vectorielle | Weaviate 1.28 (Docker) |
| Embeddings | `Qwen/Qwen3-Embedding-0.6B` (sentence-transformers) |
| Segmentation de phrases | spaCy `fr_core_news_sm` |
| Extraction PDF | pdfplumber |
| Titres de chunks | Groq (`llama-3.1-8b-instant`) |

---

## Pipeline de traitement

Un unique worker (`ThreadPoolExecutor(max_workers=1)`) traite les lots l'un après l'autre :
le modèle d'embedding et spaCy ne sont chargés qu'une fois, et deux PDF ne se disputent
jamais le CPU. Les statuts sont persistés dans Weaviate.

Pour chaque document :

1. **Extraction** — texte et tableaux via pdfplumber.
2. **Segmentation** — découpage en phrases avec spaCy.
3. **Embedding des phrases** — vecteurs L2-normalisés (Qwen3-Embedding-0.6B).
4. **Regroupement sémantique** — une phrase rejoint le chunk courant si sa similarité
   cosinus avec la phrase précédente dépasse un seuil. Ce seuil est **calibré par
   recherche dichotomique** (40 itérations) pour approcher une taille moyenne de chunk
   de `TARGET_CHUNK_SIZE`.
5. **Passe 1 — découpage** des chunks dépassant `MAX_CHUNK_SIZE`, avec un overlap de 10 %.
6. **Passe 2 — fusion** itérative des chunks sous `MIN_CHUNK_SIZE` (priorité au chunk
   précédent, puis au suivant), sans jamais dépasser `MERGE_MAX_SIZE`.
7. **Tableaux** — convertis en chunks distincts (`kind: "tableau"`), avec leur page.
8. **Titrage** — un titre / contexte court est généré par chunk via Groq.
9. **Indexation** — embedding final de `titre + contenu`, puis insertion par batch dans
   Weaviate (collections `Lot`, `Document`, `Chunk`).

---

## Prérequis

- Python 3.10+
- Node.js 18+
- Docker (pour Weaviate)
- Une clé API [Groq](https://console.groq.com/) (optionnelle : sans elle, les chunks sont
  créés sans titre)

---

## Installation

### 1. Weaviate

```bash
docker compose up -d
```

Weaviate écoute sur `http://localhost:8080` (REST) et `50051` (gRPC).

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download fr_core_news_sm
```

Puis créer le fichier de configuration :

```bash
copy .env.example .env
```

et y renseigner `GROQ_API_KEY`.

> Le premier lancement télécharge le modèle d'embedding depuis Hugging Face (~1,2 Go).

### 3. Frontend

```bash
cd frontend
npm install
copy .env.example .env
```

---

## Lancement

Trois terminaux :

```bash
docker compose up -d
```

```bash
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm run dev
```

- Interface : <http://localhost:5173>
- API + documentation Swagger : <http://localhost:8000/docs>

---

## Configuration

### `backend/.env`

| Variable | Défaut | Description |
|---|---|---|
| `WEAVIATE_HOST` | `localhost` | Hôte Weaviate |
| `WEAVIATE_PORT` | `8080` | Port REST |
| `WEAVIATE_GRPC_PORT` | `50051` | Port gRPC |
| `GROQ_API_KEY` | — | Clé API Groq (titres des chunks) |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | Modèle Groq |
| `CORS_ORIGINS` | `http://localhost:5173` | Origines autorisées (séparées par des virgules) |

### `frontend/.env`

| Variable | Défaut | Description |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | URL du backend |

### Paramètres de chunking — `backend/app/config.py`

| Paramètre | Valeur | Rôle |
|---|---|---|
| `TARGET_CHUNK_SIZE` | 500 | Taille moyenne visée (caractères) |
| `MAX_CHUNK_SIZE` | 600 | Au-delà : découpage (passe 1) |
| `MIN_CHUNK_SIZE` | 300 | En-dessous : fusion (passe 2) |
| `MERGE_MAX_SIZE` | 600 | Plafond d'une fusion |
| `OVERLAP_RATIO` | 0.10 | Overlap lors du découpage |

---

## API

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/api/health` | État du service et de Weaviate |
| `GET` | `/api/model` | Modèle d'embedding utilisé |
| `POST` | `/api/lots` | Créer un lot et lancer le traitement |
| `GET` | `/api/lots` | Lister les lots |
| `GET` | `/api/lots/{lot_id}` | Détail d'un lot et de ses documents |
| `GET` | `/api/lots/{lot_id}/download` | Télécharger le lot |
| `GET` | `/api/lots/{lot_id}/documents/{document_id}/download` | Télécharger le PDF original |
| `GET` | `/api/lots/{lot_id}/documents/{document_id}/chunks` | Chunks d'un document |
| `DELETE` | `/api/lots/{lot_id}` | Supprimer un lot |
| `GET` | `/api/chunks/{chunk_id}/embedding` | Vecteur d'un chunk |

---

## Structure du projet

```
.
├── docker-compose.yml          # Weaviate
├── backend/
│   ├── app/
│   │   ├── main.py             # Point d'entrée FastAPI
│   │   ├── config.py           # Configuration centrale (.env)
│   │   ├── db.py               # Client et schéma Weaviate
│   │   ├── storage.py          # Stockage des PDF originaux
│   │   └── services/
│   │       ├── pipeline.py     # Orchestration asynchrone
│   │       ├── extraction.py   # pdfplumber
│   │       ├── sentences.py    # spaCy
│   │       ├── embedding.py    # Qwen3-Embedding-0.6B
│   │       ├── chunking.py     # Chunking sémantique + passes 1 & 2
│   │       ├── tables.py       # Tableaux → chunks
│   │       └── titling.py      # Titres via Groq
│   ├── routers/                # lots / chunks / model
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── pages/              # Lots, détail lot, chunks, embeddings
    │   ├── components/         # Dropzone, StatusBadge, ModelBanner
    │   └── api.js
    └── package.json
```

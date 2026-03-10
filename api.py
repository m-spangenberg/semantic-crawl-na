from fastapi import FastAPI
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
import duckdb
from config import DB, EMBED_MODEL, QDRANT_PATH, QDRANT_COLLECTION

app = FastAPI(title="Namibia Web Intelligence API")

# Load local Qdrant (no Docker required)
qdrant = QdrantClient(path=QDRANT_PATH)
model = SentenceTransformer(EMBED_MODEL)


@app.get("/search")
def search(q: str, limit: int = 5):
    """
    Returns semantic search results for a given query.
    """
    emb = model.encode(q, normalize_embeddings=True).tolist()

    response = qdrant.query_points(
        collection_name=QDRANT_COLLECTION,
        query=emb,
        limit=limit
    )
    hits = response.points

    return [
        {
            "score": h.score,
            "url": h.payload.get("url"),
            "domain": h.payload.get("domain"),
            "text": h.payload.get("text")
        }
        for h in hits
    ]


@app.get("/topics")
def topics():
    """
    Returns a list of topics with their names, counts, and sectors.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT t.topic, t.name, t.count, s.sector
        FROM topics t
        LEFT JOIN topic_sector s ON s.topic = t.topic
        ORDER BY t.count DESC
        LIMIT 50
    """).fetchall()

    return [
        {"topic": r[0], "name": r[1], "count": r[2], "sector": r[3]}
        for r in rows
    ]


@app.get("/companies")
def companies(limit: int = 50):
    """
    Returns a list of companies with the number of mentions.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT entity, COUNT(*) AS c
        FROM entities
        WHERE label='ORG'
        GROUP BY entity
        ORDER BY c DESC
        LIMIT ?
    """, [limit]).fetchall()

    return [{"name": r[0], "mentions": r[1]} for r in rows]


@app.get("/domains/{domain}")
def domain_stats(domain: str):
    """
    Returns statistics about a specific domain.
    """
    con = duckdb.connect(DB)

    pages = con.execute("""
        SELECT COUNT(*) FROM pages WHERE domain=?
    """, [domain]).fetchone()[0]

    ents = con.execute("""
        SELECT entity, COUNT(*) FROM entities
        WHERE url IN (SELECT url FROM pages WHERE domain=?)
        GROUP BY entity ORDER BY 2 DESC LIMIT 10
    """, [domain]).fetchall()

    return {
        "domain": domain,
        "pages": pages,
        "top_entities": [{"entity": e, "count": c} for e, c in ents]
    }


@app.get("/summary/{type}/{value}")
def summary(type: str, value: str):
    """
    /summary/domain/{domain}
    /summary/company/{org}
    /summary/sector/{sector}
    /summary/place/{region}
    """
    return {"message": "Summary endpoint placeholder"}

@app.get("/statistics")
def statistics():
    """
    Returns overall statistics about the dataset.

    - domains (number of unique domains, last collected timestamp)
    - pages (number of pages, last crawl timestamp)
    - chunks (number of text chunks)
    - embeddings (number of embeddings stored, top 20 embedded domains)
    - languages (number of languages detected)
    - topics (number of topics modeled, top 50 topics by chunk count)
    - sectors (number of sectors mapped, top 5 sectors by topic count)
    - entities (number of unique entities, top 50 entities by mention count)
    - rankings (top 50 companies by mentions, top 100 persons by mentions)
    - indexing (number of vectors indexed in Qdrant)
    - search (total search queries served, top 20 search queries by count)

    """
    stats = {}

    return stats


@app.get("/health")
def health_check():
    """
    Health check endpoint.
    """
    return {"status": "ok"}
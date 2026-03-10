import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from config import DB, QDRANT_PATH, QDRANT_COLLECTION, VECTOR_SIZE

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

try:
    # Use path-based initialization for local storage (no Docker required)
    client = QdrantClient(path=QDRANT_PATH)

    # create collection if missing
    existing = [c.name for c in client.get_collections().collections]
    if QDRANT_COLLECTION not in existing:
        logger.info(f"Creating collection: {QDRANT_COLLECTION}")
        client.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
        )

    con = duckdb.connect(DB)

    con.execute("""
    CREATE TABLE IF NOT EXISTS qdrant_indexed (
        chunk_id TEXT PRIMARY KEY
    )
    """)

    rows = con.execute("""
    SELECT
        c.chunk_id,
        c.url,
        c.domain,
        c.text,
        e.embedding
    FROM chunk_embeddings e
    JOIN page_chunks c ON c.chunk_id = e.chunk_id
    WHERE c.chunk_id NOT IN (
        SELECT chunk_id FROM qdrant_indexed
    )
    LIMIT 5000
    """).fetchall()

    total = len(rows)
    if total == 0:
        print("No new chunks to index.")
        sys.exit(0)

    print(f"Indexing {total} chunks into Qdrant...")

    points = []
    indexed = []

    for i, (cid, url, domain, text, emb) in enumerate(rows):
        try:
            points.append(PointStruct(
                id=str(cid),
                vector=emb,
                payload={
                    "url": url,
                    "domain": domain,
                    "text": text
                }
            ))
            indexed.append((str(cid),))

            # Batch upsert to Qdrant
            if len(points) >= 100:
                client.upsert(collection_name=QDRANT_COLLECTION, points=points)
                con.executemany("INSERT INTO qdrant_indexed VALUES (?)", indexed)
                points = []
                indexed = []
                print(f"\rProgress: {i+1}/{total}", end="", flush=True)

        except Exception as e:
            logger.error(f"Failed to process chunk {cid}: {e}")
            continue

    # Final batch
    if points:
        client.upsert(collection_name=QDRANT_COLLECTION, points=points)
        con.executemany("INSERT INTO qdrant_indexed VALUES (?)", indexed)

    final_count = con.execute("SELECT COUNT(*) FROM qdrant_indexed").fetchone()[0]
    print(f"\nDone. Successfully indexed {total} new chunks. Total indexed: {final_count}")

except Exception as e:
    logger.error(f"Fatal indexing error: {e}")
    sys.exit(1)

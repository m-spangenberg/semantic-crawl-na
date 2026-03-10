import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
import numpy as np
from config import DB, EMBED_MODEL, EMBED_BATCH_SIZE, DEVICE
from sentence_transformers import SentenceTransformer

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

logger.info(f"Loading model: {EMBED_MODEL} on {DEVICE}")
model = SentenceTransformer(EMBED_MODEL, device=DEVICE)

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS chunk_embeddings (
    chunk_id TEXT PRIMARY KEY,
    embedding FLOAT[]
)
""")

rows = con.execute("""
SELECT chunk_id, text
FROM page_chunks
WHERE chunk_id NOT IN (SELECT chunk_id FROM chunk_embeddings)
LIMIT 5000
""").fetchall()

total = len(rows)
print(f"Chunks to embed: {total}")

for i in range(0, total, EMBED_BATCH_SIZE):
    try:
        batch = rows[i : i + EMBED_BATCH_SIZE]
        ids = [r[0] for r in batch]
        texts = [r[1] for r in batch]

        # Ensure all texts are strings
        texts = [str(t) if t is not None else "" for t in texts]

        emb = model.encode(texts, normalize_embeddings=True)

        data = [(ids[j], emb[j].tolist()) for j in range(len(ids))]

        con.executemany("INSERT INTO chunk_embeddings VALUES (?, ?)", data)

        print(f"\rProgress: {i + len(batch)}/{total} | Current batch size: {len(batch)}", end="", flush=True)

    except Exception as e:
        logger.error(f"Failed to embed batch starting at index {i}: {e}")
        continue

final_count = con.execute("SELECT COUNT(*) FROM chunk_embeddings").fetchone()[0]
print(f"\nDone. Total embeddings in database: {final_count}")

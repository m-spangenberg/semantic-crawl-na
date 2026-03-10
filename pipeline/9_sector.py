import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
import numpy as np
from config import DB, DEVICE, EMBED_MODEL
from sentence_transformers import SentenceTransformer

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

logger.info(f"Loading model: {EMBED_MODEL} on {DEVICE}")
model = SentenceTransformer(EMBED_MODEL, device=DEVICE)

SECTORS = {
    "mining": "mining uranium diamond exploration quarry",
    "tourism": "hotel lodge safari travel tourism booking",
    "government": "ministry department government public service tender",
    "education": "school university training college education",
    "agriculture": "farming crops livestock irrigation agriculture",
    "energy": "solar wind power electricity utility",
    "health": "clinic hospital medical healthcare",
    "logistics": "transport shipping warehouse trucking"
}

logger.info("Pre-calculating sector embeddings...")
sector_emb = {
    k: model.encode(v, normalize_embeddings=True)
    for k, v in SECTORS.items()
}

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS topic_sector (
    topic INT PRIMARY KEY,
    sector TEXT,
    score FLOAT
)
""")

topics = con.execute("""
SELECT topic, name FROM topics
WHERE topic NOT IN (SELECT topic FROM topic_sector)
""").fetchall()

total = len(topics)
if total == 0:
    print("No new topics for sector classification.")
    sys.exit(0)

print(f"Starting sector classification for {total} topics...")

def cosine(a, b):
    return float(np.dot(a, b))

processed = 0
for topic, name in topics:
    try:
        emb = model.encode(name, normalize_embeddings=True)

        best = None
        best_score = -1

        for sector, s_emb in sector_emb.items():
            score = cosine(emb, s_emb)
            if score > best_score:
                best = sector
                best_score = score

        con.execute("INSERT OR REPLACE INTO topic_sector VALUES (?, ?, ?)", [topic, best, best_score])
        
        processed += 1
        if processed % 10 == 0 or processed == total:
            print(f"\rProgress: {processed}/{total} | Last: {best} ({best_score:.2f})", end="", flush=True)

    except Exception as e:
        logger.error(f"Failed to classify sector for topic {topic} ({name}): {e}")
        processed += 1
        continue

final_count = con.execute("SELECT COUNT(*) FROM topic_sector").fetchone()[0]
print(f"\nDone. Total sector records: {final_count}")

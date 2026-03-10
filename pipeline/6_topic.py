import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
import numpy as np
from bertopic import BERTopic
from config import DB, MIN_TOPIC_SIZE

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS chunk_topics (
    chunk_id TEXT PRIMARY KEY,
    topic INT,
    probability FLOAT
)
""")

try:
    rows = con.execute("""
    SELECT
        c.chunk_id,
        c.text,
        e.embedding
    FROM page_chunks c
    JOIN chunk_embeddings e ON e.chunk_id = c.chunk_id
    WHERE c.chunk_id NOT IN (SELECT chunk_id FROM chunk_topics)
    LIMIT 10000
    """).fetchall()

    if len(rows) < 100:
        print("Not enough new data for topic modeling (at least 100 required).")
        sys.exit(0)

    chunk_ids = [r[0] for r in rows]
    texts = [r[1] or "" for r in rows]
    embeddings = np.array([r[2] for r in rows])

    print(f"Fitting topic model on {len(texts)} chunks...")

    # BERTopic setup
    topic_model = BERTopic(
        language="english", 
        calculate_probabilities=True,
        min_topic_size=MIN_TOPIC_SIZE
    )
    topics, probs = topic_model.fit_transform(texts, embeddings)

    # Prepare data for insertion
    data = []
    for i in range(len(chunk_ids)):
        # Probs can be a single float (probability for the assigned topic) 
        # or a vector (probabilities for all topics). 
        # The logic depends on how many topics were found. 
        # For simplicity, if it's a list/array, take max.
        p = float(probs[i]) if np.isscalar(probs[i]) else float(max(probs[i]))
        data.append((chunk_ids[i], int(topics[i]), p))

    con.executemany("INSERT OR IGNORE INTO chunk_topics VALUES (?, ?, ?)", data)

    # Optional: store topic labels
    labels = topic_model.get_topic_info()

    con.execute("""
    CREATE TABLE IF NOT EXISTS topics (
        topic INT PRIMARY KEY,
        name TEXT,
        count INT
    )
    """)

    topic_rows = []
    for idx, row in labels.iterrows():
        topic_rows.append((int(row.Topic), str(row.Name), int(row.Count)))

    con.executemany("INSERT OR REPLACE INTO topics VALUES (?, ?, ?)", topic_rows)

    print(f"Done. Processed {len(data)} chunk assignments and {len(topic_rows)} topic labels.")

except Exception as e:
    logger.error(f"Failed during topic modeling: {e}")
    sys.exit(1)

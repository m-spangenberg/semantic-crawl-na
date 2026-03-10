import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
import spacy
from config import DB

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Load SpaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    logger.error("SpaCy model 'en_core_web_sm' not found. Run 'python -m spacy download en_core_web_sm'")
    sys.exit(1)

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS entities (
    url TEXT,
    entity TEXT,
    label TEXT
)
""")

rows = con.execute("""
SELECT url, text FROM pages
WHERE url NOT IN (SELECT DISTINCT url FROM entities)
LIMIT 2000
""").fetchall()

total = len(rows)
if total == 0:
    print("No new pages to analyze for entities.")
    sys.exit(0)

print(f"Starting NER on {total} pages...")

batch = []
BATCH_SIZE = 1000
processed = 0

for url, text in rows:
    try:
        if not text:
            processed += 1
            continue
            
        doc = nlp(text[:50000])  # Cap length for speed
        for ent in doc.ents:
            batch.append((url, ent.text, ent.label_))

        if len(batch) >= BATCH_SIZE:
            con.executemany("INSERT INTO entities VALUES (?, ?, ?)", batch)
            batch = []

        processed += 1
        if processed % 10 == 0 or processed == total:
            print(f"\rProgress: {processed}/{total} pages | Entities in batch: {len(batch)}", end="", flush=True)

    except Exception as e:
        logger.error(f"Failed entity extraction for {url}: {e}")
        processed += 1
        continue

if batch:
    con.executemany("INSERT INTO entities VALUES (?, ?, ?)", batch)

final_count = con.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
print(f"\nDone. Total entity records in database: {final_count}")

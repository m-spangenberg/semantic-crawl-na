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
    logger.error("SpaCy model 'en_core_web_sm' not found. Ensure it is installed via uv pip install.")
    sys.exit(1)

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS geo_entities (
    url TEXT,
    place TEXT,
    label TEXT
)
""")

rows = con.execute("""
SELECT url, text FROM pages
WHERE url NOT IN (SELECT DISTINCT url FROM geo_entities)
LIMIT 2000
""").fetchall()

total = len(rows)
if total == 0:
    print("No new pages to process for geographical entities.")
    sys.exit(0)

print(f"Starting geographical entity extraction on {total} pages...")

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
            if ent.label_ in ("GPE", "LOC"):
                batch.append((url, ent.text.strip(), ent.label_))

        if len(batch) >= BATCH_SIZE:
            con.executemany("INSERT INTO geo_entities VALUES (?, ?, ?)", batch)
            batch = []

        processed += 1
        if processed % 10 == 0 or processed == total:
            print(f"\rProgress: {processed}/{total} pages | Saved: {len(batch)} entries", end="", flush=True)

    except Exception as e:
        logger.error(f"Failed geo-extraction for {url}: {e}")
        processed += 1
        continue

if batch:
    con.executemany("INSERT INTO geo_entities VALUES (?, ?, ?)", batch)

final_count = con.execute("SELECT COUNT(*) FROM geo_entities").fetchone()[0]
print(f"\nDone. Total geographical records in database: {final_count}")

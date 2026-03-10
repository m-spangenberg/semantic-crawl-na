import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
from config import DB
import langid

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS page_language (
    url TEXT PRIMARY KEY,
    lang TEXT,
    confidence FLOAT
)
""")

rows = con.execute("""
SELECT url, text FROM pages
WHERE url NOT IN (SELECT url FROM page_language)
LIMIT 5000
""").fetchall()

total = len(rows)
print(f"Pages for language detection: {total}")

batch = []
BATCH_SIZE = 500
processed = 0

for url, text in rows:
    try:
        if not text:
            processed += 1
            continue
            
        # langid.classify returns (lang, score)
        lang, conf = langid.classify(text[:5000])
        batch.append((url, lang, float(conf)))
        
        if len(batch) >= BATCH_SIZE:
            con.executemany("INSERT INTO page_language VALUES (?, ?, ?)", batch)
            batch = []

        processed += 1
        if processed % 50 == 0 or processed == total:
            print(f"\rProgress: {processed}/{total} | Last: {lang} ({conf:.2f})", end="", flush=True)

    except Exception as e:
        logger.error(f"Failed to detect language for {url}: {e}")
        processed += 1
        continue

if batch:
    con.executemany("INSERT INTO page_language VALUES (?, ?, ?)", batch)

final_count = con.execute("SELECT COUNT(*) FROM page_language").fetchone()[0]
print(f"\nDone. Total language records: {final_count}")

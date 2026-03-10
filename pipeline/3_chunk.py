import logging
import math
import sys
import uuid
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
from config import CHUNK_SIZE, DB, OVERLAP

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def chunk_text(words):
    step = CHUNK_SIZE - OVERLAP
    chunks = []
    for i in range(0, len(words), step):
        chunk = words[i:i+CHUNK_SIZE]
        if len(chunk) < 50:
            continue
        chunks.append(" ".join(chunk))
    return chunks

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS page_chunks (
    chunk_id TEXT PRIMARY KEY,
    url TEXT,
    domain TEXT,
    chunk_index INT,
    text TEXT
)
""")

pages = con.execute("""
SELECT url, domain, text
FROM pages
WHERE url NOT IN (SELECT DISTINCT url FROM page_chunks)
""").fetchall()

total_pages = len(pages)
print(f"Pages to chunk: {total_pages}")

insert = []
processed_pages = 0
total_chunks = 0

for url, domain, text in pages:
    try:
        words = (text or "").split()
        chunks = chunk_text(words)

        for idx, c in enumerate(chunks):
            insert.append((str(uuid.uuid4()), url, domain, idx, c))
            total_chunks += 1

        if len(insert) >= 1000:
            con.executemany("INSERT INTO page_chunks VALUES (?, ?, ?, ?, ?)", insert)
            insert = []

        processed_pages += 1
        if processed_pages % 10 == 0 or processed_pages == total_pages:
            print(f"\rProgress: {processed_pages}/{total_pages} pages | Chunks: {total_chunks}", end="", flush=True)

    except Exception as e:
        logger.error(f"Failed to chunk page {url}: {e}")
        continue

if insert:
    con.executemany("INSERT INTO page_chunks VALUES (?, ?, ?, ?, ?)", insert)

final_count = con.execute("SELECT COUNT(*) FROM page_chunks").fetchone()[0]
print(f"\nDone. Total chunks in database: {final_count}")

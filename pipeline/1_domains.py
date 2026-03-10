import json
import logging
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
import requests
import tldextract
from config import DB, INDEX_URL, NA_SUFFIXES, REQUEST_DELAY

logging.basicConfig(level=logging.ERROR, format="%(asctime)s - %(levelname)s - %(message)s")

con = duckdb.connect(DB)

con.execute("""
CREATE TABLE IF NOT EXISTS na_domains (
    domain TEXT PRIMARY KEY,
    first_seen TIMESTAMP DEFAULT now()
)
""")

res = con.execute("SELECT COUNT(*) FROM na_domains").fetchone()
cnt = res[0] if res else 0
if cnt > 0:
    print("Domains already present, checking for new seeds...")
    # Skip full CC query if already present, but still process seeds.txt
    # Let's run seeds processing even if CC is skipped.

total_all_suffixes = 0

# 1. Process Manual Seeds (non-*.na domains)
seeds_file = Path("data/seeds.txt")
if seeds_file.exists():
    with open(seeds_file, "r") as f:
        seeds = [line.strip() for line in f if line.strip()]
    if seeds:
        print(f"Processing {len(seeds)} manual seeds...")
        seed_data = [(s,) for s in seeds]
        con.executemany("INSERT OR IGNORE INTO na_domains VALUES (?, now())", seed_data)

# 2. Query Common Crawl Index
if cnt == 0:
    for suffix in NA_SUFFIXES:
        params = {
            "url": suffix,
            "output": "json"
        }

        try:
            print(f"Querying CC index for {suffix} ...")
            r = requests.get(INDEX_URL, params=params, stream=True, timeout=300)
            r.raise_for_status()

            batch = []
            BATCH_SIZE = 1000
            total_for_suffix = 0

            for line in r.iter_lines():
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    # CC index often doesn't have registered_domain by default
                    d = obj.get("registered_domain")
                    if not d:
                        url = obj.get("url")
                        if not url:
                            continue
                        extracted = tldextract.extract(url)
                        d = f"{extracted.domain}.{extracted.suffix}"

                    if not d:
                        continue

                    batch.append((d,))
                    if len(batch) >= BATCH_SIZE:
                        con.executemany("INSERT OR IGNORE INTO na_domains VALUES (?, now())", batch)
                        total_for_suffix += len(batch)
                        print(f"\r{suffix}: ~{total_for_suffix}", end="")
                        batch.clear()
                except Exception as e:
                    logging.error(f"Failed to process line: {e}")
                    continue

            if batch:
                con.executemany("INSERT OR IGNORE INTO na_domains VALUES (?, now())", batch)
                total_for_suffix += len(batch)

            print(f"\r{suffix}: {total_for_suffix} records processed.")
            total_all_suffixes += total_for_suffix

            # Respectful delay between CC index queries
            time.sleep(REQUEST_DELAY)

        except Exception as e:
            logging.error(f"Failed to query Common Crawl index for {suffix}: {e}")

res_final = con.execute("SELECT COUNT(*) FROM na_domains").fetchone()
final = res_final[0] if res_final else 0
print(f"\nDone. Unique domains: {final}")

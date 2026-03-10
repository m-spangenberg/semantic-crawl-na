import asyncio
import logging
import sys
import tldextract
from pathlib import Path
from urllib.parse import urlparse, urlunparse

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
import httpx
import trafilatura
from config import DB, BATCH_SIZE, REQUEST_DELAY, MAX_PAGES_PER_DOMAIN, MAX_CONCURRENT_REQUESTS

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def normalize_url(url):
    """Simple URL normalization to avoid redundant fetches."""
    try:
        parsed = urlparse(url)
        # Lowercase netloc and scheme, remove default ports
        # remove fragments, trailing slash
        netloc = parsed.netloc.lower()
        path = parsed.path.rstrip('/')
        if not path:
            path = ""
        return urlunparse((parsed.scheme.lower(), netloc, path, parsed.params, parsed.query, ""))
    except Exception:
        return url

con = duckdb.connect(DB)
con.execute("""
CREATE TABLE IF NOT EXISTS pages (
    url TEXT PRIMARY KEY,
    domain TEXT,
    title TEXT,
    text TEXT,
    fetched_at TIMESTAMP DEFAULT now()
)
""")

# Only fetch domains that aren't already represented in the 'pages' table
urls = con.execute("""
SELECT domain FROM na_domains
WHERE domain NOT IN (SELECT DISTINCT domain FROM pages)
LIMIT 10000
""").fetchall()

async def fetch_page(client, url, domain):
    try:
        r = await client.get(url, timeout=20)
        
        # Add all intermediate URLs and final URL to encountered/visited
        encountered = {normalize_url(str(h.url)) for h in r.history}
        final_url = normalize_url(str(r.url))
        encountered.add(final_url)

        if r.status_code != 200:
            return False, [], encountered

        downloaded = trafilatura.extract(r.text, include_comments=False, include_tables=False)
        if not downloaded:
            return False, [], encountered

        meta = trafilatura.metadata.extract_metadata(r.text)
        title = meta.title if meta and meta.title else "No Title"

        con.execute(
            "INSERT OR IGNORE INTO pages(url, domain, title, text) VALUES (?, ?, ?, ?)",
            [final_url, domain, title, downloaded]
        )

        # Extract links for wider crawl
        links = trafilatura.extract_links(r.text) or []
        internal_links = []
        
        for l in links:
            l_url = l.get('url')
            if not l_url:
                continue
            
            # Simple check if link is on same domain
            extracted = tldextract.extract(l_url)
            l_domain = f"{extracted.domain}.{extracted.suffix}"
            if l_domain == domain:
                internal_links.append(normalize_url(l_url))

        return True, internal_links, encountered

    except httpx.HTTPStatusError as e:
        logger.debug(f"HTTP error for {url}: {e.response.status_code}")
        return False, [], set()
    except Exception as e:
        logger.debug(f"Failed to fetch {url}: {e}")
        return False, [], set()

async def crawl_domain(client, domain):
    start_url = normalize_url(f"https://{domain}")
    to_visit = [start_url]
    visited = set()
    success_count = 0

    while to_visit and len(visited) < MAX_PAGES_PER_DOMAIN:
        url = to_visit.pop(0)
        # We check both the requested and actual URLs later
        if url in visited:
            continue
        
        success, links, encountered = await fetch_page(client, url, domain)
        
        # Add all encountered URLs during redirects to our visited set
        visited.update(encountered)
        visited.add(url)
        
        if success:
            success_count += 1
            # Add new internal links we haven't seen before
            for l in links:
                if l not in visited and l not in to_visit:
                    to_visit.append(l)
        
        # Respectful delay between requests to the SAME domain
        if to_visit and len(visited) < MAX_PAGES_PER_DOMAIN:
            await asyncio.sleep(REQUEST_DELAY)

    return success_count > 0

async def main():
    if not urls:
        print("No new domains to fetch.")
        return

    limits = httpx.Limits(max_connections=MAX_CONCURRENT_REQUESTS)
    async with httpx.AsyncClient(limits=limits, follow_redirects=True, max_redirects=5) as client:
        total = len(urls)
        success = 0
        current = 0

        print(f"Starting fetch for {total} domains (max {MAX_PAGES_PER_DOMAIN} pages each)...")
        
        # Process domains in smaller batches to avoid overwhelming resources
        for i in range(0, len(urls), BATCH_SIZE):
            batch_domains = [u[0] for u in urls[i:i+BATCH_SIZE]]
            tasks = [crawl_domain(client, d) for d in batch_domains]
            
            results = await asyncio.gather(*tasks)
            
            success += sum(1 for r in results if r)
            current += len(batch_domains)
            
            print(f"\rProgress: {current}/{total} | Successful Domains: {success}", end="", flush=True)

    print(f"\nCompleted. Successfully crawled {success} domains.")

if __name__ == "__main__":
    asyncio.run(main())

DB = "data/na_crawl.duckdb"
COLLECTION = "CC-MAIN-2025-51"
INDEX_URL = f"https://index.commoncrawl.org/{COLLECTION}-index"

# Known Namibian suffixes to query in the CC index
NA_SUFFIXES = [
    "*.na",
    "*.com.na",
    "*.org.na",
    "*.gov.na",
    "*.edu.na",
    "*.net.na",
    "*.alt.na",
    "*.co.na",
]

# Chunking configuration
CHUNK_SIZE = 350
OVERLAP = 50

# Request configuration (Polite)
BATCH_SIZE = 5  # Limits batches of domains to process concurrently in the crawler to avoid overwhelming resources
REQUEST_DELAY = 1.0  # Seconds between requests to the same host
MAX_CONCURRENT_REQUESTS = 5  # Number of concurrent requests to make to the same domain
MAX_PAGES_PER_DOMAIN = 10  # Limit the number of pages to fetch per domain to avoid overloading servers

# Topic Modeling configuration
MIN_TOPIC_SIZE = 5

# Embedding configuration
EMBED_MODEL = "all-MiniLM-L6-v2"
EMBED_BATCH_SIZE = 64
DEVICE = "cpu"  # Force CPU because GTX 1060 (sm_61) is not supported by modern PyTorch

# Qdrant configuration
QDRANT_PATH = "data/qdrant_storage"  # Local storage mode instead of URL to avoid Docker for now
QDRANT_COLLECTION = "na_chunks"
VECTOR_SIZE = 384  # MiniLM-L6-v2

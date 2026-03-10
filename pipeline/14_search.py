import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from config import DEVICE, EMBED_MODEL, QDRANT_COLLECTION, QDRANT_PATH

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

try:
    print(f"Loading model ({EMBED_MODEL}) on {DEVICE}...")
    model = SentenceTransformer(EMBED_MODEL, device=DEVICE)
    
    # Use path-based local storage (no Docker required)
    client = QdrantClient(path=QDRANT_PATH)

    while True:
        try:
            query = input("\nSearch (or 'exit' to quit): ").strip()
            if not query or query.lower() == "exit":
                break

            q_vec = model.encode(query, normalize_embeddings=True).tolist()

            response = client.query_points(
                collection_name=QDRANT_COLLECTION,
                query=q_vec,
                limit=5
            )
            hits = response.points

            if not hits:
                print("No results found.")
                continue

            print("\n" + "-" * 80)
            for h in hits:
                score = h.score
                url = h.payload.get("url", "No URL")
                domain = h.payload.get("domain", "No Domain")
                text = h.payload.get("text", "")
                
                snippet = (text[:150] + "...") if len(text) > 150 else text
                
                print(f"[{score:.4f}] {url} ({domain})")
                if snippet:
                    print(f"Snippet: {snippet}")
                print("-" * 40)
            print("-" * 80)

        except KeyboardInterrupt:
            break
        except Exception as e:
            logger.error(f"Search error: {e}")

except Exception as e:
    logger.error(f"Fatal error initializing search: {e}")
    sys.exit(1)

print("\nSearch session ended.")

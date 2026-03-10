import logging
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
from config import DB

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

con = duckdb.connect(DB)

# -------------------------------
# Schema
# -------------------------------

con.execute("""
CREATE TABLE IF NOT EXISTS graph_nodes (
    id TEXT PRIMARY KEY,
    type TEXT,
    label TEXT
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS graph_edges (
    src TEXT,
    dst TEXT,
    relation TEXT,
    weight INT,
    PRIMARY KEY (src, dst, relation)
)
""")

# -------------------------------
# Helpers
# -------------------------------

def node_id(t, v):
    return f"{t}:{v}"

def build_graph():
    try:
        # -------------------------------
        # Insert DOMAIN nodes
        # -------------------------------
        domains = con.execute("SELECT DISTINCT domain FROM pages").fetchall()
        domain_nodes = [(node_id("DOMAIN", d[0]), "DOMAIN", d[0]) for d in domains]
        con.executemany("INSERT OR IGNORE INTO graph_nodes VALUES (?, ?, ?)", domain_nodes)
        print(f"Inserted DOMAIN nodes: {len(domain_nodes)}")

        # -------------------------------
        # Insert ORG nodes
        # -------------------------------
        orgs = con.execute("SELECT DISTINCT entity FROM entities WHERE label='ORG'").fetchall()
        org_nodes = [(node_id("ORG", o[0]), "ORG", o[0]) for o in orgs]
        con.executemany("INSERT OR IGNORE INTO graph_nodes VALUES (?, ?, ?)", org_nodes)
        print(f"Inserted ORG nodes: {len(org_nodes)}")

        # -------------------------------
        # Insert TOPIC nodes
        # -------------------------------
        topics_res = con.execute("SELECT topic, name FROM topics").fetchall()
        topic_nodes = [(node_id("TOPIC", t), "TOPIC", name) for t, name in topics_res]
        con.executemany("INSERT OR IGNORE INTO graph_nodes VALUES (?, ?, ?)", topic_nodes)
        print(f"Inserted TOPIC nodes: {len(topic_nodes)}")

        # -------------------------------
        # Insert SECTOR nodes
        # -------------------------------
        sectors = con.execute("SELECT DISTINCT sector FROM topic_sector").fetchall()
        sector_nodes = [(node_id("SECTOR", s[0]), "SECTOR", s[0]) for s in sectors]
        con.executemany("INSERT OR IGNORE INTO graph_nodes VALUES (?, ?, ?)", sector_nodes)
        print(f"Inserted SECTOR nodes: {len(sector_nodes)}")

        # -------------------------------
        # Insert PLACE nodes
        # -------------------------------
        places = con.execute("SELECT DISTINCT place FROM geo_entities").fetchall()
        place_nodes = [(node_id("PLACE", p[0]), "PLACE", p[0]) for p in places]
        con.executemany("INSERT OR IGNORE INTO graph_nodes VALUES (?, ?, ?)", place_nodes)
        print(f"Inserted PLACE nodes: {len(place_nodes)}")

        # ============================================================
        # EDGES
        # ============================================================

        # -------------------------------
        # ORG -> DOMAIN (MENTIONED_ON)
        # -------------------------------
        rows = con.execute("""
            SELECT p.domain, e.entity
            FROM entities e
            JOIN pages p ON p.url = e.url
            WHERE e.label='ORG'
        """).fetchall()
        counter = Counter()
        for domain, org in rows:
            counter[(node_id("ORG", org), node_id("DOMAIN", domain))] += 1
        edges = [(src, dst, "MENTIONED_ON", w) for (src, dst), w in counter.items()]
        con.executemany("INSERT OR REPLACE INTO graph_edges VALUES (?, ?, ?, ?)", edges)
        print(f"ORG→DOMAIN edges: {len(edges)}")

        # -------------------------------
        # ORG -> ORG (CO_OCCURS)
        # -------------------------------
        rows = con.execute("SELECT url, entity FROM entities WHERE label='ORG'").fetchall()
        by_page = {}
        for url, org in rows:
            by_page.setdefault(url, set()).add(org)
        counter = Counter()
        for orgs_set in by_page.values():
            for a, b in combinations(sorted(orgs_set), 2):
                counter[(node_id("ORG", a), node_id("ORG", b))] += 1
        edges = [(src, dst, "CO_OCCURS", w) for (src, dst), w in counter.items() if w >= 2]
        con.executemany("INSERT OR REPLACE INTO graph_edges VALUES (?, ?, ?, ?)", edges)
        print(f"ORG↔ORG edges: {len(edges)}")

        # -------------------------------
        # DOMAIN -> TOPIC (HAS_TOPIC)
        # -------------------------------
        rows = con.execute("""
            SELECT p.domain, ct.topic
            FROM chunk_topics ct
            JOIN page_chunks c ON c.chunk_id = ct.chunk_id
            JOIN pages p ON p.url = c.url
        """).fetchall()
        counter = Counter()
        for domain, topic in rows:
            counter[(node_id("DOMAIN", domain), node_id("TOPIC", topic))] += 1
        edges = [(src, dst, "HAS_TOPIC", w) for (src, dst), w in counter.items()]
        con.executemany("INSERT OR REPLACE INTO graph_edges VALUES (?, ?, ?, ?)", edges)
        print(f"DOMAIN→TOPIC edges: {len(edges)}")

        # -------------------------------
        # TOPIC -> SECTOR (IN_SECTOR)
        # -------------------------------
        rows = con.execute("SELECT topic, sector FROM topic_sector").fetchall()
        edges = [(node_id("TOPIC", t), node_id("SECTOR", s), "IN_SECTOR", 1) for t, s in rows]
        con.executemany("INSERT OR REPLACE INTO graph_edges VALUES (?, ?, ?, ?)", edges)
        print(f"TOPIC→SECTOR edges: {len(edges)}")

        print("\nKnowledge graph build complete.")

    except Exception as e:
        logger.error(f"Failed to build knowledge graph: {e}")
        sys.exit(1)

if __name__ == "__main__":
    build_graph()

import logging
import sys
from collections import Counter
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import duckdb
from config import DB

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

con = duckdb.connect(DB)

con.execute("DROP TABLE IF EXISTS summaries")
con.execute("""
CREATE TABLE summaries (
    key TEXT,
    type TEXT,
    summary TEXT,
    top_terms TEXT,
    top_entities TEXT,
    top_places TEXT,
    PRIMARY KEY (key, type)
)
""")

def get_top_chunks(where_sql, limit=20):
    """
    Returns top chunks for a given condition.
    """
    return con.execute(f"""
        SELECT text
        FROM page_chunks
        WHERE {where_sql}
        LIMIT {limit}
    """).fetchall()

def summarize_domain(domain):
    """
    Returns a summary for a given domain.
    """
    chunks = get_top_chunks(f"domain = '{domain}'")

    text = " ".join(t[0] for t in chunks)

    ents = con.execute("""
        SELECT e.entity
        FROM entities e
        JOIN pages p ON p.url = e.url
        WHERE p.domain = ?
    """, [domain]).fetchall()

    places = con.execute("""
        SELECT g.place
        FROM geo_entities g
        JOIN pages p ON p.url = g.url
        WHERE p.domain = ?
    """, [domain]).fetchall()

    terms = Counter(text.lower().split())
    top_terms = [w for w, _ in terms.most_common(10)]

    top_ents = [e for e, _ in Counter(item[0] for item in ents).most_common(5)]
    top_places = [p for p, _ in Counter(item[0] for item in places).most_common(5)]

    summary = f"""
Website focuses on {', '.join(top_terms[:5])}.
Mentions organizations such as {', '.join(top_ents)}.
Geographic focus includes {', '.join(top_places)}.
""".strip()

    con.execute("""
        INSERT OR REPLACE INTO summaries
        VALUES (?, 'domain', ?, ?, ?, ?)
    """, [
        domain,
        summary,
        ", ".join(top_terms),
        ", ".join(top_ents),
        ", ".join(top_places)
    ])

def summarize_sector(sector):
    """
    Returns a summary for a given sector.
    """
    # Join DOMAIN -> TOPIC -> SECTOR to get relevant text
    chunks = con.execute("""
        SELECT c.text
        FROM page_chunks c
        JOIN graph_edges e1 ON e1.src = 'DOMAIN:' || c.domain
        JOIN graph_edges e2 ON e2.src = e1.dst
        WHERE e1.relation = 'HAS_TOPIC'
          AND e2.relation = 'IN_SECTOR'
          AND e2.dst = ?
        LIMIT 30
    """, [f"SECTOR:{sector}"]).fetchall()

    text = " ".join(t[0] for t in chunks)

    # Find entities associated with this sector via domain linkages
    ents = con.execute("""
        SELECT DISTINCT e.entity
        FROM entities e
        JOIN pages p ON p.url = e.url
        JOIN graph_edges e1 ON e1.src = 'DOMAIN:' || p.domain
        JOIN graph_edges e2 ON e2.src = e1.dst
        WHERE e1.relation = 'HAS_TOPIC'
          AND e2.relation = 'IN_SECTOR'
          AND e2.dst = ?
    """, [f"SECTOR:{sector}"]).fetchall()

    places = con.execute("""
        SELECT DISTINCT place FROM geo_entities
    """).fetchall()

    summary = f"Sector {sector} activity includes companies such as " \
              f"{', '.join(e[0] for e in ents[:5])}."

    con.execute("""
        INSERT OR REPLACE INTO summaries
        VALUES (?, 'sector', ?, NULL, ?, NULL)
    """, [sector, summary, ", ".join(e[0] for e in ents[:10])])

def summarize_company(org):
    """
    Returns a summary for a given company.
    """
    rows = con.execute("""
        SELECT c.text
        FROM entities e
        JOIN pages p ON p.url = e.url
        JOIN page_chunks c ON c.url = p.url
        WHERE e.entity = ?
        LIMIT 20
    """, [org]).fetchall()

    text = " ".join(r[0] for r in rows)

    places = con.execute("""
        SELECT DISTINCT g.place
        FROM geo_entities g
        JOIN entities e ON e.url = g.url
        WHERE e.entity = ?
    """, [org]).fetchall()

    summary = f"{org} is mentioned in connection with locations such as " \
              f"{', '.join(p[0] for p in places[:5])}."

    con.execute("""
        INSERT OR REPLACE INTO summaries
        VALUES (?, 'company', ?, NULL, NULL, ?)
    """, [org, summary, ", ".join(p[0] for p in places)])

def summarize_place(place):
    """
    Returns a summary for a given place.
    """
    chunks = con.execute("""
        SELECT c.text
        FROM geo_entities g
        JOIN page_chunks c ON c.url = g.url
        WHERE g.place = ?
        LIMIT 20
    """, [place]).fetchall()

    ents = con.execute("""
        SELECT DISTINCT e.entity
        FROM entities e
        JOIN geo_entities g ON g.url = e.url
        WHERE g.place = ?
    """, [place]).fetchall()

    summary = f"{place} is associated with organizations such as " \
              f"{', '.join(e[0] for e in ents[:5])}."

    con.execute("""
        INSERT OR REPLACE INTO summaries
        VALUES (?, 'place', ?, NULL, ?, NULL)
    """, [place, summary, ", ".join(e[0] for e in ents)])

def main():
    """
    Generates summaries for domains, sectors, companies, and places.
    """
    try:
        # Domain summaries
        domains = con.execute("SELECT DISTINCT domain FROM pages").fetchall()
        print(f"Generating summaries for {min(len(domains), 50)} domains...")
        for i, d in enumerate(domains[:50]):
            try:
                summarize_domain(d[0])
                if i % 10 == 0:
                    print(f"\rProgress (Domains): {i+1}/{min(len(domains), 50)}", end="", flush=True)
            except Exception as e:
                logger.error(f"Failed to summarize domain {d[0]}: {e}")
        print("\nDomain summaries done.")

        # Sector summaries
        sectors = con.execute("SELECT DISTINCT label FROM graph_nodes WHERE type='SECTOR'").fetchall()
        print(f"Generating summaries for {len(sectors)} sectors...")
        for s in sectors:
            try:
                summarize_sector(s[0])
            except Exception as e:
                logger.error(f"Failed to summarize sector {s[0]}: {e}")
        print("Sector summaries done.")

        # Company (ORG) summaries
        orgs = con.execute("SELECT DISTINCT entity FROM entities WHERE label='ORG'").fetchall()
        print(f"Generating summaries for {min(len(orgs), 100)} companies...")
        for i, o in enumerate(orgs[:100]):
            try:
                summarize_company(o[0])
                if i % 10 == 0:
                    print(f"\rProgress (Companies): {i+1}/{min(len(orgs), 100)}", end="", flush=True)
            except Exception as e:
                logger.error(f"Failed to summarize company {o[0]}: {e}")
        print("\nCompany summaries done.")

        # Place summaries
        places = con.execute("SELECT DISTINCT place FROM geo_entities").fetchall()
        print(f"Generating summaries for {min(len(places), 100)} places...")
        for i, p in enumerate(places[:100]):
            try:
                summarize_place(p[0])
                if i % 10 == 0:
                    print(f"\rProgress (Places): {i+1}/{min(len(places), 100)}", end="", flush=True)
            except Exception as e:
                logger.error(f"Failed to summarize place {p[0]}: {e}")
        print("\nPlace summaries done.")

        print("Summaries generated.")

    except Exception as e:
        logger.error(f"Fatal error during summarization: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()


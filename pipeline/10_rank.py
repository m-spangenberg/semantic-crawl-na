import duckdb
from config import DB
con = duckdb.connect(DB)

print("\nTop domains by pages:\n")

res = con.execute("""
SELECT domain, COUNT(*) AS pages
FROM pages
GROUP BY domain
ORDER BY pages DESC
LIMIT 20
""").fetchall()

for d, c in res:
    print(f"{c:5} {d}")

print("\nTop organizations mentioned:\n")

res = con.execute("""
SELECT entity, COUNT(*) AS c
FROM entities
WHERE label='ORG'
GROUP BY entity
ORDER BY c DESC
LIMIT 20
""").fetchall()

for e, c in res:
    print(f"{c:5} {e}")

print("\nMining-related domains:\n")

res = con.execute("""
SELECT domain, COUNT(*) AS c
FROM page_chunks
WHERE text ILIKE '%mining%'
GROUP BY domain
ORDER BY c DESC
LIMIT 20
""").fetchall()

for d, c in res:
    print(f"{c:5} {d}")

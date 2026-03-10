from apscheduler.schedulers.blocking import BlockingScheduler
import duckdb
from mq import enqueue

DB = "na_crawl.duckdb"
sched = BlockingScheduler()


@sched.scheduled_job("interval", hours=24)
def recrawl_domains():
    """
    Schedules domain recrawl tasks every 24 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT domain FROM na_domains
        ORDER BY random()
        LIMIT 100
    """).fetchall()

    for (domain,) in rows:
        enqueue("REFRESH_DOMAIN", {"domain": domain})

    print("Scheduled domain refresh jobs")


@sched.scheduled_job("interval", hours=1)
def chunk_backlog():
    """
    Schedules chunk parsing tasks every hour.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT chunk_id FROM page_chunks
        WHERE chunk_id NOT IN (SELECT chunk_id FROM parsed_chunks)
        LIMIT 500
    """).fetchall()

    for (cid,) in rows:
        enqueue("PARSE_CHUNK", {"chunk_id": cid})

    print("Scheduled chunk parse jobs")


@sched.scheduled_job("interval", minutes=30)
def embed_backlog():
    """
    Schedules chunk embedding tasks every 30 minutes.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT chunk_id FROM page_chunks
        WHERE chunk_id NOT IN (SELECT chunk_id FROM chunk_embeddings)
        LIMIT 500
    """).fetchall()

    for (cid,) in rows:
        enqueue("EMBED_CHUNK", {"chunk_id": cid})

    print("Scheduled embed jobs")


@sched.scheduled_job("interval", hours=6)
def language_detection_backlog():
    """
    Schedules language detection tasks every 6 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM page_languages)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("DETECT_LANGUAGE", {"url": url})

    print("Scheduled language detection jobs")


@sched.scheduled_job("interval", hours=12)
def topic_modeling_backlog():
    """
    Schedules topic modeling tasks every 12 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM page_topics)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("TOPIC_MODELING", {"url": url})

    print("Scheduled topic modeling jobs")


@sched.scheduled_job("interval", hours=12)
def ner_backlog():
    """
    Schedules NER tasks every 12 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM entities)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("NER_PAGE", {"url": url})

    print("Scheduled NER jobs")


@sched.scheduled_job("interval", hours=12)
def geography_backlog():
    """
    Schedules geography extraction tasks every 12 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM geographies)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("EXTRACT_GEOGRAPHY", {"url": url})

    print("Scheduled geography extraction jobs")


@sched.scheduled_job("interval", hours=6)
def sector_backlog():
    """
    Schedules sector classification tasks every 6 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM sectors)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("CLASSIFY_SECTOR", {"url": url})

    print("Scheduled sector classification jobs")


@sched.scheduled_job("interval", hours=24)
def ranking_backlog():
    """
    Schedules page ranking tasks every 24 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM page_ranks)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("RANK_PAGE", {"url": url})

    print("Scheduled page ranking jobs")


@sched.scheduled_job("interval", hours=24)
def graph_backlog():
    """
    Schedules knowledge graph update tasks every 24 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM knowledge_graph)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("UPDATE_KNOWLEDGE_GRAPH", {"url": url})

    print("Scheduled knowledge graph update jobs")


@sched.scheduled_job("interval", hours=24)
def summary_backlog():
    """
    Schedules page summarization tasks every 24 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM page_summaries)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("SUMMARIZE_PAGE", {"url": url})

    print("Scheduled page summarization jobs")


@sched.scheduled_job("interval", hours=24)
def index_backlog():
    """
    Schedules search index update tasks every 24 hours.
    """
    con = duckdb.connect(DB)
    rows = con.execute("""
        SELECT url FROM pages
        WHERE url NOT IN (SELECT DISTINCT url FROM search_index)
        LIMIT 200
    """).fetchall()

    for (url,) in rows:
        enqueue("UPDATE_SEARCH_INDEX", {"url": url})

    print("Scheduled search index update jobs")


if __name__ == "__main__":
    print("Cron scheduler started")
    sched.start()

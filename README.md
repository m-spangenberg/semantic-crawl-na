# demo-semantic-crawl

## Summary

This is a data engineering and applied machine learning showcase project. It demonstrates the ability to architect and implement a production-grade, distributed data pipeline capable of transforming unstructured web data into a corpus that can be analyzed and searched semantically. It covers high-scale crawling with Common Crawl to advanced NLP tasks like BERTopic modeling, Spacy-based NER, and semantic search via Qdrant.

## Pipeline Technical Overview

This project builds a searchable semantic corpus of `*.na` web data. The system discovers domains from Common Crawl, crawls and extracts page content, and enriches it with language detection, topic modeling, sector classification, named-entity recognition, geo-entity extraction, embeddings, ranking, and summarization.

Processed data is stored in structured and vector form, indexed in DuckDB and Qdrant, and connected through a knowledge graph of domains, organizations, topics, sectors, and places. The pipeline is designed as independently scalable workers, orchestrated through scheduled and message-driven processing, and exposed through a REST API for search, summaries, and analytics.

The following steps outline the data pipeline:

1. Extract Domains: Extract all `*.na` domains from the Common Crawl dataset.
2. Crawl Pages: Crawl the extracted domains to collect web pages.
3. Chunk Text: Split the collected web pages into manageable text chunks.
4. Generate Embeddings: Generate semantic embeddings for each text chunk.
5. Detect Language: Identify the language of each text chunk. (e.g., Afrikaans, English, Ovambo, etc.)
6. Model Topics: Identify main topics within the text chunks. (e.g., Agriculture, Education, Health, etc.)
7. Named Entity Recognition (NER): Extract named entities from the text chunks. (Companies, places, etc.)
8. Classify Sectors: Classify topics into economic sectors. (e.g., Public, Private, NGO, etc.)
9. Rank Domains: Rank pages based on relevance and quality. (page count, entity mentions, keyword hits).
10. Knowledge Graph: Generate a knowledge graph of entities and their relationships.
12. Indexing: Indexes DuckDB database into Qdrant vector search engine.
13. Search using Qdrant: Utilize Qdrant for scalable HNSW ANN search capabilities.

Each step is implemented as an independent worker that can be scaled horizontally with multiple instances.

## Workers (TODO)

The pipeline consists of the following workers:

- chunk, crawl, embed, geo, graph, language, ner, rank, sector, summary, topic

## Deployment

Each layer of the pipeline can be deployed independently using Docker containers or Kubernetes for orchestration.

## API

The API exposes the following endpoints:

```
/search
/topics
/companies
/domains/{domain}
/summary/domain/{domain}
/summary/company/{org}
/summary/sector/{sector}
/summary/place/{region}
/statistics
/health
```

## Dependencies

This project makes use of the following: [Common Crawl](https://commoncrawl.org/) for extracting `*.na` domains, [FastAPI](https://fastapi.tiangolo.com/) for the REST API, [DuckDB](https://duckdb.org/) for structured data storage, [Qdrant](https://qdrant.tech/) as the vector search engine for ANN semantic search, [Sentence Transformers](https://www.sbert.net/) for generating semantic embeddings, [BERTopic](https://maartengr.github.io/BERTopic/) for topic modeling, [Redis](https://redis.io/) for caching and message brokering, [APScheduler](https://apscheduler.readthedocs.io/) for scheduling periodic tasks, [trafilatura](https://trafilatura.readthedocs.io/) for web crawling and text extraction, [tldextract](https://github.com/john-kurkowski/tldextract) for parsing top-level domains, [HTTPX](https://www.python-httpx.org/) for asynchronous HTTP requests, [SpaCy](https://spacy.io/) for NLP tasks including NER and tokenization, [langid](https://github.com/saffsd/langid.py) for language detection, [NumPy](https://numpy.org/) for numerical computing, and [Pandas](https://pandas.pydata.org/) for data manipulation.

**Gotchas**:

- You can interogate commoncrawl using: `curl -s "https://index.commoncrawl.org/CC-MAIN-2025-51-index?url=*.na&output=json" | head -n 10` to get a sample of `*.na` domains.
- Found GPU0 NVIDIA GeForce GTX 1060 6GB which is of cuda capability 6.1. Minimum and Maximum cuda capability supported by this version of PyTorch is (7.0) - (12.0). NVIDIA GeForce GTX 1060 6GB with CUDA capability sm_61 is not compatible with the current PyTorch installation. The current PyTorch install supports CUDA capabilities sm_70 sm_75 sm_80 sm_86 sm_90 sm_100 sm_120. Will have to use DEVICE = "cpu".
- Spacy runs into issues with UV due to UV not having pip, so use: `uv pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl` to downoad the spacy model and then `uv pip install en_core_web_sm-3.8.0-py3-none-any.whl` to install it.
- When reindexing, delete duckdb data and re-run index to Qdrant: `duckdb data/na_crawl.duckdb "DELETE FROM qdrant_indexed;" && uv run pipeline/13_index.py`
- The `seeds.txt` file can be expanded with additional domain URLs.
- Google Search can be queried using `<namibian keywords> -site:.na` to extract non .na results.

## Usage

Here's some example output from running each worker in the pipeline:

### Domain Extraction

```bash
uv run main.py only 1_domains.py

# ================================================================================
# Running 1_domains.py
# ================================================================================
# Querying CC index for *.na ...
# *.na: 12579 records processed.
# Querying CC index for *.com.na ...
# *.com.na: 13465 records processed.
# ...SNIP...
# Querying CC index for *.co.na ...
# *.co.na: 3532 records processed.

# Done. Unique domains: 465
```

### Page Crawling

```bash
uv run main.py only 2_pages.py

# ================================================================================
# Running 2_pages.py
# ================================================================================
# Starting fetch for 313 domains...
# 2025-02-17 14:33:15,295 - INFO - HTTP Request: GET https://aht.com.na "HTTP/1.1 503 Service Unavailable"
# ...SNIP...
# 2025-02-17 14:34:45,582 - INFO - HTTP Request: GET https://jumia.co.na "HTTP/1.1 530 "
# Progress: 313/313 | Successful: 231
```

### Text Chunking

```bash
uv run main.py only 3_chunk.py

# ================================================================================
# Running 3_chunk.py
# ================================================================================
# Pages to chunk: 231
# Progress: 231/231 pages | Chunks: 327
# Done. Total chunks in database: 327
```

### Embedding Generation

```bash
uv run main.py only 4_embed.py

# ================================================================================
# Running 4_embed.py
# ================================================================================
# 2025-02-17 16:03:50,719 - INFO - Loading model: all-MiniLM-L6-v2 on cpu
# 2025-02-17 16:03:50,720 - INFO - Load pretrained SentenceTransformer: all-MiniLM-L6-v2
# Chunks to embed: 327
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 2/2 [00:02<00:00,  1.08s/it]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 2/2 [00:02<00:00,  1.02s/it]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 2/2 [00:01<00:00,  1.05it/s]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 2/2 [00:02<00:00,  1.22s/it]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 2/2 [00:02<00:00,  1.28s/it]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00,  2.94it/s]
# Progress: 327/327 | Current batch size: 7
# Done. Total embeddings in database: 327
```

### Language Detection

```bash
uv run main.py only 5_lang.py

# ================================================================================
# Running 5_lang.py
# ================================================================================
# Pages for language detection: 231
# 2025-02-17 16:16:38,729 - INFO - initializing identifier
# Progress: 231/231 | Last: en (-8194.08)
# Done. Total language records: 231
```

### Topic Modeling

```bash
uv run main.py only 6_topic.py

# ================================================================================
# Running 6_topic.py
# ================================================================================
# Fitting topic model on 327 chunks...
# Done. Processed 327 chunk assignments and 2 topic labels.
```

### Named Entity Recognition (NER)

```bash
uv run main.py only 7_ner.py

# ================================================================================
# Running 7_ner.py
# ================================================================================
# Starting NER on 231 pages...
# Progress: 231/231 pages | Entities in batch: 185
# Done. Total entity records in database: 6504
```

### Geo-entity Extraction

```bash
uv run main.py only 8_geo.py

# ================================================================================
# Running 8_geo.py
# ================================================================================
# Starting geographical entity extraction on 231 pages...
# Progress: 231/231 pages | Saved: 59 entriess
# Done. Total geographical records in database: 1060
```

### Sector Classification

```bash
uv run main.py only 9_sector.py

# ================================================================================
# Running 9_sector.py
# ================================================================================
# 2025-02-17 16:45:30,698 - INFO - Loading model: all-MiniLM-L6-v2 on cpu
# 2025-02-17 16:45:30,698 - INFO - Load pretrained SentenceTransformer: all-MiniLM-L6-v2
# 2025-02-17 16:45:35,462 - INFO - Pre-calculating sector embeddings...
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 40.30it/s]
# Batches: 100%|███████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 106.73it/s]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 88.65it/s]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 95.56it/s]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 95.08it/s]
# Batches: 100%|███████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 115.75it/s]
# Batches: 100%|███████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 107.32it/s]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 91.99it/s]
# Starting sector classification for 2 topics...
# Batches: 100%|███████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 123.33it/s]
# Batches: 100%|████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 86.11it/s]
# Progress: 2/2 | Last: health (0.09)
# Done. Total sector records: 2
```

### Domain Ranking

```bash
uv run main.py only 10_rank.py

# ================================================================================
# Running 10_rank.py
# ================================================================================

# Top domains by pages:

#     1 accommodation.com.na
#     1 advantage.com.na
#     ...SNIP...

# Top organizations mentioned:

#    57 Annique
#    28 the Success Guide
#     ...SNIP...

# Mining-related domains:

#     4 eia-tracker.org.na
#     3 chamberofmines.org.na
#     ...SNIP...
```

### Knowledge Graph Construction

```bash
uv run main.py only 11_graph.py

# ================================================================================
# Running 11_graph.py
# ================================================================================
# Inserted DOMAIN nodes: 347
# Inserted ORG nodes: 1794
# Inserted TOPIC nodes: 2
# Inserted SECTOR nodes: 2
# Inserted PLACE nodes: 396
# ORG→DOMAIN edges: 1897
# ORG↔ORG edges: 37
# DOMAIN→TOPIC edges: 304
# TOPIC→SECTOR edges: 2
```

### Summarization

```bash
uv run main.py only 12_summary.py

# ================================================================================
# Running 12_summary.py
# ================================================================================
# Generating summaries for 50 domains...
# Progress (Domains): 41/50
# Domain summaries done.
# Generating summaries for 2 sectors...
# Sector summaries done.
# Generating summaries for 100 companies...
# Progress (Companies): 91/100
# Company summaries done.
# Generating summaries for 100 places...
# Progress (Places): 91/100
# Place summaries done.
# Summaries generated.
```

### Indexing into Qdrant

```bash
uv run main.py only 13_index.py

# ================================================================================
# Running 13_index.py
# ================================================================================
# 2025-02-17 17:45:33,174 - INFO - Creating collection: na_chunks
# Indexing 458 chunks into Qdrant...
# Progress: 400/458
# Done. Successfully indexed 458 new chunks. Total indexed: 458
```

### Search using Qdrant

```bash
uv run main.py only 14_search.py

# Search (or 'exit' to quit): Travel
# Batches: 100%|███████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 1/1 [00:00<00:00, 109.98it/s]

# --------------------------------------------------------------------------------
# [0.4623] https://elitetravel.com.na (elitetravel.com.na)
# Snippet: Where Every Journey Has a Purpose At Elite Travel Planners, we design seamless travel experiences – from beach escapes to business trips – so you can ...
# ----------------------------------------
# [0.3561] https://anta.com.na (anta.com.na)
# Snippet: IATA calls for end of Travel Bans Geneva – The International Air Transport Association (IATA) called for governments to follow World Health Organizati...
# ----------------------------------------
# [0.3457] https://aluxtravel.com.na (aluxtravel.com.na)
# Snippet: Luxury Safaris, Crafted for the Explorer in You Tailor-made self-drive and guided journeys across Namibia’s most breathtaking landscapes. Self-Drive T...
# ----------------------------------------
# [0.3275] https://elegant.com.na (elegant.com.na)
# Snippet: The Elegant Collection is the operating arm of a small collection of properties situated in Namibia. The business was created by a handful of Namibian...
# ----------------------------------------
# [0.3269] https://alpha.com.na (alpha.com.na)
# Snippet: Linking you to your customers. We work with companies of all industries to provide custom-specific solutions and provide optimal efficiency, all suppo...
# ----------------------------------------
```

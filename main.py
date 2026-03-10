import os
import subprocess
import sys

STAGES = [
    ("1_domains.py", "Harvest domains"),
    ("2_pages.py", "Harvest URLs & pages"),
    ("3_chunk.py", "Chunk pages"),
    ("4_embed.py", "Embed chunks"),
    ("5_lang.py", "Language detection"),
    ("6_topic.py", "Topic modeling"),
    ("7_ner.py", "Named entity extraction"),
    ("8_geo.py", "Geographical entity extraction"),
    ("9_sector.py", "Sector classification"),
    ("10_rank.py", "Domain ranking and statistics"),
    ("11_graph.py", "Knowledge graph construction"),
    ("12_summary.py", "Summarization"),
    ("13_index.py", "ANN indexing"),
    ("14_search.py", "Interactive search"),
]

def run(stage):
    """
    Starts a provided stage as a subprocess with proper python path.
    """
    print("\n" + "=" * 80)
    print(f"Running {stage}")
    print("=" * 80)
    env = os.environ.copy()
    env["PYTHONPATH"] = os.getcwd()
    subprocess.run([sys.executable, f"pipeline/{stage}"], env=env, check=True)

def main():
    if len(sys.argv) == 1:
        for s, _ in STAGES:
            run(s)

    elif sys.argv[1] == "from":
        start = sys.argv[2]
        found = False
        for s, _ in STAGES:
            if s == start:
                found = True
            if found:
                run(s)

    elif sys.argv[1] == "only":
        run(sys.argv[2])

    elif sys.argv[1] == "range":
        start = sys.argv[2]
        end = sys.argv[3]
        found = False
        for s, _ in STAGES:
            if s == start:
                found = True
            
            if found:
                run(s)
                
            if s == end:
                break

    else:
        print("Usage:")
        print("  python main.py -- run all stages")
        print("  python main.py from 4_embed.py")
        print("  python main.py only 10_search.py")
        print("  python main.py range 1_domains.py 12_summary.py")
        print("Available stages:")
        for s, desc in STAGES:
            print(f"  {s}: {desc}")

if __name__ == "__main__":
    main()

"""Compare exact and approximate search on the loaded notices.

Usage: python benchmark.py          (after: python campus.py load notices.jsonl)
"""
import statistics
import sys
import time

from embedder import from_environment
from store import connect

K = 10
QUESTIONS = [
    "ল্যাব বন্ধ থাকবে কবে?", "When is the Calculus class test?", "মিডটার্ম পেছানোর নোটিশ",
    "assignment জমার শেষ দিন", "make-up quiz for Physics", "Marketing seminar registration",
    "Where do I collect my Accounting script?", "শিক্ষকের office hour বদলেছে?",
    "Machine Learning project team list", "Operating Systems lab maintenance",
    "Pharmacology পরীক্ষার কক্ষ কোনটি?", "Constitutional Law results", "Probability class test",
    "আগামী মাসে কী কী seminar আছে?", "Technical Writing assignment deadline",
    "Structural Design মিডটার্ম", "Phonetics office hour", "Yarn Technology lab closed",
    "Research Methods make-up quiz", "Microeconomics ফল প্রকাশ"]
QUERY = "SELECT id FROM passages {where} ORDER BY embedding <=> %s LIMIT %s"


def run(db, vectors, where: str = "") -> tuple[list[list[str]], float]:
    """Return the ids for every question and the median time in milliseconds."""
    query, found, times = QUERY.format(where=where), [], []
    for vector in vectors:
        db.execute(query, [vector, K]).fetchall()  # warm the cache, not timed
        start = time.perf_counter()
        rows = db.execute(query, [vector, K]).fetchall()
        times.append((time.perf_counter() - start) * 1000)
        found.append([row[0] for row in rows])
    return found, statistics.median(times)


def recall(truth: list[list[str]], found: list[list[str]]) -> float:
    """The share of the true nearest ids that the search also returned."""
    return sum(len(set(t) & set(f)) for t, f in zip(truth, found)) / sum(map(len, truth))


def report(name: str, truth, result) -> None:
    found, median = result
    returned = sum(map(len, found)) / len(found)
    worst = min(recall([t], [f]) for t, f in zip(truth, found))
    print(f"{name:<34} {recall(truth, found):>6.2f} {worst:>6.2f} {returned:>9.1f} {median:>10.1f}")


def build(db, sql: str) -> None:
    db.execute("DROP INDEX IF EXISTS passages_vector")
    start = time.perf_counter()
    db.execute(sql)
    size = db.execute("SELECT pg_size_pretty(pg_relation_size('passages_vector'))").fetchone()[0]
    print(f"-- index built in {time.perf_counter() - start:.0f} s, {size}")


def main() -> int:
    vectors = from_environment().embed(QUESTIONS)
    small = "WHERE department = 'STA'"
    with connect() as db:
        db.execute("SET maintenance_work_mem = '512MB'")
        db.execute("SET max_parallel_workers_per_gather = 0")  # one worker, simpler to compare
        db.execute("DROP INDEX IF EXISTS passages_vector")
        db.execute("DROP INDEX IF EXISTS passages_department")
        db.execute("VACUUM ANALYZE passages")
        rows, few = db.execute(f"SELECT count(*), count(*) FILTER ({small}) FROM passages").fetchone()
        print(f"{rows} rows, {few} of them STA\n\n{'search':<34} {'recall':>6} {'worst':>6}"
              f" {'returned':>9} {'median ms':>10}")
        exact, exact_small = run(db, vectors), run(db, vectors, small)
        report("exact", exact[0], exact)

        build(db, "CREATE INDEX passages_vector ON passages USING hnsw (embedding vector_cosine_ops)")
        db.execute("SET enable_seqscan = off")  # benchmark only: force the vector index
        for ef in (10, 40, 200, 1000):
            db.execute(f"SET hnsw.ef_search = {ef}")
            report(f"hnsw ef_search={ef}", exact[0], run(db, vectors))

        db.execute("SET hnsw.ef_search = 40")
        print("\n-- with the filter department = 'STA'")
        report("exact", exact_small[0], exact_small)
        for mode in ("off", "strict_order"):
            db.execute(f"SET hnsw.iterative_scan = {mode}")
            report(f"hnsw iterative_scan={mode}", exact_small[0], run(db, vectors, small))
        db.execute("RESET enable_seqscan")
        db.execute("CREATE INDEX passages_department ON passages (department)")
        db.execute("ANALYZE passages")
        report("btree on department (exact)", exact_small[0], run(db, vectors, small))
        plan = db.execute("EXPLAIN " + QUERY.format(where=small), [vectors[0], K]).fetchall()
        print("   plan uses:", next(r[0].split("on ")[-1].split()[0] for r in plan if "Index" in r[0]))

        print()
        build(db, "CREATE INDEX passages_vector ON passages"
                  " USING ivfflat (embedding vector_cosine_ops) WITH (lists = 20)")
        db.execute("SET enable_seqscan = off")
        for probes in (1, 4, 10):
            db.execute(f"SET ivfflat.probes = {probes}")
            report(f"ivfflat probes={probes}", exact[0], run(db, vectors))
    return 0


if __name__ == "__main__":
    sys.exit(main())

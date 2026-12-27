"""How do permissions change recall and speed? 20,000 notices, groups of four sizes, 20 tenants.

Usage: python benchmark_acl.py       (needs the notices of chapter 14 in OWNER_DATABASE_URL)
"""
import os
import statistics
import sys
import time

import psycopg
from pgvector.psycopg import register_vector

from benchmark import K, QUESTIONS, recall
from embedder import from_environment

SETUP = """
DROP TABLE IF EXISTS notices, notices_by_tenant;
SELECT setseed(0.19);
CREATE TABLE notices AS
    SELECT id, body, embedding, 't' || (row_number() OVER (ORDER BY random()) % 20) AS tenant,
           array_remove(ARRAY['board',
               CASE WHEN random() < 0.5 THEN 'half' END, CASE WHEN random() < 0.1 THEN 'tenth' END,
               CASE WHEN random() < 0.01 THEN 'hundredth' END,
               CASE WHEN random() < 0.001 THEN 'few' END], NULL) AS acl
    FROM passages;
CREATE INDEX notices_vector ON notices USING hnsw (embedding vector_cosine_ops);
CREATE TABLE notices_by_tenant (LIKE notices) PARTITION BY LIST (tenant);
DO $$ BEGIN FOR i IN 0..19 LOOP
    EXECUTE format('CREATE TABLE notices_t%s PARTITION OF notices_by_tenant FOR VALUES IN (%L)',
                   i, 't' || i);
END LOOP; END $$;
INSERT INTO notices_by_tenant SELECT * FROM notices;
ALTER TABLE notices ENABLE ROW LEVEL SECURITY;
CREATE POLICY readable ON notices FOR SELECT TO kb_reader
    USING (acl && string_to_array(current_setting('app.groups', true), ','));
GRANT SELECT ON notices TO kb_reader;
"""
ORDER = "ORDER BY embedding <=> %s LIMIT %s"


def run(db, sql: str, vectors) -> tuple[list[list[str]], float]:
    found, times = [], []
    for vector in vectors:
        db.execute(sql, [vector, K]).fetchall()  # warm the cache, not timed
        start = time.perf_counter()
        rows = db.execute(sql, [vector, K]).fetchall()
        times.append((time.perf_counter() - start) * 1000)
        found.append([row[0] for row in rows])
    return found, statistics.median(times)


def path(db, sql: str, vector) -> str:
    plan = " ".join(r[0] for r in db.execute("EXPLAIN " + sql, [vector, K]).fetchall())
    return ("vector" if "notices_vector" in plan else "acl" if "notices_acl" in plan
            else "seq scan")


def line(name: str, truth, result, note: str) -> None:
    found, ms = result
    returned = sum(map(len, found)) / len(found)
    print(f"{name:<34} {recall(truth, found):>6.2f} {returned:>8.1f} {ms:>7.1f}  {note}")


def main() -> int:
    vectors = from_environment().embed(QUESTIONS)
    # Without prepare_threshold=None the driver keeps an old plan, and our SETs change nothing
    with psycopg.connect(os.environ["OWNER_DATABASE_URL"], autocommit=True,
                         prepare_threshold=None) as db:
        register_vector(db)
        db.execute("SET maintenance_work_mem = '512MB'")
        db.execute(SETUP)
        db.execute("VACUUM ANALYZE notices")
        db.execute("ANALYZE notices_by_tenant")
        db.execute("SET max_parallel_workers_per_gather = 0")
        print(f"{'readable rows, method':<34} {'recall':>6} {'returned':>8} {'ms':>7}  index used")
        truths = {}
        for group in ("half", "tenth", "hundredth", "few"):
            where = f"WHERE acl && ARRAY['{group}']"
            rows = db.execute(f"SELECT count(*) FROM notices {where}").fetchone()[0]
            sql = f"SELECT id FROM notices {where} {ORDER}"
            db.execute("SET enable_indexscan = off")
            truths[group] = run(db, sql, vectors)[0]
            db.execute("RESET enable_indexscan")
            # filter after: take the 40 nearest, then drop what is not allowed
            after = (f"SELECT id FROM (SELECT * FROM notices ORDER BY embedding <=> %s LIMIT 40) n"
                     f" {where} LIMIT %s")
            line(f"{rows}, filter after 40 nearest", truths[group], run(db, after, vectors), "vector")
            db.execute("SET enable_seqscan = off")
            db.execute("SET enable_bitmapscan = off")
            line(f"{rows}, vector index", truths[group], run(db, sql, vectors),
                 path(db, sql, vectors[0]))
            db.execute("RESET enable_seqscan")
            db.execute("RESET enable_bitmapscan")
        db.execute("CREATE INDEX notices_acl ON notices USING gin (acl)")
        db.execute("ANALYZE notices")
        print("\n-- as kb_reader: only the policy filters, PostgreSQL chooses the index")
        db.execute("SET ROLE kb_reader")
        sql = f"SELECT id FROM notices {ORDER}"
        for group, truth in truths.items():
            db.execute("SELECT set_config('app.groups', %s, false)", [group])
            line(f"group {group}", truth, run(db, sql, vectors), path(db, sql, vectors[0]))
        db.execute("RESET ROLE")

        print("\n-- one tenant of 20, 1000 rows each")
        exact = f"SELECT id FROM notices_by_tenant WHERE tenant = 't7' {ORDER}"
        truth = run(db, exact, vectors)
        db.execute("SET enable_seqscan = off")
        shared = f"SELECT id FROM notices WHERE tenant = 't7' {ORDER}"
        line("shared table, vector index", truth[0], run(db, shared, vectors),
             path(db, shared, vectors[0]))
        line("own partition, exact", truth[0], truth, "none needed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

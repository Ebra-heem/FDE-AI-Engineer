"""Milestone 3: PostgreSQL finds by meaning and by word, and guards the permissions."""

import re

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from .embed import embed
from .pieces import words

# Two lists, joined by place, not by score: 1 / (60 + place) as in chapter 17
SEARCH = """
WITH meaning AS (
    SELECT id, row_number() OVER (ORDER BY vector <=> %(vector)s, id) AS place
    FROM pieces ORDER BY place LIMIT 20
), word AS (
    SELECT id, row_number() OVER (ORDER BY ts_rank(words, query) DESC, id) AS place
    FROM pieces, CAST(%(query)s AS tsquery) AS query
    WHERE words @@ query ORDER BY place LIMIT 20
)
SELECT p.id, p.file, p.body AS text
FROM pieces p LEFT JOIN meaning m USING (id) LEFT JOIN word w USING (id)
WHERE m.id IS NOT NULL OR w.id IS NOT NULL
ORDER BY coalesce(1.0 / (60 + m.place), 0) + coalesce(1.0 / (60 + w.place), 0) DESC, p.id
LIMIT %(top)s
"""


def connect(url: str) -> psycopg.Connection:
    db = psycopg.connect(url, row_factory=dict_row)
    register_vector(db)
    return db


def ts_query(question: str) -> str:
    """Only codes: fx-991CW, CSE-2203. Common words such as "the" and "fee" pull up
    English documents for a question whose answer stands in a Bangla one.

    Every word in quotes, so that a visitor cannot write search operators.
    """
    codes = [
        w for w in words(question) if re.search(r"\d", w) and re.search("[a-z]", w)
    ]
    return " | ".join(f"'{code}'" for code in codes) or "'-'"


def search(db, question: str, groups: list[str], top: int = 4) -> list[dict]:
    if any("," in group for group in groups):
        raise ValueError("a comma in a group name would make two groups of one")
    values = {
        "vector": embed([question])[0], "query": ts_query(question), "top": top
    }  # fmt: skip
    with db.transaction():
        # `true`: only for this transaction. The next user of the connection starts empty
        db.execute(
            "SELECT set_config('app.groups', %s, true)", (",".join(["all", *groups]),)
        )
        return db.execute(SEARCH, values).fetchall()

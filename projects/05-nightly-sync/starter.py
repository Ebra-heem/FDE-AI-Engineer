"""Project 5: keep the index equal to the source every night, and pay only for what changed."""
from company import RateLimited


class ShrinkError(Exception):
    """The source suddenly lists far fewer documents. A person must look first."""


def sync(source, embedder, store, sleep, max_shrink: float = 0.2) -> dict:
    """Make store.rows match the source.

    - Read every page. On RateLimited, sleep(error.retry_after) and repeat that page,
      at most 5 tries for each page; then let the error out.
    - Embed only new or changed text. Do not trust updated_at.
    - A changed group list must reach the store without a new embedding.
    - Remove documents that the source no longer lists.
    - If more than max_shrink of the stored documents would be removed, raise ShrinkError.
    - If anything fails, the store stays exactly as it was. Call store.apply at most once,
      and not at all when nothing changed.

    Return {"embedded": texts embedded, "regrouped": rows with only new groups, "deleted": rows removed}.
    """
    raise NotImplementedError

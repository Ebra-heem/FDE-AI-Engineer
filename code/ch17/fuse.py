"""Merge ranked lists whose scores cannot be compared."""


def rrf(rankings: list[list], c: int = 60) -> list:
    """Reciprocal Rank Fusion: each list gives 1 / (c + rank) points to its items."""
    points: dict = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            points[item] = points.get(item, 0) + 1 / (c + rank)
    return sorted(points, key=lambda item: -points[item])  # ties keep the first list's order


def lead_with(exact: list, others: list) -> list:
    """Exact hits first, then everything else, each item once."""
    return list(dict.fromkeys([*exact, *others]))

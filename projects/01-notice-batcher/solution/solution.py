"""Reference solution: remove repeats, then best-fit decreasing with binary search."""
from bisect import bisect_left, insort

from tokens import count_tokens


def plan(notices: list[dict], instruction_tokens: int, limit: int, reply_tokens: int) -> dict:
    room = limit - instruction_tokens
    first_with: dict[str, str] = {}
    same_as: dict[str, str] = {}
    too_long: list[str] = []
    sizes: list[tuple[int, str]] = []
    for notice in notices:
        text = " ".join(notice["body"].split())
        if text in first_with:
            same_as[notice["id"]] = first_with[text]
            continue
        first_with[text] = notice["id"]
        size = count_tokens(notice["body"]) + reply_tokens
        if size > room:
            too_long.append(notice["id"])
        else:
            sizes.append((size, notice["id"]))

    batches: list[list[str]] = []
    free: list[tuple[int, int]] = []  # (room left, batch number), always sorted
    for size, notice_id in sorted(sizes, key=lambda item: -item[0]):  # big ones first
        place = bisect_left(free, (size, -1))  # the fullest batch that still has room
        if place == len(free):
            left, number = room, len(batches)
            batches.append([])
        else:
            left, number = free.pop(place)
        batches[number].append(notice_id)
        insort(free, (left - size, number))
    return {"batches": batches, "same_as": same_as, "too_long": too_long}

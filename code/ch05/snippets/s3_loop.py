def shorten(text: str, limit: int = 12) -> str:
    """Return text cut to limit characters, with a mark if it was cut."""
    if len(text) <= limit:
        return text
    return text[:limit] + "..."


titles = ["Exam", "Hostel seat allocation", "Library hours"]
for number, title in enumerate(titles, start=1):
    print(number, shorten(title))

long_titles = [title for title in titles if len(title) > 12]
print(long_titles)

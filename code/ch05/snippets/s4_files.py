import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "notice.txt"

    path.write_text("ভর্তি ফি\nশেষ তারিখ\n", encoding="utf-8")
    lines = path.read_text(encoding="utf-8").splitlines()
    print(len(lines), lines[0])

    with open(path, "w", encoding="utf-8") as file:
        file.write("new\n")
    print(path.read_text(encoding="utf-8").splitlines())

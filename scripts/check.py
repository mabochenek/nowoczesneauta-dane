"""Run locally before publication and again on GitHub. No external dependencies."""
import csv
import json
import re
import struct
import subprocess
from pathlib import Path

allowed = {
    ".gitattributes", "README.md", "LICENSE.md", "SCHEMA.md", ".github/workflows/check.yml",
    "scripts/check.py", "data/2026-09-08/miejscowosci.csv", "data/marki.csv",
    "media/Chinskie-auta-w-Polsce.pdf", "media/README.md", "media/marki.md",
    "media/miasta.md", "media/siec-sprzedazy.md", "media/porownaj-miasta.html",
}
for folder, size in [("poziome", (1600, 900)), ("pionowe", (1080, 1350))]:
    for name in ("01-warszawa-krakow", "02-jeden-punkt", "03-siec", "04-szesc-miast"):
        file = Path("media", folder, name + ".png")
        assert struct.unpack(">II", file.read_bytes()[16:24]) == size
        allowed.add(file.as_posix())

tracked = set(subprocess.check_output(["git", "ls-files"], text=True).splitlines())
assert tracked == allowed, tracked ^ allowed

def table(name, header):
    with Path("data", name).open(encoding="utf-8-sig", newline="") as stream:
        first, *rows = csv.reader(stream, delimiter=";")
    assert first == header.split("|") and all(len(row) == len(first) for row in rows)
    return rows

cities = table("2026-09-08/miejscowosci.csv", "Pozycja|Miejscowość|Punkty|Marki|Stan danych")
assert len(cities) == len({row[1] for row in cities}) == 145
values = []
for number, (pos, city, points, brands, date) in enumerate(cities, 1):
    assert str(number) == pos and date == "2026-09-08"
    assert re.fullmatch(r"[A-Za-zĄąĆćĘęŁłŃńÓóŚśŹźŻż][A-Za-zĄąĆćĘęŁłŃńÓóŚśŹźŻż .-]*", city)
    assert all(re.fullmatch(r"[1-9][0-9]?", count) for count in (points, brands))
    values.append(dict(n=city, p=int(points), m=int(brands)))
pairs = [(row["p"], row["m"]) for row in values]
assert pairs == sorted(pairs, reverse=True) and sum(p for p,m in pairs) == 487
assert sum(p == 1 for p,m in pairs) == 74 and sum(p == 1 and m > 1 for p,m in pairs) == 22
assert sum(p >= 10 for p,m in pairs) == 13 and sum(p for p,m in pairs if p >= 10) == 198
comparison = Path("media/porownaj-miasta.html").read_text(encoding="utf-8")
assert json.loads(comparison.split("const cities=",1)[1].split(";\n",1)[0]) == values
assert "/salony/" not in comparison
brands = table("marki.csv", "Marka|Liczba modeli|Stan modeli|Punkty marki|Stan punktów")
assert len(brands) == len(set(r[0] for r in brands)) == 30
for name, models, model_date, points, point_date in brands:
    assert re.fullmatch("[a-zA-Z ]+", name)
    assert all(re.fullmatch("[1-9][0-9]?", n) for n in (models, points))
    assert model_date == "2026-10-07" and point_date == "2026-09-08"
assert sum(int(r[1]) for r in brands) == 148
assert max((int(r[1]), r[0]) for r in brands) == (18, "BYD")
assert max((int(r[3]), r[0]) for r in brands) == (64, "MG")
for file in [*Path(".").glob("*.md"), *Path("media").glob("*.md")]:
    for href in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
        if not href.startswith(("https://", "#", "mailto:")):
            assert (file.parent / href.split("#")[0]).is_file(), (file, href)
print("OK: 145 miejscowości, 30 marek, 2 tabele, 8 grafik, porównywarka i linki.")

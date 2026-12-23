import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "python" / "src" / "crssio" / "data"


def read_numeric_rows(
    path: Path, columns: tuple[int, int]
) -> list[tuple[float, float]]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.reader(stream)
        next(rows)
        return [(float(row[columns[0]]), float(row[columns[1]])) for row in rows]


def test_elevation_tables_match_data_raw():
    reservoirs = ("bluemesa", "flaminggorge", "mead", "navajo", "powell")
    for reservoir in reservoirs:
        source = ROOT / "data-raw" / f"{reservoir}ElevationVolume.csv"
        packaged = DATA / "elevation_volume" / f"{reservoir}.csv"

        with packaged.open(newline="", encoding="utf-8-sig") as stream:
            reader = csv.reader(stream)
            assert next(reader) == ["Elevation", "Storage"]
            packaged_rows = [(float(row[0]), float(row[1])) for row in reader]

        assert packaged_rows == read_numeric_rows(source, (0, 1))


def test_paleo_flow_tables_match_data_raw():
    datasets = {
        "meko2017": "meko2017.csv",
        "woodhouse": "woodhouse_leesB.csv",
    }
    for dataset, source_name in datasets.items():
        source = ROOT / "data-raw" / source_name
        packaged = DATA / "paleo" / f"{dataset}.csv"

        with source.open(newline="", encoding="utf-8-sig") as stream:
            source_rows = list(csv.DictReader(stream))
        with packaged.open(newline="", encoding="utf-8-sig") as stream:
            packaged_rows = list(csv.DictReader(stream))

        assert [row["period"] for row in packaged_rows] == [
            f"{int(row['water_year']):04d}-09" for row in source_rows
        ]
        np.testing.assert_array_equal(
            [float(row["LeesFerry"]) for row in packaged_rows],
            [float(row["lees_ferry"]) for row in source_rows],
        )


def test_sacramento_year_type_matches_raw_snapshot():
    source = ROOT / "data-raw" / "sacramentoYearType.csv"
    packaged = DATA / "sacramento" / "year_type.csv"

    with source.open(newline="", encoding="utf-8-sig") as stream:
        source_rows = list(csv.DictReader(stream))
    with packaged.open(newline="", encoding="utf-8-sig") as stream:
        packaged_rows = list(csv.DictReader(stream))

    assert packaged_rows == source_rows


def test_sacramento_paleo_volume_matches_source():
    from crssio._data import _load_sacramento_paleo_volume

    source = ROOT / "data-raw" / "sacramentofourupdate.txt"
    records = []
    for line in source.read_text(encoding="utf-8").splitlines()[3:]:
        columns = line.split()
        if len(columns) >= 2 and columns[0].isdigit():
            records.append((f"{int(columns[0]):04d}-12", float(columns[1])))

    packaged = _load_sacramento_paleo_volume()
    assert packaged.index.astype(str).tolist() == [period for period, _ in records]
    np.testing.assert_array_equal(
        packaged["WY_vol"].to_numpy(),
        np.array([value for _, value in records]),
    )


def test_elevation_loader_caches_read_only_arrays():
    from crssio._data import _load_elevation_volume

    elevations, storage = _load_elevation_volume("powell")
    cached_elevations, cached_storage = _load_elevation_volume("powell")

    assert elevations is cached_elevations
    assert storage is cached_storage
    assert not elevations.flags.writeable
    assert not storage.flags.writeable

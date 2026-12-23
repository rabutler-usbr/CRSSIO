from io import BytesIO
from pathlib import Path

import pandas as pd

from crssio import sacramento

ROOT = Path(__file__).resolve().parents[2]


def test_default_sacramento_data_is_packaged(monkeypatch, tmp_path):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Default Sacramento retrieval must not access the network")

    monkeypatch.setattr(sacramento, "urlopen", fail_if_called)
    monkeypatch.chdir(tmp_path)

    result = sacramento.sac_year_type_get()

    assert isinstance(result.index, pd.PeriodIndex)
    assert result.index[0] == pd.Period("1906-09", freq="M")
    assert result.index[-1] >= pd.Period("2019-09", freq="M")
    assert result.columns.tolist() == ["YrTypeNum"]


def test_live_sacramento_retrieval_uses_the_page_parser(monkeypatch):
    snapshot = (ROOT / "data-raw" / "sacrementoData.txt").read_text(
        encoding="utf-8"
    )
    html = f"<html><body><pre>{snapshot}</pre></body></html>".encode("utf-8")
    monkeypatch.setattr(
        sacramento,
        "urlopen",
        lambda *args, **kwargs: BytesIO(html),
    )

    result = sacramento.sac_year_type_get(live=True)

    assert result.index[0] == pd.Period("1906-09", freq="M")
    assert result.index[-1] == pd.Period("2019-09", freq="M")
    assert result["YrTypeNum"].iloc[0] == 5


def test_packaged_resource_loaders_are_cached_and_return_safe_frames():
    from crssio._data import _load_period_data, _load_sacramento_year_type

    before_hits = _load_period_data.cache_info().hits
    first = _load_sacramento_year_type()
    first.iloc[0, 0] = -1
    second = _load_sacramento_year_type()

    assert second.iloc[0, 0] != -1
    assert _load_period_data.cache_info().hits > before_hits

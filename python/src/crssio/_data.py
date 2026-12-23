"""Cached access to packaged CRSSIO data files."""

from functools import cache
from importlib.resources import files

import numpy as np
import pandas as pd


@cache
def _read_csv(relative_path: str) -> pd.DataFrame:
    resource = files("crssio").joinpath("data", *relative_path.split("/"))
    with resource.open("r", encoding="utf-8", newline="") as stream:
        return pd.read_csv(stream)


@cache
def _load_elevation_volume(reservoir: str) -> tuple[np.ndarray, np.ndarray]:
    table = _read_csv(f"elevation_volume/{reservoir}.csv")
    if tuple(table.columns) != ("Elevation", "Storage"):
        raise ValueError(f"Invalid elevation/storage table for {reservoir!r}")

    values = table.to_numpy(dtype=np.float64, copy=True)
    if values.ndim != 2 or values.shape[1] != 2 or values.shape[0] == 0:
        raise ValueError(f"Invalid elevation/storage table for {reservoir!r}")
    values.setflags(write=False)
    return values[:, 0], values[:, 1]


@cache
def _load_period_data(relative_path: str, value_column: str) -> pd.DataFrame:
    table = _read_csv(relative_path).copy(deep=True)
    if tuple(table.columns) != ("period", value_column):
        raise ValueError(f"Invalid packaged time series in {relative_path!r}")

    periods = pd.PeriodIndex(table["period"], freq="M", name="period")
    return table.drop(columns="period").set_index(periods)


def _copy_period_data(relative_path: str, value_column: str) -> pd.DataFrame:
    return _load_period_data(relative_path, value_column).copy(deep=True)


def _load_sacramento_year_type() -> pd.DataFrame:
    return _copy_period_data("sacramento/year_type.csv", "YrTypeNum")


def _load_sacramento_paleo_volume() -> pd.DataFrame:
    return _copy_period_data("sacramento/paleo_wy_volume.csv", "WY_vol")


def _load_paleo_flow(dataset: str) -> pd.DataFrame:
    if dataset not in {"meko2017", "woodhouse"}:
        raise ValueError(f"Unknown paleo dataset: {dataset!r}")
    return _copy_period_data(f"paleo/{dataset}.csv", "LeesFerry")

"""Sacramento year-type data access."""

import re
from html.parser import HTMLParser
from urllib.request import urlopen

import pandas as pd

from ._data import _load_sacramento_year_type

_SACRAMENTO_URL = "https://cdec.water.ca.gov/cgi-progs/iodir/WSIHIST"
_YEAR_TYPE_CODES = {"W": 5, "AN": 4, "BN": 3, "D": 2, "C": 1}


class _PreformattedTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[str] = []
        self._active_block: list[str] | None = None

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag == "pre":
            self._active_block = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "pre" and self._active_block is not None:
            self.blocks.append("".join(self._active_block))
            self._active_block = None

    def handle_data(self, data: str) -> None:
        if self._active_block is not None:
            self._active_block.append(data)


def _parse_sacramento_year_type(text: str) -> pd.DataFrame:
    lines = text.splitlines()
    header_index = None
    year_type_index = None

    for index, line in enumerate(lines):
        columns = line.split()
        if "WY" in columns and "Yr-type" in columns:
            header_index = index
            year_type_index = columns.index("Yr-type")
            break

    if header_index is None or year_type_index is None:
        raise ValueError("Could not find the Sacramento year-type table")

    records: list[tuple[str, int]] = []
    for line in lines[header_index + 1 :]:
        columns = line.split()
        if not columns:
            continue
        if re.fullmatch(r"\d{4}", columns[0]) is None:
            if records:
                break
            continue

        year = int(columns[0])
        if year < 1906:
            continue
        if len(columns) <= year_type_index:
            raise ValueError(f"Incomplete Sacramento year-type row for {year}")

        code = columns[year_type_index]
        if code not in _YEAR_TYPE_CODES:
            raise ValueError(f"Unrecognized Sacramento year-type code: {code!r}")
        records.append((f"{year:04d}-09", _YEAR_TYPE_CODES[code]))

    if not records:
        raise ValueError("No Sacramento year-type data found from 1906 onward")

    result = pd.DataFrame(
        {"YrTypeNum": [value for _, value in records]},
        index=pd.PeriodIndex([period for period, _ in records], freq="M"),
    )
    result.index.name = "period"
    return result


def _parse_sacramento_html(html: str) -> pd.DataFrame:
    parser = _PreformattedTextParser()
    parser.feed(html)
    for block in parser.blocks:
        if any(
            "WY" in line.split() and "Yr-type" in line.split()
            for line in block.splitlines()
        ):
            return _parse_sacramento_year_type(block)
    raise ValueError("Could not find Sacramento year-type data in the response")


def sac_year_type_get(live: bool = False) -> pd.DataFrame:
    """Return Sacramento year-type values indexed by September periods.

    Packaged data are returned by default. Set ``live=True`` to retrieve the
    current data from the California Data Exchange Center.
    """
    if not live:
        result = _load_sacramento_year_type()
        result.columns.name = None
        return result

    with urlopen(_SACRAMENTO_URL, timeout=30) as response:
        html = response.read().decode("utf-8")
    return _parse_sacramento_html(html)

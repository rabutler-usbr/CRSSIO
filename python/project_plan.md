# CRSSIO Python Implementation: Project Plan

Created 2026-12-23. Written as a briefing for an agent (or person) helping the maintainer add a Python version of the CRSSIO R package. It summarizes the planning discussion, records what has been decided, and lists what still needs a decision before work begins.

## Background

- **Package:** CRSSIO, an R package for creating and modifying input files for the Colorado River Simulation System (CRSS), the Bureau of Reclamation's RiverWare-based long-term planning model. It also includes some QA/QC plots.
- **Repo:** https://github.com/BoulderCodeHub/CRSSIO. It's on GitHub only, not CRAN. Current version is 0.10.0. License is CC0.
- **Maintainer:** the user (Alan Butler, rabutler@usbr.gov).
- **Goal:** a native Python implementation of CRSSIO's helper functions, so Python users can prepare CRSS input data without installing R.
- **R install today:** `remotes::install_github("BoulderCodeHub/CRSSIO")`. This must keep working.

### Current R repo layout (relevant parts)

```
CRSSIO/
├── DESCRIPTION, NAMESPACE, NEWS.md, README.Rmd
├── R/                     # one file per function or topic; R/sysdata.rda holds internal data
├── data/                  # meko2017.rda, woodhouse.rda (exported datasets)
├── data-raw/              # source files and build scripts; only used on the maintainer's computer
│   ├── {blueMesa,flamingGorge,mead,navajo,powell}ElevationVolume.csv
│   ├── getSysData.R       # builds R/sysdata.rda: evTables, sacYT, sac_paleo_wy_vol
│   ├── save_paleo_data.R  # builds data/meko2017.rda, data/woodhouse.rda
│   └── sacramentofourupdate.txt, meko2017.csv, woodhouse_leesB.csv, ...
├── tests/
│   ├── testthat/          # testthat tests; testthat/fixtures/ holds input files
│   └── trace1/ ... trace5/, cmip5/, ccOrig.zip, NaturalFlows_Sample.xlsx
├── inst/rstudio/          # RStudio add-in
├── vignettes/, man/
├── .Rbuildignore          # already ignores ^data-raw$ and ^\.github$
└── .github/workflows/R-CMD-check.yaml
```

Key R dependencies are xts/zoo (time series), dplyr/tidyr, ggplot2, ncdf4, readxl/writexl, RWDataPlyr (reads RiverWare output) and CoRiverNF (natural flow data).

## Decisions made

These decisions have been settled by the maintainer during planning.

1. **Same repo for both languages.** Python lives in the CRSSIO repo, not a separate one.
2. **The R package stays at the top of the repo.** Python goes in a new top-level `python/` folder. Moving the R package into a subfolder was rejected, because `remotes::install_github("BoulderCodeHub/CRSSIO")` only works when `DESCRIPTION` is at the top of the repo, and there's no redirect for it.
3. **`data-raw/` stays the master copy of the source data for both languages.** As in R, it's only used on the maintainer's computer to build the packaged data. Python users never read it.
4. **NFD representation.** Store flow values in NumPy arrays with shape `(time, trace, site)`. Keep monthly and annual data separate because they have distinct time coordinates, and represent each available flow type as its own optional array. Share time indexes and trace/site labels across the arrays rather than repeating them per trace. Use pandas `PeriodIndex` values for time, with annual CY values labeled at December and WY values at September and the year type explicit.
5. **Single-series representation.** Represent Sacramento year type and St. Vrain flow as pandas DataFrames shaped `(time, trace)`, including the one-trace case so the trace dimension stays consistent. These series do not have a site dimension.
6. **Python API and class names.** Offer module-level functions and methods where appropriate. Keep the existing snake_case function names and use `NFD`, `CRSSNF`, and `CRSSI` as class names.
7. **Initial Python scope.** Implement reservoir and natural-flow naming helpers, then NFD/CRSSNF/CRSSI structures and their in-memory access/manipulation functions, plus supporting modules such as Sacramento year-type calculations. Leave system-condition tables and output processing out of scope. Defer natural-flow-dependent features until a supported Python data source exists; do not assume live downloads or port a reader without a concrete need.
8. **Python tooling.** Support Python 3.10+, use hatchling, pytest, and ruff, and leave uv optional.
9. **Packaged data.** Generate CSV copies from `data-raw/`, cache packaged-data loads, and package Sacramento and paleo data. Use packaged Sacramento data by default while retaining an explicit option for live Sacramento retrieval.
10. **Releases.** Version Python independently from R, use `py-v*` tags, and distribute from GitHub initially. PyPI publishing is not planned.
11. **Documentation.** Start with a Python README and a pointer from the R README; defer a documentation site.

## Implementation recommendations

The decisions above record the agreed direction. The details below are implementation recommendations that should be verified as the package is built.

### Repo layout

```
CRSSIO/
├── (existing R package files, unchanged)
├── data-raw/
│   ├── *ElevationVolume.csv           # master copies
│   ├── getSysData.R                   # updates Sacramento snapshot and Python data copies
│   └── make_shared_test_cases.R       # NEW: writes tests/shared/ from the R functions
├── tests/
│   ├── testthat/                      # plus a test that reads tests/shared/
│   ├── trace1/ ... cmip5/             # existing test data; Python tests read these where they are
│   └── shared/                        # NEW: expected answers both languages test against
├── python/                            # NEW; add ^python$ to .Rbuildignore
│   ├── pyproject.toml
│   ├── README.md
│   ├── src/crssio/
│   └── tests/
└── .github/workflows/
    ├── R-CMD-check.yaml               # add paths-ignore: python/**
    └── python-check.yaml              # NEW
```

- Python install: `pip install "git+https://github.com/BoulderCodeHub/CRSSIO#subdirectory=python"`
- Use separate tag styles so the two languages can release independently, such as `v0.11.0` for R and `py-v0.1.0` for Python.
- `python-check.yaml` should run on changes to `python/**`, `tests/shared/**` and `data-raw/*ElevationVolume.csv`. It runs `pip install ./python[test]` and then `pytest python/tests`.
- Use hatchling as the build backend, pytest, and ruff; uv is optional. NumPy and pandas are the initial core dependencies for the selected flow-array and time-index design.

### Packaged data

- Python can't read `.rda` files, and a pip install from a subfolder only bundles files inside `python/`. So the Python package carries its own copies of the data under `python/src/crssio/data/`. These play the role of `R/sysdata.rda` and `data/*.rda`.
- `getSysData.R` (and `save_paleo_data.R`, for the paleo data) writes those copies, so `data-raw/` stays the only place anyone edits data. `getSysData.R` also refreshes `data-raw/sacramentoYearType.csv` from the Sacramento source, providing an exact sync target for the packaged Python copy. Proposed snippet for the end of `getSysData.R`:

  ```r
  py_dir <- file.path("python", "src", "crssio", "data", "elevation_volume")
  dir.create(py_dir, recursive = TRUE, showWarnings = FALSE)
  for (r in names(evTables)) {
    out <- setNames(evTables[[r]][, 1:2], c("Elevation", "Storage"))
    write.csv(out, file.path(py_dir, paste0(r, ".csv")), row.names = FALSE)
  }
  ```

  This writes the files with clean headers (`meadElevationVolume.csv` currently has `Elevation ,Storage`, with a stray space) and with the lowercase names R uses as keys: `navajo`, `bluemesa`, `flaminggorge`, `powell`, `mead`.
- **Format: CSV, loaded once per session with `functools.cache`.** Reading the largest table (Powell, about 3,400 rows) took about 0.5 ms, and a lookup after that took about 4 µs. `.npz` was about twice as fast to load, but the difference doesn't matter, and CSV keeps git diffs readable and lets R write the files. Revisit only if large datasets, such as natural flow records, get packaged. Parquet or `.npz` would suit those better.
- `python/tests/test_data_sync.py` fails if the packaged copies don't match `data-raw/`.

### Elevation/storage port (the first module)

- R uses `stats::approxfun()`, which returns `NA` outside the table. Python uses `np.interp(..., left=np.nan, right=np.nan)`. The `left`/`right` arguments are required, because by default `np.interp` returns the end value of the table instead.
- All five tables have elevation and storage columns that only increase, so `np.interp` works in both directions.
- Reservoir name handling matches R: remove spaces and lowercase. Python raises `TypeError` for a non-string reservoir and `ValueError("Invalid reservoir")` for an unknown name. R uses `assert_that` for both.

### Shared test data

- R is the reference implementation. `data-raw/make_shared_test_cases.R` runs the R functions and writes `tests/shared/elevation_storage_cases.csv`, with columns `reservoir, direction, input, expected`. `direction` is `e2s` or `s2e`, and an empty `expected` means `NA`/`NaN`. Cases should cover values on table rows, values between rows, both ends of each table, and values just outside the range.
- The shared folder sits under `tests/` because `R CMD check` copies `tests/` into the check directory. R reads it with `test_path("..", "shared", ...)`, and Python finds it through `python/tests/conftest.py` (`REPO_ROOT = Path(__file__).resolve().parents[2]`).
- Larger existing test inputs (`tests/trace*/`, `tests/testthat/fixtures/`) are read where they are, not copied.
- Each language tests its own error messages. The shared files only cover numeric results.
- For the file-writing functions, the main test is that Python's output files match R's.

### Python module layout

The usual Python approach is a flat set of modules grouped by topic, not one file per function. `__init__.py` re-exports the public functions so users can write `crssio.function_name` (Python's equivalent of `NAMESPACE`). Internal helpers start with an underscore.

```
python/src/crssio/
├── __init__.py          # re-exports public API; __all__
├── reservoir.py         # elevation_to_storage, storage_to_elevation
├── names.py             # nf_file_names, natsalt_file_names, nf_gage_names, nf_gage_abbrv
├── nfd.py               # NFD class: nfd, as_nfd, is_nfd, nfd_get_site/trace/time,
│                        #   nfd_extract, nfd_trim_ts, reindex, has_overlapping_ts
├── crss_nf.py           # CRSSNF class: crss_nf, as_crss_nf, is_crss_nf
├── crssi.py             # CRSSI class: crssi, is_crssi
├── aggregate.py         # nf_to_annual, nf_to_total, nf_to_intervening
├── ism.py               # ism, ism_get_site_matrix
├── stats.py             # nfd_stats, nfd_pdf, nfd_pdf_get_breaks
├── sacramento.py        # sac_year_type_calc, sac_year_type_get
├── st_vrain.py          # st_vrain_nf_calc
├── write.py             # write_nfd, write_crssi
├── create.py            # crssi_create_dnf_files, crssi_create_cmip_nf_files, crssi_create_hist_nf_xlsx
├── modify.py            # crssi_change_nf_file_names, crssi_change_nf_start_date, crssi_change_evap_files
├── sys_cond.py          # crsso_get_sys_cond_table, sys_cond_matrix, sys_cond_rwa
├── plotting.py          # optional extra: pip install "crssio[plot]"
├── _data.py             # cached loaders for data/
├── _time.py             # year-month helpers
└── data/
    ├── elevation_volume/    # from evTables
    ├── sacramento/          # from sacYT, sac_paleo_wy_vol
    └── paleo/               # from meko2017, woodhouse
```

Tests mirror the modules (`python/tests/test_<module>.py`), plus `test_data_sync.py`.

Leave out, or replace:

- The RStudio add-in (`crss_input_addin`) has no Python equivalent.
- `stat_boxplot_custom` and `StatBoxplotCustom` are ggplot2-specific.
- `add_secondary_y_conversion()` maps to matplotlib's `secondary_yaxis()`, if wanted.

### Class hierarchy (nfd, crss_nf, crssi)

R builds these as S3 classes: `class(x) <- c("crssi", "crss_nf", "nfd")`.

- `nfd` is a list of monthly/annual × intervening/total flow data, plus a `year` attribute (`"cy"` or `"wy"`).
- `crss_nf` holds the same data with stricter rules (`crss_nf_validate()`): exactly 29 sites in `nf_gage_abbrv()` order, plus monthly intervening flow.
- `crssi` is a `crss_nf` with extra fields: `sac_year_type`, `st_vrain_nf`, `scen_number`, an optional `scen_name`, and `year` always set to `"cy"`.

Recommended Python design:

- Use inheritance: `class CRSSNF(NFD)` and `class CRSSI(CRSSNF)`. The class names follow PEP 8's all-caps rule for acronyms. The lowercase `nfd()`, `crss_nf()` and `crssi()` functions stay as the user-facing constructors, matching R. `crssi()` keeps R's setup logic: checking inputs, shifting September year types to December, and trimming to overlapping years.
- Each class has a `_validate()` method that first calls `super()._validate()`, which mirrors `crssi_validate()` calling `crss_nf_validate()`.
- `super().method()` replaces `NextMethod()`.
- `isinstance(x, NFD)` replaces `inherits(x, "nfd")` and is true for all three classes.
- A `_new(flows, year)` method builds the object each method returns:
  - `NFD._new` returns an `NFD`.
  - `CRSSNF._new` tries `CRSSNF` and, with a warning, falls back to `NFD` when the rules no longer hold. This matches `nfd_extract.crss_nf` and `nf_to_annual.crss_nf(keep_monthly = FALSE)` in R.
  - `CRSSI._new` keeps the extra fields.
- `CRSSI` overrides the methods that change the time span: `extract`, `trim_ts`, `reindex` and `ism`, the same ones R overrides. Like the R code, it converts to `CRSSNF`, calls the method, and rebuilds the `CRSSI` with the extra series trimmed or reindexed. It also blocks operations that break its rules, such as extracting a subset of sites.
- Conversions only go up the chain, which avoids circular imports. `NFD` knows nothing about its subclasses. Subclasses provide `to_nfd()` and `to_crss_nf()` for converting to a parent type and class methods like `CRSSNF.from_nfd()` for converting from one.
- Methods return new objects and never modify `self`, matching R's copy-on-modify behavior.
- The module-level functions with R names (`nf_to_annual`, `ism`, `reindex`, ...) use `functools.singledispatch`. They send `NFD` objects to the matching method, and one registration covers all three classes because `singledispatch` also matches subclasses. Separate registrations handle other input types, like pandas objects where R accepts `xts`.
- An alternative that was considered and not recommended was making `CRSSI` hold a `CRSSNF` rather than inherit from one. It breaks `isinstance(x, NFD)` everywhere.

### Porting order

1. Complete the repo scaffolding, data packaging, shared tests and CI; implement `reservoir.py` and `names.py`.
2. Prototype and test the selected array/index conventions, then implement NFD construction, accessors, selection and time alignment.
3. Implement CRSSNF validation and the in-memory NFD transformations needed by the selected scope, including aggregation and ISM.
4. Implement Sacramento year-type and St. Vrain calculations using packaged data or caller-provided natural-flow data.
5. Implement CRSSI construction and invariant-preserving in-memory operations.
6. Document the supported API and map the implemented Python functions to their R counterparts.

System-condition tables and CRSS output processing are excluded from this porting plan.

Keep a table that maps each R function to its Python version and port status, for example in `python/README.md`.

## Remaining implementation checks

The high-level design decisions are settled. The NFD prototype and tests should verify:

- The pandas `PeriodIndex` conventions for monthly data and annual CY/WY labels (December and September, respectively).
- How missing periods and values are handled by selection, reindexing and aggregation, preserving R behavior where applicable.
- Which NumPy and pandas input forms constructors accept initially, and how site/trace labels are validated.
- Whether an optional xarray conversion is useful; xarray is not a required core dependency for the initial implementation.

## Small issues found in the R package

- **Powell step size.** The `elevation_to_storage()` help page says the tables use 0.5-ft increments, but Powell's table uses 0.1-ft increments (the other four use 0.5 ft). Fix the R docs and write the Python docstrings correctly.
- **Mead header.** The header in `data-raw/meadElevationVolume.csv` has a stray space (`Elevation ,Storage`). It's harmless in R, which uses column positions, and the copy step writes clean headers.

## Practical notes for the agent

- Don't move or rename R package files, and don't change `DESCRIPTION`'s location.
- Add `^python$` to `.Rbuildignore` in the same change that creates `python/`, so `R CMD check` doesn't pick it up.
- Any time data in `data-raw/` changes, rerun `getSysData.R` (and `save_paleo_data.R`) so `sysdata.rda`/`data/*.rda` and the Python copies all update together. `test_data_sync.py` catches a missed rerun.
- The maintainer's R conventions: keep the settled design, reuse existing functions instead of substituting alternatives, and name internal R helpers with the package prefix and no leading dot. Python helpers use the standard leading underscore.

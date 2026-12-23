# CRSSIO for Python

This is the Python implementation of CRSSIO, a toolkit for preparing data for
the Colorado River Simulation System (CRSS). It is being developed alongside
the existing R package in this repository.

The Python API is under development; functionality will be documented here as
it is implemented.

Sacramento year-type data are packaged for offline use by default. To request
the current data from the California Data Exchange Center, call
`crssio.sac_year_type_get(live=True)`.

## Requirements

Python 3.10 or later.

## Install from GitHub

```shell
python -m pip install "git+https://github.com/BoulderCodeHub/CRSSIO#subdirectory=python"
```

## Install for development

From the repository root:

```shell
python -m pip install -e "./python[test]"
```

Run checks from the `python/` directory:

```shell
pytest
ruff check .
```

The package is currently distributed from this GitHub repository; PyPI
publishing is not planned at this time.

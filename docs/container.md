# The daily forecast's code in a Linux container

The [Dockerfile](../Dockerfile) builds a small Debian system with exactly the Python (3.10.11) and packages
the 2027 test is frozen with. In it the tests run, and saved days are made again to see whether Linux gives
the same forecasts as the Windows computer that makes the official ones. **The daily run has not moved:** it
stays the Windows task until the conditions in the [test rules](../forecasts/README.md) are met.

## Use

The first two commands need only [Docker](https://docs.docker.com/get-started/get-docker/) and this repository.
Run them from the project folder:

```powershell
docker build -t gridcast .
```

```powershell
docker run --rm --network none gridcast python -m pytest -q
```

```powershell
docker run --rm --network none --read-only --tmpfs /tmp -v "${PWD}/data/silver:/app/data/silver:ro" -v "${PWD}/data/live:/app/data/live:ro" -v "${PWD}/forecasts:/app/forecasts:ro" gridcast
```

The third also needs the private daily files, which are not published because they hold NYISO's values. Without
them it says which files are missing and ends with 1.

It runs [`scripts/remake_days.py`](../scripts/remake_days.py). That checks the code, the packages, the daily files
and the fixed history against the checksums noted when they were made, makes the newest saved days again from
their saved inputs, and prints the largest differences. It ends with 0 if the rule for remade days is met, 1 if a
check fails or a difference is above the limit, and 2 if all is well but too few days are saved. Add
`python scripts/remake_days.py --all` for every saved day, or `--year 2026` instead of `--all` for the tested year.

It cannot change your files: the data is mounted read-only, there is no network, and the program does not run
as administrator. The image holds no source data and no forecasts, because those contain NYISO's values. Of the
data and forecast folders, [.dockerignore](../.dockerignore) lets in only the files that are public here, by name.

## Results, 26 December 2026

| Check | Result |
|---|---|
| Both saved days (25 and 26 December), both sets of forecasts | The same files, byte for byte. They hold values rounded to 0.01 MW |
| The same with one processor and 2 GB of memory | The same files; 2.5 minutes for the four forecasts, at most 633 MB |
| The same with matrix code for an older processor | The same files |
| Load model for January to November 2026: 334 days, 11 monthly fits | Largest difference from the result stored on Windows: 0.000000000004 MW |
| Tests | 268 passed, 35 skipped |

**Not shown yet**

- **The rule for remade days is not met.** It asks for seven days from more than one month. Only two are
  saved, so it can be met on 31 December at the earliest, once the forecast for 1 January is saved. The remade
  year is extra evidence for the load model; it does not cover the filter and does not replace the rule.
- **Inputs are not built here.** Downloading and joining them on Linux, and comparing one shared day, is
  part of a later step.
- **The 35 skipped tests** cover saving a day, its lock, and the report that checks and scores the 2027 record.
  Their set-up saves a day, which needs Windows' file lock.
- **All of this ran on one computer,** with Linux inside Windows. A cloud computer has another processor, so
  the days must be made again there.

## Choices

- **Debian 13 with Python from [uv](https://docs.astral.sh/uv/).** The official image of Python 3.10.11 sits on
  Debian 11, which no longer gets updates; `git` could not be installed there. Both base images are pinned by
  checksum. Debian's own packages (`git`, `libgomp1`) are the newest at the time of building.
- **One thread for matrix products** (`OPENBLAS_NUM_THREADS=1`). With the default, a container that may use fewer
  processors than the computer has was many times slower. The forecasts are the same.
- **Python 3.10 gets no more security fixes.** Let this container accept no connections, and run any website or
  API in another one with a current Python.

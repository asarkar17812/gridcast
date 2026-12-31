# The daily forecast's code in a Linux container

*Measured on 26 December 2026. Shortened on 31 December 2026; no result was changed.*

The [Dockerfile](../Dockerfile) builds a small Linux system with exactly the Python (3.10.11) and packages the 2027 test is frozen with. In it, the two days saved
by then came out byte for byte as on the Windows computer. Since 30 December 2026 the daily run is [on Amazon](amazon.md), in this container; the
[test rules](../forecasts/README.md) say what had to be shown for that. [Words used here](words.md).

## Use

The first two commands need only [Docker](https://docs.docker.com/get-started/get-docker/) and this repository. Run them in PowerShell from the project folder:

```powershell
docker build -t gridcast .
```

```powershell
docker run --rm --network none gridcast python -m pytest -q
```

```powershell
docker run --rm --network none --read-only --tmpfs /tmp -v "${PWD}/data/silver:/app/data/silver:ro" -v "${PWD}/data/live:/app/data/live:ro" -v "${PWD}/forecasts:/app/forecasts:ro" gridcast
```

The third also needs the private daily files, which hold NYISO's values and are not published. Without them it says which files are missing and ends with 1.
It runs [`scripts/remake_days.py`](../scripts/remake_days.py), which checks everything against noted checksums, makes the newest saved days again and prints the
largest differences. **It ends with** 0 if the rule for remade days is met, 1 if a check fails or a difference is above the limit, and 2 if all is well but too few
days are saved. Add `python scripts/remake_days.py --all` for every saved day, or `--year 2026` instead of `--all` for the tested year.

It cannot change your files: the data is mounted read-only, there is no network, and the program does not run as administrator. The image holds no source data and no
forecasts, because those contain NYISO's values. Of the data and forecast folders, [.dockerignore](../.dockerignore) lets in only the files that are public here, by name.

## Results, 26 December 2026

| Check | Result |
|---|---|
| Both saved days (25 and 26 December), both sets of forecasts | The same files, byte for byte. They hold values rounded to 0.01 MW |
| The same with one processor and 2 GB of memory | The same files; 78 s for the four forecasts, at most 668 MB |
| The same with matrix code for an older processor | The same files |
| Load model for January to November 2026: 334 days, 11 monthly fits | Largest difference from the result stored on Windows: 0.000000000004 MW |
| Tests | 268 passed, 35 skipped |

**Not shown yet**

- **The rule for remade days is not met.** It asks for seven days from more than one month. Only two are saved, so it can be met on 31 December at the earliest,
  once the forecast for 1 January is saved. The remade year is extra evidence for the load model; it does not cover the filter and does not replace the rule.
- **Inputs are not built here.** Downloading and joining them on Linux, and comparing one shared day, is part of a later step.
- **The run itself has not been tested here,** only its models. The [35 skipped tests](#what-the-skipped-tests-guard) cover it.
- **All of this ran on one computer,** with Linux inside Windows. A cloud computer has another processor, so the days must be made again there.

*Note added on 27 December: later on 26 December the inputs were built and the whole run was made on Linux, and all tests
ran there. The inputs came out equal only up to rounding, which the rule allows since 28 December. See [shadow_run.md](shadow_run.md).*

*Note added on 31 December: on 30 December the daily forecasts for 25 to 31 December were made again on Amazon from their saved inputs and are the same
files ([test rules](../forecasts/README.md#repairs-and-changes)).*

## Choices

- **Debian 13 with Python from [uv](https://docs.astral.sh/uv/).** The official image of Python 3.10.11 sits on Debian 11, which no longer gets updates, and `git`
  could not be installed there. Both base images are pinned by checksum. Debian's own packages (`git`, `libgomp1`) are the newest at the time of building.
- **Two thread settings,** `OPENBLAS_NUM_THREADS=1` and `OMP_WAIT_POLICY=PASSIVE`: see [below](#processors-threads-and-time).
- **Python 3.10 gets no more security fixes.** Let this container accept no connections, and run any website or API in another one with a current Python.

## Processors, threads and time

With the two thread settings, more than two processors bring nothing. All four forecasts of both saved days took 78 s with one processor and 2 GB; before the second setting, 151 s.

- **The first, slow container lost its time in the matrix products** of the ridge regression and the weather-driven model. By default OpenBLAS started 32 threads,
  one for each processor it could see, although the limit allowed 2 or 4. With as many threads as the limit allows, or with the container tied to two processors,
  the same work takes a second instead of more than a minute.
- **The boosted trees had a smaller problem of their own.** They use four threads. Under a limit of two processors they used 40 s of processor time for work that
  takes 17 s when waiting threads sleep, and the limiter stopped them in all 200 of its 200 periods. That is why the second setting is there.

**What is only likely**

- That the 32 threads were slow because each step waits for the last thread, and the limiter keeps stopping some of them. The high processor time (267 s against 1 s)
  fits this. It was not traced inside the library.
- That a cloud service behaves alike. Some give a container whole processors, others a limit like this one. It has to be measured there.

<details><summary>The measurements: ten settings, one run each</summary>

Measured on 26 December 2026 on one computer with 32 logical processors: Docker Desktop with WSL 2, one forecast day, one monthly fit. Each cell is one run, in seconds
of waiting time. Five of the settings were run twice, and the two runs were at most 1.2 s apart. In every run a part's forecast had the same sum over all hours and
levels, to six decimals. Peak memory was 298 to 610 MB for a single part.

| Processor limit and thread settings | Ridge regression | Boosted trees | Weather-driven | Filter |
|---|---|---|---|---|
| 1 processor, both settings (as shipped) | 1.0 | 17.0 | 8.2 | 12.4 |
| 2 processors, both settings | 1.1 | 10.5 | 8.1 | 12.5 |
| 4 processors, both settings | 1.1 | 10.5 | 8.1 | 12.7 |
| 1 processor, only one matrix thread | 1.0 | 44.6 | 7.7 | 10.9 |
| 2 processors, only one matrix thread | 1.0 | 20.0 | 8.0 | 11.8 |
| 2 processors, two matrix threads | 0.9 | 20.2 | 7.7 | 10.8 |
| 2 processors, library defaults | more than 90 | 24.7 | 84.0 | 11.1 |
| 4 processors, library defaults | 66.7 | 8.9 | 56.7 | 12.1 |
| Tied to two processors instead of limited, library defaults | 0.9 | 7.8 | 7.3 | 11.9 |
| No limit, library defaults | 0.8 | 2.9 | 6.7 | 11.4 |

</details>

## What the skipped tests guard

*Since 26 December 2026 the lock and the save step work on Linux too, and all tests run there: see [shadow_run.md](shadow_run.md). What follows
describes the state before that.*

<details><summary>The 35 tests, and what Linux needed for each</summary>

None of the 35 checks something that exists only on Windows. They are skipped because their set-up saves a day, and saving takes a file lock that is written for
Windows. So each is a promise that a Linux run would have to keep too. Two parts that no test covers are Windows' own: Task Scheduler and the evening message box.

| Promise | Tests | What Linux needs |
|---|---|---|
| Two runs never write at once | 1 | A lock of its own. The system must free it when a run dies |
| A saved day, and the month's training table, never change | 2 | A step that refuses to overwrite. Windows' rename does; Linux' rename replaces the file without a word |
| A run that died while saving is made good by the next one | 3 | The same order of writing, each step forced to disk |
| What is forecast when, and what is recorded about it | 14 | Nothing new, only to be run |
| The report that checks and scores the 2027 record | 15 | Nothing new, only to be run |

</details>

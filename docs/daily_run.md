# Alerts, copies and recovery for the daily run

The daily forecast is made by a Windows task ([test rules](../forecasts/README.md)). This page is about what happens when
something goes wrong with it. A lost day of the 2027 test cannot be made good later.

## Who notices what

| Trouble | Noticed by | When |
|---|---|---|
| A download or model fails | The next run tries again. If the 21:00 run fails too, a message box | 21:00 |
| The upload or the second copy fails | The next run tries again, then a message box | 21:00 |
| The computer is off, signed out, offline, or the task does not start | [Evening check](../.github/workflows/evening_check.yml) on GitHub | 18:23, 20:23, 22:23 |
| A forecast is there but would not count, for example after a package was upgraded | Evening check | the same |

The evening check reads only the public ledger ([`scripts/evening_check.py`](../scripts/evening_check.py)). If tomorrow's line is
missing, its run fails, and GitHub sends an e-mail to the person who set up the schedule, if their settings ask for it: on GitHub under
*Settings, Notifications, System, Actions*, choose e-mail. To see whether the e-mail arrives, start *Evening check* by hand on the
repository's *Actions* page with *rehearsal* ticked.

**No e-mail is no proof that all is well.** GitHub says that scheduled runs can start late or be dropped when it is busy, which is
why there are three.

## What is kept twice

With `--copy-to`, each run brings a second folder, best on another disk, up to date ([`second_copy.py`](../src/gridcast/second_copy.py)):

| In the copy | What it is | Where it goes back to |
|---|---|---|
| `*.csv`, `ledger.jsonl` | the forecasts and their record | `forecasts/` |
| `inputs/`, `train_*.parquet`, `uploads.jsonl` | what each forecast was made from, and when its line reached GitHub | `data/live/` |
| `history/` | the fixed tables that every run starts from | `data/silver/` |

Nothing in the copy is ever replaced, except the ledger and the upload list by longer ones. Forecasts, inputs and training tables are copied only if
they match the ledger, and the fixed tables only if they match the checksums in `second_copy.py`. Those are checked in full at every run, here and in the
copy, so a missing or damaged one is reported even before the first copy. Inputs and training tables are read in full only when they are copied, and by
their size later. The whole is 17 MB today and will grow to nearly 1 GB by the end of 2027, because each day keeps all inputs since
November 2026. The downloads in `data/bronze` are not in it: a run fetches what it needs again. The copy holds NYISO's
values, so it stays private.

## After losing the disk

1. Clone the repository and install Python 3.10.11 with `requirements-lock.txt`.
2. Copy the files back as in the table above. Compare the ledger with the one on GitHub: the longer one continues the shorter one.
3. `python scripts/remake_days.py --all` must make every saved day again.
4. `python scripts/forecast_tomorrow.py`, then set up the Windows task again.

On another computer or system the rules for moving the daily run apply first.

**Tried on 26 December 2026** in a new folder with nothing but the code and the second copy: all six saved forecasts came out byte for byte, and a
new run made the forecast for 27 December in 72 seconds from 1.4 MB of new downloads, with inputs equal to the official ones and the same
forecast files. Later in the year NYISO will have removed some daily files from its server, and the run then takes past days from its archive.
That case was not tried.

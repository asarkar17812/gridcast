# The app

Gridcast as an app. One codebase makes the website, the iPhone app and the Android app. The website is online, on Amazon:
<https://gridcastnyc.org>. It also runs on your own computer, for free.

| Page | What it shows |
|---|---|
| Live | What the city uses right now, estimated. What Gridcast improves, how far off it is (the 2026 test, and from January 2027 the score of each day), and what better forecasts could do. What appliances use and cost |
| How it works | One street with a switch: real averages of past days, or an example forecast with made-up numbers. Then one day of Gridcast, and the limits. A closed part at the end is for technical readers: inputs, models, tests and rules |
| Record | The daily forecasts saved so far, with their check codes |
| About | Who made it, and why |

| Folder | What it is | Made with |
|---|---|---|
| [client](client) | What you see | React Native, with [Expo](https://expo.dev) |
| [api](api) | The service that gives the app its data | Python, nothing to install |
| [infra](infra) | The list of what to create on Amazon | [Terraform](https://developer.hashicorp.com/terraform) |

All scores and verdicts are worked out in [`api/service.py`](api/service.py). The client only shows them.
It carries the examples and the scores with it, so they show at once on a slow connection, and also without one.

The example days are the web page's ([`demo/fixtures`](../demo/fixtures)) and one ordinary winter day of its own
([`api/examples`](api/examples)). Nobody picks what happened on them: [`demo/outcomes.mjs`](../demo/outcomes.mjs) draws it
(run on its own, that script redraws only the web page's days).
The typefaces are [Overpass](https://github.com/RedHatOfficial/Overpass), drawn after the letters on American road signs,
and [Sansita](https://github.com/Omnibus-Type/Sansita). Both are free to use, and their licences are in `client/public`.
The picture for shared links (`client/public/preview.png`) is a plain file.

### The live page

It is not Gridcast's forecast, which contains NYISO's data and stays private. It is a much simpler estimate from public
data: the average of the same hour in the last three weeks, moved to this hour's temperature. A visitor must not take one's
results for the other's, so the page shows both side by side, each with its own average miss. On every chart, yellow is
Gridcast's forecast and nothing else. The band of the live estimate is white, and so is that of past days.

| Data | From | How new |
|---|---|---|
| The city's electricity use | [U.S. Energy Information Administration](https://www.eia.gov/electricity/gridmonitor/) | Each day comes the next morning |
| Weather in Central Park, forecast by the hour | [National Weather Service](https://www.weather.gov/documentation/services-web-api) | Asked every hour |
| Temperatures in Central Park, measured | the same service, through [Iowa State University](https://mesonet.agron.iastate.edu/) | Asked every hour |

[`api/city.py`](api/city.py) gathers them. [`api/fit_live.py`](api/fit_live.py) fitted the rule to 2023 to 2025 and tested
it on January to November 2026, the months of Gridcast's own test: an average miss of 217 megawatts, against Gridcast's 119.
Its band held 88% of the hours, and 82% in summer. That test used measured temperatures. The live page also relies on
forecast ones, so expect it to do worse. One difference remains: 217 is against the EIA's figures, and 119 against NYISO's.

### The year

How it works shows an average weekday of each month: a normal, a hot, a stormy or a snowy one. The numbers come from the same public
data, from 2022 on, and [`api/typical.py`](api/typical.py) works them out into `api/year.json`. It says there what counts as
hot or stormy. Weekends and federal holidays are left out, and so is any kind of day that a month had fewer than four times.
Nothing updates this file by itself. To do it, run `python app/api/typical.py some-folder`, then `local.py --save`.

### The street

The street around the numbers is only a drawing. Its season and weather follow the page, but the lit windows, the people
and the rat measure nothing. The numbers are always for the whole city.

On the website it is one of eleven places in the city, picked at random for each visit but never the same twice in a row.
`?place=canal` opens that one, and the button below the picture goes to the next. The street moves from the start, except
where the device asks for less movement. The browser remembers the last place, and who let the street move all the same. The drawings are in [`client/src/places`](client/src/places), which
[`all.js`](client/src/places/all.js) lists: plain outlines, without pictures or packages. A visitor's browser fetches only
the one it shows. The phone apps, and a browser that can't fetch it, show a street without a name.

The subway signs show the lines that stop there on weekdays, from the [MTA's open data](https://data.ny.gov/d/39hk-dx4f) of
December 2026. The coloured circles are the MTA's trademarks. `mount(..., { letters: 'plain' })` draws plain letters instead.
The Chinese characters on Canal Street are outlines from Noto Sans TC, under the SIL Open Font License. The shops are invented.

### How far off both forecasts were

Live draws the average miss in each month of the 2026 test, from [`data/audit/load_2026.json`](../data/audit/load_2026.json).
Only misses are shown. The forecasts themselves contain NYISO's data. In that file the months compare Gridcast with the
operator's forecast after its average miss of the last four weeks was taken out, and the page says so.

### Appliances

[`api/appliances.py`](api/appliances.py) reads the middle values from the U.S. government's lists of efficient products, and
says where the two heaters without a list come from and how the price of 33 cents follows from Con Edison's average bills.
It prints them. `service.py` holds the numbers, from 27 December 2026, so a new price has to be written there by hand.

### The daily scores

From 2 January 2027 on, [`scripts/daily_score.py`](../scripts/daily_score.py) uploads how far off each forecast was on each
day. The app copies that file every hour and shows it on Live, at gridcastnyc.org/#accuracy. The score is unfinished and
decides nothing: the [rules of the test](../forecasts/README.md#the-daily-score) say so, and so does the page. Until the
first score, the page says when it comes. To see it filled, put a file with made-up lines at `api/.score.jsonl`. Git ignores it.

The app takes nothing from NYISO's own files, which may not be republished. The city's use on the Live page and in the year is
what the U.S. government publishes. Everything else comes from files that are public in this repository.

## Run it here

You need [Node](https://nodejs.org) 24 and Python 3.10 or newer.

```powershell
cd app/client
npm ci
npm run build
cd ../..
python app/api/local.py
```

Then open <http://127.0.0.1:8000>.

**While changing it:** keep `python app/api/local.py` running and run `npm start` in `app/client`. Press `w` for the
browser. Every saved change shows at once.

**On a phone:** install [Expo Go](https://expo.dev/go), start the service with `python app/api/local.py --lan`, run
`npm start`, and scan the code it shows. The phone and the computer must be on the same Wi-Fi.

**Tests:** `python -m pytest app/api`, and in `app/client` also `npm test` and `npm run types`. After a change of the
examples or the scores, run `python app/api/local.py --save`: it updates what the app carries. A test reminds you. The
Python tests need pytest and Python 3.11 or newer, and on Windows also the `tzdata` package.

## Put it on Amazon

```
visitor ── CloudFront ──┬── S3: the website
                        └── /api ── API Gateway ── Lambda ── S3: the data
                                        hourly ── Lambda ── gathers the public ledger, use and weather
```

| Service | Its job here |
|---|---|
| S3 | Stores the built website and the data files. Neither is open to the public directly |
| Lambda | Runs the Python service, only when someone asks |
| API Gateway | Gives the service an address, and refuses more than about 10 requests a second |
| CloudFront | Gives everything one secure address, with copies near the visitor |
| EventBridge Scheduler | Starts the [hourly gathering](#the-hourly-gathering) |
| Budgets | Sends an e-mail when the whole account's month passes $2.50, or is expected to pass $5. It warns, it does not stop anything |

**Cost:** expected under $1 a month with few visitors. That is an estimate from Amazon's prices, not a measured bill.

You need an [Amazon account](https://aws.amazon.com/free/) and two programs:

```powershell
winget install Amazon.AWSCLI
winget install Hashicorp.Terraform
```

Then, in a new window:

```powershell
aws login
cd app/infra
terraform init
terraform apply
cd ../client
npm ci
npm run build
cd ../..
python app/api/publish.py
```

`aws login` opens the browser, so no key is ever stored in a file you write. It also chooses the region: newer accounts
allow only one. `terraform apply` asks for the e-mail address for cost warnings, lists everything it would create, and
does nothing until you type `yes`. That creates the places and rights. `publish.py` then fills them with the app, checks
that the public address shows it, and prints the address. That check leaves out the live estimate, which appears only after
the first [hourly gathering](#the-hourly-gathering).

- **To update the app,** sign in with `aws login`, then from the project folder run `cd app/client`, `npm ci`,
  `npm run build`, `cd ../..` and `python app/api/publish.py`. Or let GitHub do it (below).
- **To change the set-up in `infra`,** run `terraform apply` again. GitHub never does that.
- **To remove everything,** run `terraform destroy` in `app/infra`. What it did not make stays: an address you bought and
  its records, and on GitHub the secret and the variable below. Delete the variable, or GitHub keeps trying to publish.
- **Keep `infra/terraform.tfstate`.** Terraform remembers there what it created, and cannot change or remove it without
  that file. Git ignores it.
- **To answer Terraform's questions once,** write them into `infra/terraform.tfvars`, for example
  `email = "you@example.com"`. Git ignores that file too.
- **Keep `domain` and `github` in that file** once you use them (below). Terraform does not ask for them, and an
  `apply` without them removes the address and GitHub's access.
- **In a copy of this project,** change `LEDGER_URL` and `DAILY_URL` in [`api/aws.py`](api/aws.py), or the record page shows this
  repository's ledger, and `SITE` in [`client/src/page.ts`](client/src/page.ts), which names gridcastnyc.org.

### The hourly gathering

EventBridge Scheduler starts the function `gridcast-refresh` at 40 minutes past every hour, New York time. It writes
`ledger.jsonl`, `score.jsonl` and `city.json` to the data bucket. If one of the three parts fails, the others still run, the
error stands in the CloudWatch log `/aws/lambda/gridcast-refresh` for 14 days, and Amazon tries again. A ledger or a list of
scores on GitHub that does not continue the copy is refused, and the copy stays. **Nobody is told:** `infra` sets up no alarm,
so look at the pages. To stop it, disable the schedule `gridcast-refresh` in the EventBridge Scheduler console. The next
`terraform apply` turns it on again.

### Give it an address of your own

These steps have not been tried as written: for gridcastnyc.org the certificate and both addresses were first made
outside Terraform and then imported into it.

1. Buy one, and add it to `infra/terraform.tfvars`, for example `domain = "example.org"`.
2. Run `terraform apply -target=aws_acm_certificate.own`, then `terraform output dns`. It prints four records.
3. Add them where you bought the address, without a proxy in front. Then run `terraform apply`.

Amazon's certificate is free and renews itself, as long as the two records that start with `_` stay there.

### Let GitHub publish it

Once this is set up, every change of the app on `main` goes online by itself, after all [tests](../.github/workflows/app.yml)
have passed. To go back to an earlier version, revert the change on `main`.

1. In `infra/terraform.tfvars`, name the repository that may publish: `github = "owner/name"`. For a repository created
   after 15 July 2026, [GitHub adds two numbers](https://docs.github.com/en/actions/reference/security/oidc):
   `"owner@123/name@456"`. Then run `terraform apply`.
2. On GitHub, under Settings, Secrets and variables, Actions, add the secret `AMAZON_ROLE` with what
   `terraform output -raw github_role` prints, and the variable `AMAZON` with what `terraform output -raw publish` prints.

No Amazon key is stored on GitHub. Each run proves which repository and branch it comes from, and gets access for an hour.
That access can replace the app's files and code, but create nothing and change no rights
([`infra/publish.tf`](infra/publish.tf)).

## What is not done

- It has not run on a real phone. The iPhone and Android versions build, and the website was tried at phone size.
- It hasn't been tried in Safari or with a screen reader.
- The live page knows only the city as a whole. The public data has the state's ten other regions too.
- It is in no app store. Apple and Google both charge for that.

# The app

Gridcast as an app. One codebase makes the website, the iPhone app and the Android app. The website is online, on Amazon:
<https://gridcastnyc.org>. It also runs on your own computer, for free.

| Page | What it shows |
|---|---|
| Live | Gridcast's forecast for this hour, for today and for tomorrow. How far off Gridcast was in the 2026 test and, from January 2027, on each day. What better forecasts could do, though none of that has happened: the operator does not use Gridcast. What appliances use and cost |
| How it works | One street for a month and a kind of weather, with a switch: Gridcast's forecast for a real day of 2026 and what then happened, or the average of past days. How far off the three forecasts were on such days. Then one day of Gridcast, the limits, and a closed part for technical readers |
| Record | The daily forecasts by week, when each was saved and made public, and how far off it was. All days by month and by year, with the worst ones and those of one kind. A button checks the public files against their list. Then the average misses of Gridcast, the simple rule and the operator in the 2026 test, and in 2027 as scores come in |
| About | Who made it, and why |

<img src="../docs/images/site_how_it_works.png" width="820" alt="The page How it works for a hot day, July 1, 2026. Over a drawing of Union Square, a yellow band shows the test forecast for each hour, and a red line what the city used. At 4 PM the forecast was 10,380 megawatts, and the city used 9,630. The band held 21 of 24 hours.">

*How it works, on a hot day. The yellow band is the test forecast, made afterward, and the red line is what the city used. That
afternoon the forecast was too high.*

<img src="../docs/images/site_record.png" width="820" alt="The Record page for all of 2026, under the heading Most of 2026 was tested afterward. Each of twelve houses is a month, and each window a day. The lower a window's shade, the further off the forecast was. July has the most dark windows. Average miss in megawatts over the 334 days tested afterward: Gridcast 119, simple rule 125, grid operator 130.">

*Record, for all of 2026. Each window is a day: the lower its shade, the further off the forecast was.*

| Folder | What it is | Made with |
|---|---|---|
| [client](client) | What you see | React Native, with [Expo](https://expo.dev) |
| [api](api) | The service that gives the app its data | Python, nothing to install |
| [infra](infra) | The list of what to create on Amazon | [Terraform](https://developer.hashicorp.com/terraform) |

All scores and verdicts are worked out in [`api/service.py`](api/service.py). The client only shows them, and
carries the chosen days of 2026, the averages and the scores with it, so that they show at once, also without a connection.

The app does not show NYISO's figures for the city's use. What the city used comes from the U.S. government. NYISO's forecast can
appear in one place only: the record page draws it, and the simple rule's, over days that are past, as long as their file is
[on GitHub](#the-hourly-gathering). That is the author's decision, not NYISO's. The scores ([`data/audit`](../data/audit)) are Gridcast's own.

## Run it here

You need [Node](https://nodejs.org) 24 and Python 3.10 or newer. Start in the project folder:

```powershell
cd app/client
npm ci
npm run build
cd ../..
python app/api/local.py
```

Open <http://127.0.0.1:8000>. Ctrl+C stops it. The Live and Record pages ask the internet for Gridcast's
forecasts and the weather. Until the app is built, the address answers `not found`.

**While changing it:** keep `python app/api/local.py` running and, in a second window, run `npm start` in `app/client`. Press
`w` for the browser. Every saved change shows at once.

**On a phone** (not yet tried on a real one): install [Expo Go](https://expo.dev/go), start the service with
`python app/api/local.py --lan`, run `npm start`, and scan the code it shows. Both must be on the same Wi-Fi.

**Tests:** `python -m pytest app/api`, and in `app/client` also `npm test` and `npm run types`. The Python tests need pytest
and Python 3.11 or newer, and on Windows also the `tzdata` package. `npm test` needs Python too, as `python` on Windows and
`python3` elsewhere.

**After a change of the chosen days, the year or the scores,** run `python app/api/local.py --save`: it updates what the app
carries. A test reminds you.

## Behind the pages

### The real days

How it works shows one real day of 2026 for each month and kind of weather that the month had. From January to November the
forecasts are those of the test on past days ([`load_levels_2026.json`](../data/audit/load_levels_2026.json)), made in December
2026. Each day is picked by a rule that looks at no forecast and no miss: among the month's workdays of that kind, the one in the
middle by its busiest hour. December has the practice days that are over, which were saved in advance.
[`api/real.py`](api/real.py) puts the page's days together.

The red line is what the city used, from the EIA. For each day the page gives the average misses of Gridcast, the simple rule
and the operator ([`load_by_day_2026.json`](../data/audit/load_by_day_2026.json)), and says so when another one was closer than
Gridcast. The page does not draw their forecasts, because both are, or nearly are, the operator's own numbers.

[`api/typical.py`](api/typical.py) (below) also writes `api/past.json`: the picked days, and for each day of the test its weather,
its kinds and what the city used.

### The kinds of day

[`api/kinds.py`](api/kinds.py) says what makes a day hot, stormy, freezing, snowy, or a sudden surge or drop, from public weather
and the EIA's figures. These rules were fixed before 2027, so nobody can have picked them after seeing a score. A day can be of
several kinds on Record. They are decided until three days after it ended and then stay, even if a source corrects a number later.

### The look

The typefaces are [Overpass](https://github.com/RedHatOfficial/Overpass) and
[Sansita](https://github.com/Omnibus-Type/Sansita), both free to use, with their licences in `client/public`.
The pictures for shared links, one for each page (`client/public/preview-*.png`; `preview.png` is a copy of Live's), and the icons
are not made by any program here.

`client/public/.well-known/security.txt` says where to report a security problem. Give it a new date before
1 December 2027, when the present one runs out.

### The live page

The street shows Gridcast's own forecast, which the [daily run](../forecasts/README.md) publishes on the branch
[`public-forecast`](https://github.com/asarkar17812/gridcast/tree/public-forecast). Today's was made the morning before, so the
number for this hour is a forecast, not a measurement. Of a day's forecasts the page takes the one of 10:00, whose misses it
quotes, and the one of 21:00 only if that is missing. The forecast made on the same day is left out.

| When | What the page shows |
|---|---|
| Tomorrow's forecast isn't there yet | Today alone, and "Tomorrow's forecast comes at about 10 AM." |
| It isn't there by 11 AM | "Tomorrow's forecast is late." |
| Today has no forecast | A rough estimate, which says so |

The rough estimate is the average of the same weekday and hour in the last three weeks, adjusted for the temperature now and in
the last two days. Its band is white. Yellow is Gridcast's forecast and nothing else.

| Data | From | How new |
|---|---|---|
| Gridcast's forecasts for today and tomorrow | [`latest.json`](https://raw.githubusercontent.com/asarkar17812/gridcast/public-forecast/latest.json) | Asked every hour. Tomorrow's comes at about 9:40 AM |
| The city's electricity use | [U.S. Energy Information Administration](https://www.eia.gov/electricity/gridmonitor/) | Each day comes the next morning |
| Weather in Central Park, forecast by the hour | [National Weather Service](https://www.weather.gov/documentation/services-web-api) | Asked every hour |
| Temperatures in Central Park, measured | the same service, through [Iowa State University](https://mesonet.agron.iastate.edu/) | Asked every hour |

[`api/city.py`](api/city.py) gathers the last three. [`api/fit_live.py`](api/fit_live.py) fitted the rough estimate to 2023 to 2025 and tested
it on January to November 2026, the months of Gridcast's own test: an average miss of 217 megawatts, against Gridcast's 119.
Its band, meant to hold 90% of the hours, held 88%, and 82% in summer. That test used measured temperatures. The page
also relies on forecast ones, so expect it to do worse. And 217 is against the EIA's figures, 119 against NYISO's.

### The record

Each report is a day: when its forecast was saved, when Gridcast's numbers became public, the forecast itself, drawn small, and
what the city used. Once the day is over, it also draws the grid operator's forecast (dashed) and the simple rule's (dotted), and
gives how far off all three were, as soon as that is known. The month is a house with a window for each day, the year a street
of twelve houses. What a visitor chose stands in the address, so a link opens the same days.

The service reads each file of the branch `public-forecast` once, and refuses one whose checksum isn't in the
branch's list. [`api/record.py`](api/record.py) puts the days together. It gives an average only for ten days or more, never one
of 2026 and 2027 together, and no number that is made from the red line for a day of 2027. The
[rules of the test](../forecasts/README.md#the-daily-score) ask for that.

The button does the same in the visitor's browser, straight from GitHub and without this app's service
([`client/src/check.ts`](client/src/check.ts)). It also checks that the lines of both lists fit together. It can't compare the
public numbers with the full files, which stay private because they hold NYISO's forecast.

### The averages of past days

The other side of the switch on How it works is an average weekday of each month: a normal, a hot, a stormy or a snowy one.
[`api/typical.py`](api/typical.py) works them out into `api/year.json`, from the EIA's figures for the city's use and the
National Weather Service's daily report for Central Park, 2022 to 2026. The program says what counts as hot or stormy.
Weekends and federal holidays are left out, and so is any kind of day that a month had fewer than four times.

Nothing updates this file by itself. To do it, run `python app/api/typical.py FOLDER`, then `python app/api/local.py --save`.
It downloads about 10 MB into `FOLDER`, which should be empty: a file already there is not fetched again. For a new year,
first add it to `YEARS` in the program.

### The street

The street around the numbers is only a drawing. Its season and weather follow the page, but the lit windows, the people
and the animals measure nothing. The numbers are always for the whole city.

On the website it is one of eleven places in the city, picked at random for each visit but never the same twice in a row.
`?place=canal` opens that one, and the button below the picture goes to the next. It moves, except where the device asks for
less movement, and another button pauses it. The browser remembers the last place, and a visitor who let it move all the same.

The drawings are in [`client/src/places`](client/src/places), which [`all.js`](client/src/places/all.js) lists: plain
outlines, without pictures or packages. A browser fetches the one it shows and then the next. The phone apps, and a browser
that can't fetch a drawing, show a street without a name. The hazy towers behind each street are in
[`behind.js`](client/src/places/behind.js). Many are real landmarks, but they stand only roughly where they should.

The subway signs show the lines that stop there on weekdays, from the [MTA's open data](https://data.ny.gov/d/39hk-dx4f) of
December 2026. The coloured circles are the MTA's trademarks. To draw plain letters instead, pass `{ letters: 'plain' }` to
`mount` where [`client/src/street/town.web.tsx`](client/src/street/town.web.tsx) calls it.
The letters in the circles are outlines from Overpass, and the Chinese characters on Canal Street are from Noto Sans TC, both
under the SIL Open Font License. The shops are invented.

### How far off the forecasts were

Live draws the average miss of Gridcast, the simple rule and the operator in each month of the 2026 test, worked out from
[`data/audit/load_by_day_2026.json`](../data/audit/load_by_day_2026.json).

### Appliances

`python app/api/appliances.py` downloads the U.S. government's lists of efficient products and prints the middle value of each
kind of appliance. Two heaters have no list, and [the program](api/appliances.py) says where their numbers come from. The hours
of use a day are our own choice. The price, 33 cents, is what one more kilowatt-hour cost a home in 2025 by Con Edison's average
bills, delivery included and the fixed monthly charge left out. [`api/service.py`](api/service.py) holds what the page shows, as
of 27 December 2026, so a new number has to be copied there by hand.

### The daily scores

From 2 January 2027 on, [`scripts/daily_score.py`](../scripts/daily_score.py) uploads how far off the forecast of 10:00, the
grid operator's and the simple rule's were on each day. The app copies that file every hour and shows it on Live, at
gridcastnyc.org/#accuracy, and on Record. The score [decides nothing](../forecasts/README.md#the-daily-score), and the page says so.

To see it filled on your computer, put made-up lines in `api/.score.jsonl`, in the form that `daily_scores` in
[`api/test_api.py`](api/test_api.py) makes. Git ignores the file. Remove it before you run `local.py --save`, which would
otherwise write the made-up scores into what the app carries.

## Put it on Amazon

<img src="../docs/images/amazon.svg" width="820" alt="How the site runs on Amazon. When someone visits: the visitor's browser asks CloudFront. It takes the pages from the website's S3 bucket, and passes requests to /api on to API Gateway, which asks a Lambda function in Python, which reads the data's S3 bucket. Every hour, at ten to: EventBridge Scheduler starts a second Lambda function. It gathers Gridcast's forecasts, records and scores from GitHub, the city's electricity use from the EIA and the weather from the National Weather Service and Iowa State University, and writes them to the data's bucket.">

| Service | Its job here |
|---|---|
| S3 | Stores the built website and the data files. Neither is open to the public directly |
| Lambda | Runs the Python service when someone asks, and the hourly gathering |
| API Gateway | Gives the service an address, and refuses more than about 10 requests a second |
| CloudFront | Gives everything one secure address, with copies near the visitor |
| EventBridge Scheduler | Starts the [hourly gathering](#the-hourly-gathering) |
| CloudWatch | Keeps the logs for 14 days, and watches whether the hourly gathering works |
| SNS | Sends an e-mail [if it stays broken](#the-hourly-gathering) |
| Budgets | Sends an e-mail when the whole account's month passes $2.50, or is expected to pass $5. It warns, it does not stop anything |

**Cost:** expected under $1 a month with few visitors, without an address of your own. That is an estimate from Amazon's
prices, not a measured bill.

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
allow only one. `terraform apply` asks for the e-mail address for cost warnings and the alarm, lists everything it would
create, and does nothing until you type `yes`. Amazon then mails you a link: click it within two days, or the alarm reaches
nobody. `publish.py` then uploads the app, checks that the public address shows it, and prints the address. The check leaves
out the live numbers, the record and the daily scores. The live numbers appear only after the
first [hourly gathering](#the-hourly-gathering).

- **To update the app,** sign in with `aws login`, then from the project folder run `cd app/client`, `npm ci`,
  `npm run build`, `cd ../..` and `python app/api/publish.py`. Or let GitHub do it (below).
- **To change the set-up in `infra`,** run `terraform apply` again. GitHub never does that.
- **To remove everything,** run `terraform destroy` in `app/infra`. It also deletes the files in both buckets. What it did not
  make stays: an address you bought and its records, and on GitHub the secret and the variable below. Delete the variable, or
  GitHub keeps trying to publish.
- **Keep `infra/terraform.tfstate`.** Terraform remembers there what it created, and cannot change or remove it without
  that file. Git ignores it.
- **To answer Terraform's questions once,** write them into `infra/terraform.tfvars`, for example
  `email = "you@example.com"`. Git ignores that file too.
- **Keep `domain` and `github` in that file** once you use them (below). Terraform does not ask for them, and an
  `apply` without them removes the address and GitHub's access.
- **In a copy of this project,** change `LEDGER_URL` and `DAILY_URL` in [`api/aws.py`](api/aws.py) and the addresses on GitHub in
  [`api/city.py`](api/city.py), or the pages show this repository's record and forecasts, and `SITE` in [`client/src/page.ts`](client/src/page.ts), which names gridcastnyc.org.

### The hourly gathering

EventBridge Scheduler starts the function `gridcast-refresh` at 50 minutes past every hour, New York time. It writes
eight files to the data bucket:

| File | What it holds | From |
|---|---|---|
| `ledger.jsonl` | The public list of saved forecasts | This repository, `main` |
| `forecast.json` | Gridcast's newest forecasts | Branch `public-forecast` |
| `public.json` | Gridcast's forecast for each day of the record | Branch `public-forecast` |
| `score.jsonl` | The daily scores of 2027 | Branch `score-record` |
| `practice.json` | The scores of the practice days in December 2026 | This repository, `main` |
| `others.json` | The grid operator's forecast and the simple rule's, for days that are over | Branch `operator-and-rule` |
| `city.json` | The city's electricity use and the weather, for the live page | EIA, National Weather Service, Iowa State University |
| `days.json` | What the city used on each day of the record, and its kind of day | EIA, Iowa State University |

- **If one part fails,** the others still run. The error stands in the CloudWatch log `/aws/lambda/gridcast-refresh` for 14
  days, and Amazon tries again.
- **If it stays broken,** Amazon sends an e-mail after three clock hours in which no run worked, and another when one works again
  ([`infra/alarm.tf`](infra/alarm.tf)). A single bad hour stays silent. The alarm does not notice a forecast that never reached
  GitHub: the [evening check](../docs/daily_run.md#who-notices-what) looks for that.
- **What is refused:** a ledger or a list of scores on GitHub that does not continue the copy, and a damaged forecast. The copy
  then stays.
- **To take the dashed and the dotted line off the record page,** disable the
  [task that fills the branch](../docs/daily_run.md#the-operators-forecast-and-the-simple-rule) `operator-and-rule` and delete
  the branch. The next hourly run empties `others.json`, the only file that holds them, and minutes later the page has no such lines.
- **To stop the gathering,** disable the schedule `gridcast-refresh` in the EventBridge Scheduler console. The next
  `terraform apply` turns it on again.

### Give it an address of your own

These steps have not been tried as written: for gridcastnyc.org the certificate and both addresses were first made
outside Terraform and then imported into it.

1. Buy one, and add it to `infra/terraform.tfvars`, for example `domain = "example.org"`.
2. Run `terraform apply -target=aws_acm_certificate.own`, then `terraform output dns`. It prints four records.
3. Add them where you bought the address, without a proxy in front. Then run `terraform apply`.

Amazon's certificate is free and renews itself, as long as the two records that start with `_` stay there.

### Let GitHub publish it

This has not been tried yet: up to 27 December 2026 every version went online by hand (above).

Once this is set up, every change of the app on `main` goes online by itself, after all [tests](../.github/workflows/app.yml)
have passed. To go back to an earlier version, revert the change on `main`.

1. In `infra/terraform.tfvars`, name the repository that may publish: `github = "owner/name"`. For a repository created
   after 15 July 2026, [GitHub adds two numbers](https://docs.github.com/en/actions/reference/security/oidc):
   `"owner@123/name@456"`. Then run `terraform apply`.
2. On GitHub, under Settings, Secrets and variables, Actions, add the secret `AMAZON_ROLE` with what
   `terraform output -raw github_role` prints, and the variable `AMAZON` with what `terraform output -raw publish` prints.

No Amazon key is stored on GitHub. Each run gets access for an hour. It can replace the app's files and code, but create
nothing and change no rights ([`infra/publish.tf`](infra/publish.tf)).

## What is not done

- Its author has opened the website on a phone, but nobody has tested it there step by step. The iPhone and Android versions build, and have never run on a phone.
- Safari itself hasn't been tried, only its engine (WebKitGTK 2.52, on Linux). The one screen reader tried is Orca, on Linux, not VoiceOver, NVDA or TalkBack.
- The live page knows only the city as a whole. The public data has the state's ten other regions too.
- It is in no app store. Apple and Google both charge for that.

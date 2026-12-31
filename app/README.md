# The app

Gridcast forecasts how much electricity New York City will use in each hour of the next day. This app shows the forecasts and
how far off they were, at <https://gridcastnyc.org>. The same code makes iPhone and Android versions, which have [never run
on a phone](#what-is-not-done).

<img src="../docs/images/site_how_it_works.png" width="820" alt="The page How it works for a hot day, July 1, 2026. Over a drawing of Union Square, a yellow band with light stripes shows a forecast for each hour, made afterward, and a red line what the city used. At 4 PM the forecast was 10,270 megawatts, and the city used 9,630. The band held 22 of 24 hours.">

*A hot day on How it works. Yellow is the forecast, with light stripes because it was made afterward, and red is what the city used.*

## Run it here

You need [Node](https://nodejs.org) 24 and Python 3.10 or newer. Start in the project folder:

```powershell
cd app/client
npm ci
npm run build
cd ../..
python app/api/local.py
```

Open <http://127.0.0.1:8000>. Ctrl+C stops it. Until the app is built, the address answers `not found`. New numbers come from
the internet.

**While changing it:** keep `local.py` running. In a second window, run `npm start` in `app/client` and press `w` for the
browser. Saved changes in `client` show at once. After one in `api`, start `local.py` again.

**As an app on a phone** (not tried yet): install [Expo Go](https://expo.dev/go), start the service with
`python app/api/local.py --lan`, run `npm start`, and scan the code it shows, on the same Wi-Fi.

**Tests:** `python -m pytest app/api`, and in `app/client` also `npm test` and `npm run types`. The first needs pytest,
Python 3.11 or newer and, on Windows, the `tzdata` package. `npm test` calls Python too, as `python` on Windows and `python3`
elsewhere.

**After a change of the chosen days, the year or the scores,** run `python app/api/local.py --save`. It updates the app's
copy. A test reminds you.

## Behind the pages

| Page | What it shows |
|---|---|
| Live | [Gridcast's forecast](#the-live-page) for this hour, today and tomorrow. How far off it was in the [2026 test](#how-far-off-the-forecasts-were) and, from January 2027, on [each day](#the-daily-scores). What better forecasts could do, though none of that has happened. What [appliances](#appliances) use and cost |
| Map | [Which parts of the city](#the-map) use the most electricity, each hour of today and tomorrow, as an estimate. A street for each district. The chance of outage reports, and past outages |
| How it works | A [real day of 2026](#the-real-days) for each month and kind of weather, or the [average of past days](#the-averages-of-past-days). Then how a forecast is made, its limits and technical details |
| Record | Each [daily forecast](#the-record), when it was saved and made public, and how far off it was. Also by month, year and [kind of day](#the-kinds-of-day) |
| About | Who made it, and why |

Gridcast is compared with the forecast of NYISO, New York's grid operator, and with a simple rule, which corrects that
forecast for its recent misses. NYISO has no part in Gridcast and does not use or endorse it.

- **[client](client)** is what you see, in React Native with [Expo](https://expo.dev). It keeps a copy of numbers that rarely
  change, for when there is no connection.
- **[api](api)** is the service that works out averages and verdicts, in Python with nothing to install.
- **[infra](infra)** lists what to create on Amazon, for [Terraform](https://developer.hashicorp.com/terraform).

What the city used comes from the U.S. Energy Information Administration (EIA). NYISO's hourly forecast appears only on
[Record](#the-record), for past days. That is my decision, not NYISO's. All sources and their terms are on the
[data page](../data/README.md#sources-and-terms).

### The live page

The [daily run](../docs/amazon.md), also on Amazon, publishes Gridcast's forecasts to a GitHub branch,
[`public-forecast`](https://github.com/asarkar17812/gridcast/tree/public-forecast). Every hour, a
[program on Amazon](#the-hourly-gathering) fetches the newest for the site.

Today's was made the morning before, so the number for this hour is a forecast, not a measurement. The page takes the forecast
of 10:00, whose misses it quotes, or the one of 21:00 if that is missing.

For days from December 30, 2026 on, the forecasts of a [newer model](../docs/combined_2027.md) on
[`public-forecast-combined`](https://github.com/asarkar17812/gridcast/tree/public-forecast-combined) come first. Those for
December are practice. The model above is the backup: its forecast shows until the other is there, or if that one can't be used.
Record keeps the backup's forecast for every practice day, because their scores are for it.

Until tomorrow's forecast is there, the page says when it usually comes, and from 11 AM that it is late. If today has none, it
shows a rough estimate, with a white band, and says so.

| Data | From | New |
|---|---|---|
| Gridcast's forecasts | [`latest.json`](https://raw.githubusercontent.com/asarkar17812/gridcast/public-forecast-combined/latest.json) | Planned for about 10:30 AM |
| The backup's forecasts | [`latest.json`](https://raw.githubusercontent.com/asarkar17812/gridcast/public-forecast/latest.json) | Planned for about 9:40 AM |
| The city's electricity use | [EIA](https://www.eia.gov/electricity/gridmonitor/) | The next morning |
| Weather forecast for Central Park | [National Weather Service](https://www.weather.gov/documentation/services-web-api) | Every hour |
| Temperatures measured there | The same, through [Iowa State University](https://mesonet.agron.iastate.edu/) | Every hour |

[`api/city.py`](api/city.py) gathers all but the forecasts. The rough estimate averages the same weekday and hour of the last three
weeks, adjusted for the temperature now and in the last two days.

[`api/fit_live.py`](api/fit_live.py) fitted it to 2023 to 2025 and tested it on January to November 2026. It missed by 217
megawatts on average, and Gridcast by 106. Its band, meant to hold 90% of the hours, held 88%, and 82% in summer. Expect
worse on the page: that test used measured temperatures, the page also forecast ones. And 217 is against the EIA's figures,
106 against NYISO's.

### The map

- **Electricity.** Gridcast's forecast for the city, [split over 58 community districts](../docs/local_demand.md). It is an
  estimate: no hourly use is published for any part of the city. [`api/areas.py`](api/areas.py) splits it, and the shares come
  from the fixed `api/areas.json`. A day without a forecast by Gridcast has no map. The Rockaways have no number, because
  another company serves them.
- **Outage reports.** The [chance](../docs/power_outages.md) that people in at least two buildings of a district tell 311, the city's help
  line, that they have no electricity. A separate task on Amazon writes it to `outages.json` in the data bucket. Unless its first
  day is today or yesterday, the page shows only past outages, from the fixed `api/past_outages.json`.
- **Streets.** [`places/district.js`](client/src/places/places/district.js) builds one for each district from its own mix of
  houses, stations and shops. The mix comes from the city's records, the shop names are invented. The phone apps don't have them.

To see chances on your own computer, copy an `outages.json` to `api/.outages.json`. Git ignores it.

### How far off the forecasts were

The average misses for 2026 are those of forecasts made in December 2026, for January to November. The same days helped to
choose the newer model, so expect it to do less well on new days. Unlike a daily forecast, they used NYISO's final figures of
past use. The scores are in [`data/audit`](../data/audit): `combined_2026.json` overall, `combined_by_day_2026.json` by day, and
`combined_days_2026.json` for days expected to be busiest. The backup's are in the files that begin with `load_` instead.

### The daily scores

From January 2, 2027, [`scripts/daily_score.py`](../scripts/daily_score.py) uploads how far off the three forecasts were on
each day. [Live](https://gridcastnyc.org/#accuracy) and Record show them. The score
[decides nothing](../forecasts/README.md#the-daily-score), and the page says so.

To see it filled, put made-up lines in `api/.score.jsonl`, as `daily_scores` in [`api/test_api.py`](api/test_api.py) makes
them. Git ignores the file. Remove it before you run `local.py --save`, or the made-up scores end up in the app.

### Appliances

`python app/api/appliances.py` downloads the U.S. government's ENERGY STAR lists and prints the middle value of each kind of
appliance. Two heaters have no list, and [the program](api/appliances.py) says where their numbers come from. The hours of
use a day are my own choice. The price, 33 cents, is what one more kilowatt-hour cost a home in 2025 by Con Edison's average
bills. It includes delivery, but not the fixed monthly charge. The page's numbers are of December 27, 2026. Copy new ones
into [`api/service.py`](api/service.py) by hand.

### The real days

For each month of 2026, How it works has one day of each kind of weather that came up ([`api/real.py`](api/real.py)). The
rule that picks it looks at no forecast and no miss: of the workdays of that kind, the middle one by busiest hour. If there
are none, it picks from weekends and holidays.

From January to November the forecasts are those of the 2026 test
([`load_levels_2026.json`](../data/audit/load_levels_2026.json)), made afterward. December has the practice days that are
over, saved in advance, whose scores do not count.

### The averages of past days

These are average weekdays of each month since 2022: normal, hot, stormy or snowy. Weekends and federal holidays are left
out, and so is any kind of day that a month had only once. [`api/typical.py`](api/typical.py) makes them from the EIA's
figures and the National Weather Service's reports, through Iowa State University.

To update them and the real days up to November, run `python app/api/typical.py FOLDER`, then
`python app/api/local.py --save`. The first downloads over 20 MB and keeps about 4 in `FOLDER`, which should be empty: a file
already there is not fetched again. For a new year, first add it to `YEARS` in the program.

### The record

<img src="../docs/images/site_record.png" width="820" alt="The Record page for all of 2026, under the heading Most of 2026, forecast afterward. Each of twelve houses is a month, and each window a day. The lower a window's shade, the further off the forecast was. July has the most dark windows. Average miss in megawatts over the 334 days forecast afterward: Gridcast 106, simple rule 125, grid operator 130.">

*Record, for all of 2026. The lower a window's shade, the further off that day's forecast was.*

Each report is a day, with the forecast in yellow. Once the day is over, it adds what the city used (red), NYISO's forecast
(dashed) and the simple rule's (dotted). How far off all three were follows later.

The service refuses a public forecast whose checksum is not in the list on its branch. [`api/record.py`](api/record.py)
follows the [rules of the test](../forecasts/README.md#the-daily-score). It averages only ten days or more, never 2026 and
2027 together, and makes no number from the red line for a day of 2027. It ends with December 31, 2027.

A button checks the newest files and their list in the visitor's browser, straight from GitHub
([`client/src/check.ts`](client/src/check.ts)). It cannot compare the public numbers with the full files, which stay private
because they hold NYISO's forecast.

### The kinds of day

[`api/kinds.py`](api/kinds.py) says what makes a day hot, stormy, freezing, snowy, or a sudden surge or drop, from public
weather and the EIA's figures. The rules were fixed before the 2027 test, so nobody can choose them after seeing its scores.
A day's kinds are final three days after it ended, or up to 30 if a figure is missing.

### The street

The street is only a drawing. Its people and animals measure nothing, nor do its lit windows, except on
[Record](#the-record). The numbers are for the whole city, except on [Map](#the-map).

The website picks one of eleven places at random for each visit. `?place=canal` opens that one. The drawings are in
[`client/src/places`](client/src/places). The towers behind stand only roughly where they should, and the shops are invented.

The subway signs show the lines that stop there on weekdays, from the [MTA's open data](https://data.ny.gov/d/39hk-dx4f) of
December 2026. The colored circles are the MTA's trademarks. To draw plain letters instead, pass `{ letters: 'plain' }` to
`mount` in [`client/src/street/town.web.tsx`](client/src/street/town.web.tsx). The letters are outlines from Overpass and the
Chinese characters from Noto Sans TC, both under the SIL Open Font License.

### The look

The typefaces are [Overpass](https://github.com/RedHatOfficial/Overpass) and
[Sansita](https://github.com/Omnibus-Type/Sansita), both free to use, with their licenses in `client/public`.

No program here makes the icons or the pictures for shared links, one for each page (`client/public/preview-*.png`). Replace
them by hand, under a new name, because chat services keep the old picture of a name. `preview.png` is a copy of Live's.

`client/public/.well-known/security.txt` says where to report a security problem. Renew its date before December 1, 2027,
when it runs out.

## Put it on Amazon

<img src="../docs/images/amazon.svg" width="820" alt="How the site runs on Amazon. When someone visits: the visitor's browser asks CloudFront. It takes the pages from the website's S3 bucket, and passes requests to /api on to API Gateway, which asks a Lambda function in Python, which reads the data's S3 bucket. Every hour, at ten to: EventBridge Scheduler starts a second Lambda function. It gathers Gridcast's forecasts, records and scores from GitHub, the city's electricity use from the EIA and the weather from the National Weather Service and Iowa State University, and writes them to the data's bucket.">

The drawing shows what the code in [`infra`](infra) sets up. On December 28, 2026 the site was online, and the
[gathering](#the-hourly-gathering) had run.

Both buckets are closed to the public. API Gateway refuses more than about 10 requests a second. Amazon sends an email when
the whole account's monthly bill passes $2.50, or is expected to pass $5, but stops nothing.

**Cost:** under $1 a month with few visitors and no address of your own, by an estimate of December 2026.

You need an [Amazon account](https://aws.amazon.com/free/), what [Run it here](#run-it-here) needs, the AWS CLI and
Terraform (at least 2.32 and 1.10). On Windows:

```powershell
winget install Amazon.AWSCLI
winget install Hashicorp.Terraform
```

Then, in a new window, from the project folder:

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

`aws login` opens the browser, so you store no key yourself. `terraform apply` asks where to send cost warnings and the
alarm, lists what it would create, and does nothing until you type `yes`. Amazon then emails you a link: click it within two
days, or the alarm reaches nobody. `publish.py` uploads the app and checks the pages and the fixed numbers, not those that
change daily. Live numbers appear after the first gathering.

- **To update the app,** run `aws login`, then in `app/client` the commands from `npm ci` on.
- **To go back,** revert the change in git and update again.
- **To change `infra`,** run `terraform apply` again. GitHub never does. To undo it, restore the old files and apply again.
- **To remove everything,** run `terraform destroy` in `app/infra`. It also empties and deletes both buckets. A bought address,
  its records, and GitHub's secret and variable stay. Delete the variable, or GitHub keeps trying to publish.
- **Keep `infra/terraform.tfstate`.** Without it Terraform cannot change or remove what it created, nor `publish.py` find it.
- **Answer Terraform's questions once** in `infra/terraform.tfvars`, such as `email = "you@example.com"`. Git ignores both files.
- **Keep `domain` and `github` there** once used (below). Terraform does not ask for them. An `apply` without them plans to
  remove the address and GitHub's access, and waits for your `yes`.
- **In a copy of this project,** replace `asarkar17812` and `gridcastnyc.org` throughout `app`, or it shows this repository's forecasts.

### The hourly gathering

At 50 minutes past every hour, New York time, the schedule `gridcast-refresh` starts a function that writes nine files:

| File | Content | From |
|---|---|---|
| `ledger.jsonl`, `practice.json` | List of saved forecasts, practice scores | This repository, `main` |
| `forecast.json`, `public.json` | Gridcast's forecasts, newest and by day | Branch `public-forecast` |
| `score.jsonl` | Daily scores of 2027 | Branch `score-record` |
| `others.json` | Operator's and simple rule's forecasts for past days | Branch `operator-and-rule` |
| `city.json`, `days.json` | Electricity use and weather, by hour and day | EIA, National Weather Service, Iowa State University |
| `local.json` | The newest forecasts, [split over the city's districts](../docs/local_demand.md) | `forecast.json`, `city.json` and the fixed `areas.json` |

- **If one part fails,** a server that took no connection is asked once more. After that, its old copy stays, the others still
  run, and Amazon tries again. The CloudWatch log
  `/aws/lambda/gridcast-refresh` keeps the error for 14 days.
- **If it stays broken,** Amazon sends an email after three clock hours in which no run worked, and another when one works
  again ([`infra/alarm.tf`](infra/alarm.tf)). A single bad hour stays silent. The alarm does not notice a forecast that never
  reached GitHub: the [evening check](../docs/daily_run.md#who-notices-what) looks for that.
- **To take the operator's and simple rule's lines off the site,**
  [disable their task and delete its branch](../docs/daily_run.md#the-operators-forecast-and-the-simple-rule). The next run
  empties `others.json`. Enabling the task undoes it.
- **To stop the gathering,** disable its schedule in the EventBridge Scheduler console. Enabling it, or the next
  `terraform apply`, undoes that.

### Give it an address of your own

Not tried as written: gridcastnyc.org's certificate and addresses were made outside Terraform, then imported.

1. Buy one, and add `domain = "example.org"` to `infra/terraform.tfvars`.
2. Run `terraform apply "-target=aws_acm_certificate.own"`, then `terraform state show "aws_acm_certificate.own[0]"`.
   Under `domain_validation_options` it lists two records. Add them where you bought the address.
3. Run `terraform apply`. It waits until Amazon finds them. Then `terraform output dns` prints these two and two more. Add the
   new ones without a proxy. The bare address needs a DNS service that allows a CNAME there.

The certificate is free and renews itself while the two records starting with `_` stay. To undo this, take `domain` out
and apply again.

### Let GitHub publish it

Not tried yet: up to December 28, 2026 every version went online by hand. Once set up, every change of the app on `main`,
reverts included, goes online after all [tests](../.github/workflows/app.yml) pass.

1. Add `github = "owner/name"` to `infra/terraform.tfvars`, or `"owner@123/name@456"` with
   [GitHub's numbers](https://docs.github.com/en/actions/reference/security/oidc) if the repository was created after
   July 15, 2026. Then run `terraform apply`.
2. On GitHub, under Settings, Secrets and variables, Actions, add the secret `AMAZON_ROLE` (from
   `terraform output -raw github_role`) and the variable `AMAZON` (from `terraform output -raw publish`).

No Amazon key is stored on GitHub. For an hour, each run can replace or delete the app's files and replace its code, but
create nothing and change no rights ([`infra/publish.tf`](infra/publish.tf)). Deleting the variable stops it.

## What is not done

- I have opened the website on a phone, but nobody has tested it there step by step. The iPhone and Android code builds, but has
  never run on a phone.
- Safari itself has not been tried, only its engine (WebKitGTK 2.52, on Linux). The only screen reader tried is Orca, on Linux,
  not VoiceOver, NVDA or TalkBack.
- It shows only the city. The public data has the state's ten other regions too.
- It is in no app store. Apple and Google both charge for that.

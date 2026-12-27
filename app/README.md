# The app

Gridcast as an app: example forecasts with made-up numbers, a live estimate of what the city uses right now, average
days for each month and weather, the 2026 scores, and the record of daily forecasts. One codebase makes the website, the iPhone app and the Android app. The website
is online, on Amazon: <https://gridcastnyc.org>. It also runs on your own computer, for free.

| Folder | What it is | Made with |
|---|---|---|
| [client](client) | What you see | React Native, with [Expo](https://expo.dev) |
| [api](api) | The service that gives the app its data | Python, nothing to install |
| [infra](infra) | The list of what to create on Amazon | [Terraform](https://developer.hashicorp.com/terraform) |

All scores and verdicts are worked out in [`api/service.py`](api/service.py). The client only shows them.
It carries the examples and the scores with it, so they show at once on a slow connection, and also without one.

The example days are the web page's ([`demo/fixtures`](../demo/fixtures)) and one ordinary winter day of its own
([`api/examples`](api/examples)). Nobody picks what happened on them: [`demo/outcomes.mjs`](../demo/outcomes.mjs) draws it.
The typefaces are [Overpass](https://github.com/RedHatOfficial/Overpass), drawn after the letters on American road signs,
and [Sansita](https://github.com/Omnibus-Type/Sansita). Both are free to use, and their licences are in `client/public`.
The picture for shared links (`client/public/preview.png`) is a plain file.

### The live page

It is not Gridcast's forecast, which contains NYISO's data and stays private. It is a much simpler estimate from public
data: the average of the same hour in the last three weeks, moved to this hour's temperature.

| Data | From | How new |
|---|---|---|
| The city's electricity use | [U.S. Energy Information Administration](https://www.eia.gov/electricity/gridmonitor/) | Each day comes the next morning |
| Weather in Central Park, forecast by the hour | [National Weather Service](https://www.weather.gov/documentation/services-web-api) | Asked every hour |
| Temperatures in Central Park, measured | the same service, through [Iowa State University](https://mesonet.agron.iastate.edu/) | Asked every hour |

[`api/city.py`](api/city.py) gathers them. [`api/fit_live.py`](api/fit_live.py) fitted the rule to 2023 to 2025 and tested
it on 2026: an average miss of 211 megawatts, against Gridcast's 119. Its band held 89% of the hours, and 82% in summer.
That test used measured temperatures. The live page also relies on forecast ones, so it does a little worse.

### The year page

It shows an average weekday of each month: a normal, a hot, a stormy or a snowy one. The numbers come from the same public
data, from 2022 on, and [`api/typical.py`](api/typical.py) works them out into `api/year.json`. It says there what counts as
hot or stormy. Weekends and federal holidays are left out, and so is any kind of day that a month had fewer than four times.
Nothing updates this file by itself. To do it, run `python app/api/typical.py some-folder`, then `local.py --save`.

The street around the numbers is only a drawing. Its season and weather follow the page, but the lit windows, the people
and the rat measure nothing.

NYISO's values may not be republished, so the app holds none. It reads only files that are public in this repository.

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
examples or the scores, run `python app/api/local.py --save`: it updates what the app carries. A test reminds you.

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
| EventBridge Scheduler | Starts the hourly gathering |
| Budgets | Sends an e-mail when the month gets expensive. It warns, it does not stop anything |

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
that the public address shows it, and prints the address.

- **To update the app,** run the last five lines again, or let GitHub do it (below).
- **To change the set-up in `infra`,** run `terraform apply` again. GitHub never does that.
- **To remove everything,** run `terraform destroy`.
- **Keep `infra/terraform.tfstate`.** Terraform remembers there what it created, and cannot change or remove it without
  that file. Git ignores it.
- **To answer Terraform's questions once,** write them into `infra/terraform.tfvars`, for example
  `email = "you@example.com"`. Git ignores that file too.

### Give it an address of your own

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

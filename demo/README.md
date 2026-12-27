# The first web page

Gridcast's first public page, still online at [asarkar17812.github.io/gridcast](https://asarkar17812.github.io/gridcast/).
The [app](../app/README.md) is now the main site.

<img src="../docs/images/page.png" width="820" alt="The top of the Gridcast web page. Under the heading How much electricity will New York City use tomorrow, a striped box holds an example with made-up numbers: a chart of a hot day with the hourly forecast, its 50% and 90% ranges and what happened, and beside it the numbers for 5 PM.">

The four days in the striped box are invented. The rest is real: the scores come from [data/audit](../data/audit) and the record
from the [public ledger](../forecasts/ledger.jsonl), whose checksums the page can check in your browser.

To run it on your own computer, with [Node](https://nodejs.org) 24 and nothing else to install, from the project folder:

```powershell
node demo/server.mjs
```

Then open <http://127.0.0.1:4173>.

- `node demo/export.mjs FOLDER` writes the page as plain files, for any web host. GitHub
  [does so](../.github/workflows/website.yml) whenever the page changes or a daily forecast goes on record.
- `node --test "demo/*.test.mjs"` runs the tests, some of them in Chrome if it is installed.
- The app uses the same example days, from [fixtures](fixtures). After a change there, [update what the app carries](../app/README.md#run-it-here).

# Colombia economy dashboard

A static one-page dashboard (Plotly) of Colombia's economy since January 2015, rebuilt
every day by GitHub Actions and published on GitHub Pages.

| Chart | Source |
|---|---|
| Real GDP growth, % y/y, quarterly | DANE via Banco de la República (BanRep) series 15271 |
| Headline CPI inflation, % y/y, monthly, with the 3% ± 1 target band | DANE via BanRep series 15270 |
| Core inflation excluding food and regulated prices, % y/y, monthly | BanRep series 15390 |
| Real exchange rate vs the US, Jan 2015 = 100 | BanRep SDMX `DF_TRM`, BanRep series 15000, BLS `CUUR0000SA0` |
| Policy rate, DTF and 10-year TES yield, % | BanRep SDMX `DF_TPM`, `DF_DTF`, `DF_TES` |
| Unemployment rate, %, monthly | DANE GEIH via BanRep series 15312 |

No API keys are needed. Sources:
- **BanRep SDMX service** (documented):
  `https://totoro.banrep.gov.co/sdmx/rest/data/BANREP.CIE,<FLOW>/?format=csv`
- **BanRep statistics website data feed** (undocumented, the JSON service behind
  suameca.banrep.gov.co): `.../estadisticaEconomicaRestService/consultaInformacionSerie?idSerie=<id>`.
  Because it is undocumented, it could change without notice. If it does, the daily run
  fails and the last good page stays up.
- **BLS public API v1** (no key).

## Run locally

```
python build.py          # writes site/index.html, data.json, data.csv, refresh-log.txt
python -m http.server 8765 --directory site
```

`build.py` uses only the Python standard library. It exits with code 1 and writes
nothing if any source fails or returns implausible values, so a bad refresh never
replaces a good page.

## Deploy

1. Push this repository to GitHub.
2. In Settings → Pages, set **Source** to **GitHub Actions**.
3. Under Actions → *Refresh dashboard*, click **Run workflow** for a manual run. It also
   runs daily at 13:30 UTC (08:30 in Bogotá).

Each run's log appears in the run's summary page. See `VERIFICATION.md` for the spot
checks against official sources.

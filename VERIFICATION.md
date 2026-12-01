# Verification

Checked on 2026-11-30 (Bogotá time), against the build of 2026-12-01 04:36 UTC.
For each series, one observation from the dashboard's data (`site/data.json`)
was compared with the value the official publisher shows on its own page or file.
Where possible, the check uses a different system from the one the dashboard
fetches from.

| # | Series (dashboard) | Dashboard value | Date | Official value | Where checked | Match |
|---|---|---|---|---|---|---|
| 1 | Real GDP growth, y/y, original series (BanRep feed, series 15271) | 0.49% | Q3 2026 | 0.5% ("serie original, crece 0,5%"), preliminary | [DANE, PIB información técnica](https://www.dane.gov.co/index.php/estadisticas-por-tema/cuentas-nacionales/cuentas-nacionales-trimestrales/pib-informacion-tecnica) (published 17/11/2026) | Y (DANE rounds to 1 decimal) |
| 2 | Headline CPI inflation, y/y (series 15270) | 6.30% | Oct 2026 | 6.30%, from DANE's index: 161.32 / 151.76 − 1 (Oct 2026 vs Oct 2025). Also shown as 6,30 % (31/10/2026) in BanRep's indicator bar | [DANE IPC annex, indices](https://www.dane.gov.co/files/operaciones/IPC/oct2026/anex-IPC-Indices-oct2026.xlsx), sheet IndicesIPC, row Octubre | Y |
| 3 | Core inflation excluding food and regulated prices (series 15390) | 5.91% | Oct 2026 | 5,91% (31/10/2026) | [BanRep, Inflación básica](https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/100006/inflacion_basica) (latest-value panel) | Y (same publisher and database as the feed, see note) |
| 4a | RER input: Colombia CPI index, Dec 2018 = 100 (series 15000) | 161.32 | Oct 2026 | 161.32 | [DANE IPC annex, indices](https://www.dane.gov.co/files/operaciones/IPC/oct2026/anex-IPC-Indices-oct2026.xlsx), sheet IndicesIPC, row Octubre | Y |
| 4b | RER input: US CPI-U, NSA (BLS CUUR0000SA0) | 337.511 | Oct 2026 | 337.511 | [BLS CPI release, Table 1](https://www.bls.gov/news.release/cpi.t01.htm) (Oct 2026, unadjusted, All items) | Y |
| 4c | RER input: TRM COP/USD, daily (BanRep SDMX DF_TRM) | 3,498.46 | 28–30 Nov 2026 | 3,498.46 (valid 2026-11-28 to 2026-11-30) | [Superintendencia Financiera TRM on datos.gov.co](https://www.datos.gov.co/resource/32sa-8pi3.json) (the TRM certifier, a different system) | Y |
| 5a | Monetary policy rate (SDMX DF_TPM) | 12.25% | Oct 2026 | 12,25%; the Board kept the rate unchanged on 30 Oct 2026 | [BanRep news / Junta Directiva press release](https://www.banrep.gov.co/es/noticias) | Y |
| 5b | DTF 90-day (SDMX DF_DTF) | 10.70% (daily obs., weekly rate) | week to 04/12/2026 | 10,70% (effective annual), weekly DTF, 04/12/2026 | [BanRep, CDT/DTF page](https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/220003/tasas_interes_cdt_dtf) | Y (see note) |
| 5c | 10-year TES zero-coupon yield, pesos (SDMX DF_TES, TES_10Y_COP) | 13.74% (daily obs.) | 27/11/2026 | 13,74% | [BanRep, Tasas Cero Cupón TES](https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/220002/tasas_interes_cero_cupon_tes) | Y (see note) |
| 6 | Unemployment rate, national (series 15312) | 8.39% | Oct 2026 | 8,4% ("la tasa de desocupación del total nacional fue 8,4%") | [DANE, Empleo y desempleo](https://www.dane.gov.co/index.php/estadisticas-por-tema/mercado-laboral/empleo-y-desempleo) (boletín dated 30/11/2026) | Y (DANE rounds to 1 decimal) |
| — | Real exchange rate (computed) | 99.2 | Oct 2026 | Not an official series: it is computed from rows 4a, 4b and 4c. Jan 2015 = 100.0 by construction | — | n/a |

## Notes

- **The CPI annual rate (row 2)** was recomputed from DANE's own index levels, because
  DANE's IPC page posts the figures as Excel annexes rather than page text. BanRep's
  indicator bar, which is separate from the series feed, also shows 6,30 % for 31/10/2026.
- **Core inflation (row 3)** is a Banco de la República measure, so the only official
  page is BanRep's own statistics website. That page is served from the same database
  as the feed the dashboard uses. The check confirms the dashboard reads the right
  series, but it is not an independent second source. BanRep's older pages on
  banrep.gov.co now return 404, or a bot check that I did not try to get past.
- **DTF and TES (rows 5b, 5c)** were checked with the latest daily observation that
  BanRep's website shows, which comes from the same SDMX flow the dashboard downloads.
  The dashboard plots the *monthly* series from that flow:
  - For TES, the monthly value is the last trading day of the month. On 2026-10-30 the
    daily value was 13.25, the same as the plotted Oct 2026 value.
  - For DTF, the plotted Oct 2026 value (10.52) is BanRep's published monthly DTF, which
    differs from both the October average (10.39) and the month-end value (10.55) of
    the weekly rate. I did not find that monthly figure displayed on a BanRep page.
    It comes straight from BanRep's documented SDMX service, unmodified.
- The monthly policy rate equals the daily rate in every month (checked May–Oct 2026),
  so 12.25% for Oct 2026 is the month-end rate.

## Refresh log

Local run against the live APIs (Windows, Python 3.12.10), 2026-12-01 04:36 UTC, exit code 0:

```
SUAMECA: fetched series 15271, 15270, 15390, 15000, 15312
SDMX: fetched DF_TPM, DF_DTF, DF_TES, DF_TRM (last daily TRM 2026-11-30)
BLS: fetched CUUR0000SA0 (2015-01 to 2026-10)
Sanity checks passed
Build complete at 2026-12-01 04:36 UTC
```

The failure path was also exercised. An earlier run hit a parsing bug and printed
`REFRESH FAILED: SUAMECA series 15270: unexpected response (...)`, exiting with code 1
before writing any output.

### GitHub Actions

- [Run 46578657533](https://github.com/colegarda/colombia-econ-dashboard/actions/runs/46578657533)
  (manual trigger, 2026-12-01 04:50 UTC) **failed**:
  `CERTIFICATE_VERIFY_FAILED ... unable to get local issuer certificate` for
  suameca.banrep.gov.co. The server does not send its intermediate certificate, so
  nothing was deployed and the failure path behaved as intended. Fixed by adding
  DigiCert's intermediate `GeoTrust EV RSA CA G2` (`certs/GeoTrustEVRSACAG2.pem`,
  SHA-1 687D4A4D47014F91217E4A062BBF9D238358943E, matching the server's chain) to the
  trust store. TLS verification stays on.
- [Run 46578959166](https://github.com/colegarda/colombia-econ-dashboard/actions/runs/46578959166)
  (manual trigger, 2026-12-01 04:54 UTC) **succeeded**. Build 1m01s and deploy 11s
  both passed; the page is live at https://colegarda.github.io/colombia-econ-dashboard/.
  Build log:

```
SUAMECA: fetched series 15271, 15270, 15390, 15000, 15312
SDMX: fetched DF_TPM, DF_DTF, DF_TES, DF_TRM (last daily TRM 2026-11-30)
BLS: fetched CUUR0000SA0 (2015-01 to 2026-10)
Sanity checks passed
Build complete at 2026-12-01 04:54 UTC
Wrote /home/runner/work/colombia-econ-dashboard/colombia-econ-dashboard/site/index.html
```

The live page's header showed "Last successful data refresh: 2026-12-01 04:54 UTC" when
checked in a browser. The data matched the local build above.

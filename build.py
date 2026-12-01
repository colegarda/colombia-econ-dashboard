#!/usr/bin/env python3
"""Fetch Colombian macro series from official sources and build site/index.html.

Standard library only. Exits non-zero (and writes nothing) if any source fails
or returns implausible data, so a broken refresh never replaces a good page.
"""
from __future__ import annotations

import csv
import io
import json
import ssl
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site"
START = "2015-01"  # first month shown on every chart
UA = {"User-Agent": "colombia-econ-dashboard/1.0 (python-urllib; daily refresh)"}

SDMX = "https://totoro.banrep.gov.co/sdmx/rest/data/BANREP.CIE,{flow}/?format=csv"
SUAMECA = ("https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/"
           "estadisticaEconomicaRestService/consultaInformacionSerie?idSerie={sid}")
SUAMECA_PAGE = "https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/{sid}/"
BLS = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
COT = timezone(timedelta(hours=-5))  # Colombia, no DST


class DataError(RuntimeError):
    pass


# suameca.banrep.gov.co does not send its intermediate certificate. Windows fetches
# it automatically; OpenSSL (Linux CI) does not. Add DigiCert's published
# intermediate (http://cacerts.digicert.com/GeoTrustEVRSACAG2.crt, SHA-1
# 687D4A4D47014F91217E4A062BBF9D238358943E) to the default trust store. Full
# verification stays on: the chain must still end at a trusted system root.
TLS = ssl.create_default_context()
TLS.load_verify_locations(cafile=str(ROOT / "certs" / "GeoTrustEVRSACAG2.pem"))


# ---------------------------------------------------------------- fetching
def http(url: str, body: dict | None = None, tries: int = 4) -> bytes:
    data = json.dumps(body).encode() if body is not None else None
    headers = dict(UA, **({"Content-Type": "application/json"} if body else {}))
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=180, context=TLS) as r:
                return r.read()
        except Exception as e:  # network errors, 5xx
            if attempt == tries:
                raise DataError(f"GET {url} failed after {tries} tries: {e}") from e
            time.sleep(5 * attempt)
    raise AssertionError


def sdmx(flow: str) -> list[dict]:
    rows = list(csv.DictReader(io.StringIO(http(SDMX.format(flow=flow)).decode("utf-8-sig"))))
    if not rows or "OBS_VALUE" not in rows[0]:
        raise DataError(f"SDMX {flow}: unexpected response")
    return rows


def sdmx_monthly(flow: str, measure: str) -> dict[str, float]:
    out = {}
    for r in sdmx(flow):
        if r.get("MEASURE") == measure and r.get("FREQ") == "M":
            out[r["TIME_PERIOD"][:7]] = float(r["OBS_VALUE"])
    if not out:
        raise DataError(f"SDMX {flow}/{measure}: no monthly observations")
    return out


def trm_monthly_avg() -> tuple[dict[str, float], str]:
    by_month: dict[str, list[float]] = defaultdict(list)
    today = datetime.now(COT).date().isoformat()
    last_day = ""
    for r in sdmx("DF_TRM"):
        if r.get("CURRENCY") != "COP" or r.get("CURRENCY_DENOM") != "USD" or r.get("FREQ") != "D":
            continue
        d = r["TIME_PERIOD"][:10]
        if d > today:  # TRM is published the day before it takes effect
            continue
        by_month[d[:7]].append(float(r["OBS_VALUE"]))
        last_day = max(last_day, d)
    if not by_month:
        raise DataError("SDMX DF_TRM: no COP/USD daily observations")
    # Only complete months: drop the current (partial) month.
    current = today[:7]
    return {m: sum(v) / len(v) for m, v in by_month.items() if m < current}, last_day


def suameca(sid: int) -> tuple[dict, list[tuple[date, float]]]:
    try:
        payload = json.loads(http(SUAMECA.format(sid=sid)).decode("utf-8"))
        s = payload[0]
        epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
        pts = [((epoch + timedelta(milliseconds=ms)).astimezone(COT).date(), float(v))
               for ms, v in s["data"] if v is not None]
    except DataError:
        raise
    except Exception as e:
        raise DataError(f"SUAMECA series {sid}: unexpected response ({e})") from e
    if not pts:
        raise DataError(f"SUAMECA series {sid}: no data")
    return s, sorted(pts)


def suameca_monthly(sid: int) -> tuple[dict, dict[str, float]]:
    meta, pts = suameca(sid)
    out = {f"{d.year}-{d.month:02d}": v for d, v in pts}
    if len(out) != len(pts):
        raise DataError(f"SUAMECA series {sid}: more than one observation per month")
    return meta, out


def suameca_quarterly(sid: int) -> tuple[dict, dict[str, float]]:
    meta, pts = suameca(sid)
    out = {}
    for d, v in pts:
        if d.month not in (3, 6, 9, 12):
            raise DataError(f"SUAMECA series {sid}: {d} is not a quarter-end date")
        out[f"{d.year}-Q{d.month // 3}"] = v
    return meta, out


def bls_cpi() -> dict[str, float]:
    out: dict[str, float] = {}
    last = date.today().year
    for y0 in range(2015, last + 1, 10):  # v1 API: max 10 years per request
        body = {"seriesid": ["CUUR0000SA0"], "startyear": str(y0), "endyear": str(min(y0 + 9, last))}
        resp = json.loads(http(BLS, body))
        if resp.get("status") != "REQUEST_SUCCEEDED":
            raise DataError(f"BLS: {resp.get('status')} {resp.get('message')}")
        for o in resp["Results"]["series"][0]["data"]:
            if o["period"].startswith("M") and o["period"] != "M13" and o["value"] not in ("-", ""):
                out[f"{o['year']}-{o['period'][1:]}"] = float(o["value"])
    if not out:
        raise DataError("BLS CUUR0000SA0: no data")
    return out


# ---------------------------------------------------------------- helpers
def since(series: dict[str, float]) -> dict[str, float]:
    return {k: v for k, v in sorted(series.items()) if k >= START}


def check(name: str, series: dict[str, float], lo: float, hi: float, max_age_months: int) -> None:
    if not series:
        raise DataError(f"{name}: empty after {START}")
    bad = {k: v for k, v in series.items() if not (lo <= v <= hi)}
    if bad:
        raise DataError(f"{name}: values outside [{lo}, {hi}]: {list(bad.items())[:5]}")
    last = max(series)
    y, rest = int(last[:4]), last[5:]
    m = int(rest[1:]) * 3 if rest.startswith("Q") else int(rest)
    today = date.today()
    age = (today.year - y) * 12 + today.month - m
    if age > max_age_months:
        raise DataError(f"{name}: latest observation {last} is {age} months old")


def label(period: str) -> str:
    if "-Q" in period:
        y, q = period.split("-Q")
        return f"Q{q} {y}"
    return date(int(period[:4]), int(period[5:7]), 1).strftime("%b %Y")


def xaxis(period: str) -> str:
    """Plotly x value: first day of month, or mid-quarter month for quarters."""
    if "-Q" in period:
        y, q = period.split("-Q")
        return f"{y}-{int(q) * 3 - 1:02d}-15"
    return f"{period}-01"


def trace(name: str, series: dict[str, float], decimals: int = 2) -> dict:
    keys = sorted(series)
    return {"name": name, "x": [xaxis(k) for k in keys], "period": [label(k) for k in keys],
            "y": [round(series[k], decimals) for k in keys]}


# ---------------------------------------------------------------- build
def build() -> dict:
    log = []

    def note(msg: str) -> None:
        log.append(msg)
        print(msg, flush=True)

    meta_gdp, gdp = suameca_quarterly(15271)
    meta_cpi, cpi_yoy = suameca_monthly(15270)
    meta_core, core = suameca_monthly(15390)
    meta_idx, cpi_idx = suameca_monthly(15000)
    meta_u, unemp = suameca_monthly(15312)
    note("SUAMECA: fetched series 15271, 15270, 15390, 15000, 15312")
    tpm = sdmx_monthly("DF_TPM", "IRCBRM01")
    dtf = sdmx_monthly("DF_DTF", "IRGBRM03")
    tes = sdmx_monthly("DF_TES", "TES_10Y_COP")
    trm, trm_last_day = trm_monthly_avg()
    note(f"SDMX: fetched DF_TPM, DF_DTF, DF_TES, DF_TRM (last daily TRM {trm_last_day})")
    us_cpi = bls_cpi()
    note(f"BLS: fetched CUUR0000SA0 ({min(us_cpi)} to {max(us_cpi)})")

    gdp, cpi_yoy, core, unemp = since(gdp), since(cpi_yoy), since(core), since(unemp)
    tpm, dtf, tes = since(tpm), since(dtf), since(tes)

    # Real exchange rate: RER = TRM * US CPI / CO CPI, index Jan 2015 = 100.
    months = sorted(m for m in trm if m >= START and m in us_cpi and m in cpi_idx)
    if not months or months[0] != START:
        raise DataError(f"RER: inputs do not all cover {START}")
    raw = {m: trm[m] * us_cpi[m] / cpi_idx[m] for m in months}
    rer = {m: 100 * raw[m] / raw[START] for m in months}

    check("GDP growth", gdp, -25, 25, 9)
    check("Headline inflation", cpi_yoy, -5, 40, 4)
    check("Core inflation", core, -5, 40, 4)
    check("RER", rer, 30, 300, 4)
    check("Policy rate", tpm, 0, 40, 4)
    check("DTF", dtf, 0, 40, 4)
    check("TES 10y", tes, 0, 40, 4)
    check("Unemployment", unemp, 0, 40, 4)
    note("Sanity checks passed")

    sua = lambda sid: SUAMECA_PAGE.format(sid=sid)  # noqa: E731
    banrep_sdmx = "https://suameca.banrep.gov.co/estadisticas-economicas/"
    charts = [
        {"id": "gdp", "title": "Real GDP growth", "units": "% change, year over year",
         "frequency": "Quarterly", "kind": "bar",
         "source": [["DANE, via Banco de la República (series 15271)", sua(15271)]],
         "transform": "None; published as y/y growth of real GDP (base 2015, original series, not seasonally adjusted).",
         "latest": label(max(gdp)), "traces": [trace("Real GDP growth", gdp)]},
        {"id": "cpi", "title": "Headline CPI inflation", "units": "% change, year over year",
         "frequency": "Monthly", "band": [2, 4], "band_label": "Target 3% ± 1 pp",
         "source": [["DANE, via Banco de la República (series 15270)", sua(15270)]],
         "transform": "None; published as 12-month change in the national CPI.",
         "latest": label(max(cpi_yoy)), "traces": [trace("Headline inflation", cpi_yoy)]},
        {"id": "core", "title": "Core inflation (excluding food and regulated prices)",
         "units": "% change, year over year", "frequency": "Monthly",
         "source": [["Banco de la República with DANE data (series 15390)", sua(15390)]],
         "transform": "None; published as 12-month change.",
         "latest": label(max(core)), "traces": [trace("Core inflation", core)]},
        {"id": "rer", "title": "Real exchange rate vs the US", "units": "Index, Jan 2015 = 100",
         "frequency": "Monthly", "note": "A rise = real depreciation of the Colombian peso.",
         "source": [["TRM COP/USD: Banco de la República SDMX (DF_TRM)", banrep_sdmx],
                    ["Colombia CPI: DANE via Banco de la República (series 15000)", sua(15000)],
                    ["US CPI-U, all items, NSA: BLS (CUUR0000SA0)", "https://data.bls.gov/timeseries/CUUR0000SA0"]],
         "transform": "RER = (COP per USD × US CPI) / Colombia CPI, rebased so Jan 2015 = 100. "
                      "COP per USD is the monthly average of the daily TRM (calendar days). "
                      "Current partial month excluded.",
         "latest": label(max(rer)), "traces": [trace("Real exchange rate", rer, 1)]},
        {"id": "rates", "title": "Nominal interest rates", "units": "% per year",
         "frequency": "Monthly",
         "source": [["Policy rate: Banco de la República SDMX (DF_TPM)", banrep_sdmx],
                    ["DTF 90-day deposit rate: Banco de la República SDMX (DF_DTF)", banrep_sdmx],
                    ["10-year TES zero-coupon yield, COP: Banco de la República SDMX (DF_TES, TES_10Y_COP)", banrep_sdmx]],
         "transform": "None; monthly series as published. Policy rate: end of month. "
                      "10-year TES: last trading day of the month. DTF: Banco de la República's monthly DTF "
                      "(an effective annual rate; the others are as quoted by Banco de la República).",
         "latest": label(max(max(tpm), max(dtf), max(tes))),
         "traces": [trace("Policy rate", tpm), trace("DTF (90-day deposits)", dtf),
                    trace("10-year TES yield", tes)]},
        {"id": "unemp", "title": "Unemployment rate", "units": "% of labour force",
         "frequency": "Monthly (not seasonally adjusted)",
         "source": [["DANE GEIH, via Banco de la República (series 15312)", sua(15312)]],
         "transform": "None; national total as published.",
         "latest": label(max(unemp)), "traces": [trace("Unemployment rate", unemp)]},
    ]
    refreshed = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    note(f"Build complete at {refreshed}")
    return {"refreshed": refreshed, "charts": charts, "log": log}


def write_csv(path: Path, charts: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["chart", "series", "period", "value", "units"])
        for c in charts:
            for t in c["traces"]:
                for p, y in zip(t["period"], t["y"]):
                    w.writerow([c["id"], t["name"], p, y, c["units"]])


def main() -> int:
    try:
        data = build()
    except DataError as e:
        print(f"REFRESH FAILED: {e}", file=sys.stderr)
        return 1
    # All data is fetched and checked before anything is written.
    OUT.mkdir(exist_ok=True)
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    payload = json.dumps({"refreshed": data["refreshed"], "charts": data["charts"]}, ensure_ascii=False)
    (OUT / "data.json").write_text(payload, encoding="utf-8")
    write_csv(OUT / "data.csv", data["charts"])
    (OUT / "refresh-log.txt").write_text("\n".join(data["log"]) + "\n", encoding="utf-8")
    (OUT / "index.html").write_text(template.replace("/*__DATA__*/null", payload.replace("</", "<\\/")),
                                    encoding="utf-8")
    print(f"Wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

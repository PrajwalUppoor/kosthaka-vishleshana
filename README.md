# Jyotish

A private Vedic astrology workspace. It calculates a birth chart, explains it in plain English with a source and
counter-evidence for each statement, and shows timing and marriage matching.

## Run

    .\start.ps1

If PowerShell blocks scripts, use `powershell -ExecutionPolicy Bypass -File .\start.ps1`. After changing files in
`web/src`, add `-Rebuild`. Needs Python 3 and Node 22.

## Your data

People are stored in `%LOCALAPPDATA%\Jyotish\library.db`, outside this folder. Copy that file to back it up. Set
`JYOTISH_DATA_DIR` to keep it elsewhere. The app answers only on this computer and makes no internet requests.

To import people from the written `BPHS_*Analysis.md` reports (safe to repeat), from `server/`:

    .venv\Scripts\python -m jyotish.importer <folder>

## How it is built

Each layer uses only the ones before it.

| Layer | Folder | Job |
|---|---|---|
| Calculation | `server/jyotish/calc` | Positions, twenty divisional charts, dignity, Vimsopaka strength, dashas, transits, birth-time check |
| Rules | `server/jyotish/rules` | Yogas, doshas, matching and day-transit rules, each with evidence and a source |
| Reading | `server/jyotish/reading` | Turns the results into chapters and verdicts |
| Storage | `server/jyotish/storage` | People library behind the `PeopleRepository` interface; offline town search |
| API | `server/jyotish/api` | `/api/v1`: validation and ownership only |
| Interface | `web/src` | React pages that use only the API |

**Add a yoga:** write a function in `rules/yogas.py` that takes a `Chart` and returns a list of `Finding`, then add it
to `RULES`. It appears in the reading without other changes.

**Source labels:** every statement carries one. `BPHS` verses were compared with the scans in the parent folder. `ICAS`
means the course notes. `P.V.R. Narasimha Rao` is a modern textbook, used where the scans give no method: D5, D6, D8, D11,
how houses are read in divisional charts, and most of the day-transit rules. "Traditional practice" means none of these
sources had it: Neecha Bhanga, Kuja dosha from the 2nd house, the double-transit windows and the eight matching tests.

**Limits:** shared limits (supported dates, Ashtakavarga marks, years ahead) live in `constants.py`. The pages read them
from `/api/v1/meta`.

**Places:** `storage/places.tsv.gz` holds about 70,000 towns from [GeoNames](https://www.geonames.org/), licensed
CC BY 4.0. Keep this credit if you share the app. `server/tools/build_places.py` rebuilds the list.

## Check

From `server/`: `.venv\Scripts\python -m pytest`. The chart tests compare against the written reports in the parent
folder. `tests/celebrities.py` holds 24 published celebrity horoscopes from the class notes and BPHS; the tests check
positions and exactly who has each yoga. `tests/test_grounding.py` works out positions again from the ephemeris and
checks each sentence and source. For the browser test, run the app with a throwaway `JYOTISH_DATA_DIR` holding at least
one person, then from `web/`: `node check.mjs http://127.0.0.1:8300 <screenshot folder>`.

## Deploy on Render

`render.yaml` and `Dockerfile` describe the service. In Render choose **New > Blueprint**, pick this repository and apply.
Render makes up a password: open the service, then **Environment**, and reveal `JYOTISH_PASSWORD`. The browser asks for it.
Any user name works.

- **Saved people:** the free plan erases them whenever the service sleeps (after 15 idle minutes), restarts or redeploys.
  Keeping them needs a paid plan with a disk. `render.yaml` shows the lines to change.
- **Other hosts:** set `JYOTISH_HOST` to the host name and `JYOTISH_PASSWORD` to 16 or more characters. The app will not
  start online without a password. A custom domain on Render also goes in `JYOTISH_HOST`.
- **One library:** everyone with the password sees the same people. For separate accounts, `current_owner()` in
  `api/app.py` is where sign-in goes.
- **Licence:** Swiss Ephemeris is AGPL or paid. Running the app online for others means offering its source under the AGPL
  or buying a licence from Astrodienst.
- Birth details are personal data. Ask people before you store theirs online.

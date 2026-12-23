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

The people-library tests also run on PostgreSQL when `JYOTISH_TEST_DATABASE_URL` names an empty local database. They erase
its `jyotish` schema.

## Deploy on Render with Supabase

The app runs on Render's free plan and keeps people in a free Supabase database.

1. In [Supabase](https://supabase.com/dashboard) create a project. Choose the Singapore region and a strong database
   password.
2. In Supabase, **Project Settings > Integrations > GitHub**: connect this repository, set the working directory to `.` and the
   production branch to `main`, and turn on **Deploy to production**. Supabase then runs `supabase/migrations` on each push.
3. Click **Connect**, choose **Session pooler**, copy the address, and put your password in place of `[YOUR-PASSWORD]`, exactly as it is. The
   direct address does not work on Render because it uses IPv6.
4. In Render choose **New > Blueprint**, pick this repository, paste the address as `JYOTISH_DATABASE_URL`, and apply. Never
   put that address in a file here.
5. Render makes up the app's password: open the service, then **Environment**, and reveal `JYOTISH_PASSWORD`. The browser
   asks for it. Any user name works.

- **Database:** people live in a `jyotish` schema, which Supabase's web API does not publish, with row security on.
- **Checking a deployment:** after a push, the `jyotish` schema appears in Supabase under **Table Editor**, and the migration
  under **Database > Migrations**. If not, check the GitHub integration in step 2 and push again.
- **Changing the tables:** run `npx supabase migration new <name>`, write the SQL in the new file, and push. Never edit a file
  that has been pushed. Push table changes before code that needs them, because Supabase and Render deploy separately.
- **Pauses:** Render sleeps after 15 idle minutes and wakes on the next visit. Supabase may pause a free project after about a
  week of little use. The people are kept, but you must restore the project in the Supabase dashboard within 90 days.
- **Copying the reports' people online:** from `server/`, set `JYOTISH_DATABASE_URL` in that window and run the importer above.
- **Encryption:** the link to the database is always encrypted. To also verify the server, download Supabase's certificate
  and add `?sslmode=verify-full&sslrootcert=<file>` to the address.
- **Other hosts:** set `JYOTISH_HOST` to the host name and `JYOTISH_PASSWORD` to 16 or more characters. The app will not
  start online without a password. A custom domain on Render also goes in `JYOTISH_HOST`.
- **One library:** everyone with the password sees the same people. For separate accounts, `current_owner()` in
  `api/app.py` is where sign-in goes.
- **Licence:** Swiss Ephemeris is AGPL or paid. Running the app online for others means offering its source under the AGPL
  or buying a licence from Astrodienst.
- Birth details are personal data. Ask people before you store theirs online.

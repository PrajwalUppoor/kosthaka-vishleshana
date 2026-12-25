# Jyotish

A Vedic astrology workspace. It calculates a birth chart, explains it in plain English with a source and
counter-evidence for each statement, shows life periods by age and what is ahead, and matches charts for marriage. It runs privately on one computer, or online
with an account for each person. It works on phones and can be added to the home screen.

## Run

    .\start.ps1

If PowerShell blocks scripts, use `powershell -ExecutionPolicy Bypass -File .\start.ps1`. After changing files in
`web/src`, add `-Rebuild`. Needs Python 3 and Node 22.

## Your data

People are stored in `%LOCALAPPDATA%\Jyotish\library.db`, outside this folder. Copy that file to back it up. Set
`JYOTISH_DATA_DIR` to keep it elsewhere. The app answers only on this computer and makes no internet requests.

**Without a birth time:** choose "I don't know the birth time". Only what is certain without it is shown.

**Without saving:** "Open without saving" reads a chart and keeps its details only in that browser tab.

To import people from the written `BPHS_*Analysis.md` reports (safe to repeat), from `server/`:

    .venv\Scripts\python -m jyotish.importer <folder>

## How it is built

Each layer uses only the ones before it.

| Layer | Folder | Job |
|---|---|---|
| Calculation | `server/jyotish/calc` | Positions, twenty divisional charts, dignity, Vimsopaka strength, dashas, transits, birth-time check |
| Rules | `server/jyotish/rules` | Yogas, doshas, matching and day-transit rules, each with evidence and a source |
| Reading | `server/jyotish/reading` | Turns the results into chapters and verdicts |
| Agent | `server/jyotish/agent` | Answers typed questions by rules: understands, fetches facts step by step, chooses the answer |
| Storage | `server/jyotish/storage` | People library behind the `PeopleRepository` interface; accounts; offline town search |
| API | `server/jyotish/api` | `/api/v1`: validation, sign-in and ownership only |
| Interface | `web/src` | React pages that use only the API. three.js draws the Layers page and is fetched only there |

**Add a yoga:** write a function in `rules/yogas.py` that takes a `Chart` and returns a list of `Finding`, then add it
to `RULES`. It appears in the reading without other changes.

**Layers:** for each bhava, `reading/layers.py` stacks the birth chart (position, aspect and conjunction, as the class notes
teach it), one divisional chart, and the day's transits. `BHAVA_VARGA` names the divisional chart for each bhava. `decide` turns
the three into yes, later, unclear or no. No text used here states that last rule, and the page says so.

**Ask:** a rule-based agent with no language model and no internet use. `words.py` lists what it understands. Then it loops: `next_step.json`
picks the next tool from the facts so far, the tool adds facts, and when enough is known `answer.json` picks the answer. Both files are decision tables run by
[ZEN](https://github.com/gorules/zen), GoRules' open-source engine (MIT). Rows are read from the top and the first that fits wins. They can be edited by
hand or in the [GoRules editor](https://editor.gorules.io). The rules are this app's own; the facts keep their sources. A question it does not recognise gets no guess, and
questions on death, illness, pregnancy, betting, court cases and remedies are turned away.

**Age:** `reading/stages.py` fits the words of each house to the person's age on the date (Desa-Kala-Patra, class notes). The
7th house is about playmates at 7 and marriage at 30. Only the words change, never the judgement. Place and personal
situation cannot be worked out from a chart, so the page asks the reader to weigh them.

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
two people, then from `web/`: `node check.mjs http://127.0.0.1:8300 <screenshot folder>`. Add `desktop` or `phone` to run one size. Set
`SAFARI=1` to run either browser check in Safari's engine, which lays some things out differently. For accounts, guests and phone
sizes, start the app with `JYOTISH_HOST=localhost` and `PORT=8391` as well and run
`node check-online.mjs http://localhost:8391 <screenshot folder>`.

The people-library and account tests also run on PostgreSQL when `JYOTISH_TEST_DATABASE_URL` names an empty local database. They erase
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
5. Open the site, choose **Sign in**, then **Create an account**.

- **Who can use it:** anyone with the address can read charts without saving and can make an account. Each account reaches
  only its own people. Whoever runs the Supabase project can read everything stored there.
- **Passwords:** there is no email. The recovery code shown at sign-up is the only way back into an account. It works once
  and is then replaced. Passwords and codes are stored only as hashes.
- **Limits:** 300 people per account, and a cap on wrong passwords, new accounts and calculations from one address.

- **Database:** people live in a `jyotish` schema, which Supabase's web API does not publish, with row security on.
- **Checking a deployment:** after a push, the `jyotish` schema appears in Supabase under **Table Editor**, and the migration
  under **Database > Migrations**. If not, check the GitHub integration in step 2 and push again.
- **Changing the tables:** run `npx supabase migration new <name>`, write the SQL in the new file, and push. Never edit a file
  that has been pushed. Push table changes before code that needs them, because Supabase and Render deploy separately.
- **Pauses:** Render sleeps after 15 idle minutes and wakes on the next visit. Supabase may pause a free project after about a
  week of little use. The people are kept, but you must restore the project in the Supabase dashboard within 90 days.
- **Copying the reports' people online:** make an account, then from `server/` set `JYOTISH_DATABASE_URL` in that window and
  run the importer above with your username after the folder.
- **Encryption:** the link to the database is always encrypted. To also verify the server, download Supabase's certificate
  and add `?sslmode=verify-full&sslrootcert=<file>` to the address.
- **Other hosts:** set `JYOTISH_HOST` to the host name, which also turns accounts on. The site must use HTTPS. A custom
  domain on Render also goes in `JYOTISH_HOST`.
- **Licence:** Swiss Ephemeris is AGPL or paid. Running the app online for others means offering its source under the AGPL
  or buying a licence from Astrodienst.
- Birth details are personal data. Ask people before you store theirs online.

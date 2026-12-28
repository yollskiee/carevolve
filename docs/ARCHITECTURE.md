# Carevolve architecture

## Run it locally

```
cp .env.example .env      # set two passwords
docker compose up --build
open http://localhost:8501
```

`docker compose down` stops it; add `-v` to delete the database too (the next start reloads it from the files).

## Three tiers

```
Browser                 presentation     what the student sees
  |  http://localhost:8501
app  (Streamlit)        application      app/ screens -> services -> domain
  |  read-only user
db   (PostgreSQL 19)    data             published job-ad results

seed (runs once, then exits): creates the tables and loads data/ into db
```

This is the Laravel MVC idea without forcing its folders onto Streamlit:

| Laravel | Here |
|---|---|
| Blade views | `app/screens`, `app/components` |
| Controllers | `app/state`, `carevolve/services` |
| Models and business rules | `carevolve/domain` |
| Eloquent, repositories | `carevolve/data` |
| Migrations, seeders | `db/migrations`, `carevolve/data/seed.py` |

`domain` imports nothing from `data`, `services` or the screens.

## What is deliberately not included

| Part | Why not | Add it when |
|---|---|---|
| Redis or Valkey | One user; data loads once into memory and results take milliseconds. A shared cache of student input would break the privacy promise. | Several app copies need to share state |
| Separate API (FastAPI) | The only client is this web app | A mobile app or another system needs the results |
| Login, user tables | Nothing about the student is stored | Students need saved history. Malaysia's PDPA then applies |
| Reverse proxy, TLS | Published to 127.0.0.1 only | It is ever reachable from another computer |

## Data: what is where

| Kind | Stored in | Read by |
|---|---|---|
| Job-ad matrix, market trends, forecasts, careers, related skills | PostgreSQL | app |
| Non-IT occupation profiles | PostgreSQL | app |
| Test results quoted on screens | PostgreSQL (`document`) | app |
| Trained models (XGBoost JSON, TF-IDF joblib) | files in the app image | app |
| Skills, resume, learning plan | browser session memory | nobody else |

`CAREVOLVE_DATA_SOURCE=files` (default) reads the data files, so notebooks and tests need no database.
`db` reads PostgreSQL. A database error stops the app; it never falls back to files silently.
`sh tests/db_tests.sh` checks that both sources return identical tables.

Figures that no saved file held (for example "28% for popular skills") are in `data/reference/published_figures.json`.
They were typed once from the notebooks. A test checks each one still appears in its notebook's saved output.

## Where the data comes from

| Source | What | Updates |
|---|---|---|
| [ADEM, data.public.lu](https://data.public.lu/en/datasets/skills-required-in-adem-job-vacancies/) | Skills asked for in Luxembourg job ads, 2015 onward, CC0 | quarterly |
| [ESCO](https://esco.ec.europa.eu) | Skill and occupation names | occasional releases |
| ROME (France Travail) | ADEM's occupation codes | occasional |
| MASCO 2020 / ISCO-08 | Malaysian job group names | rare |
| [DOSM Job Market Insights](https://www.dosm.gov.my/portal-main/release-archive/big-data-analytics-job-market-insights-q32026) | Malaysian online job ads, context only | quarterly |

Today the flow is manual: download CSVs to `../Article/`, run notebooks 03 to 08, commit the outputs, then the seed
job publishes them. The raw CSVs are not in the repository.

## Handling yearly change

```
python -m carevolve.pipeline.refresh check               # quarterly: download, verify, validate, report
python -m carevolve.pipeline.refresh gate <new models>   # after retraining: may they replace the current ones?
```

| Step | State | Rule that stops a bad update |
|---|---|---|
| Download to `data/refresh/` | built | Publisher's host over HTTPS only; size and checksum must match |
| Validate | built | Required columns, no missing month, no sudden drop in ads |
| Change report (`reports/refresh.md`) | built | A person reads which skills are new, rising or falling |
| Retrain | manual | Notebooks 04 to 08; their study window and test years are fixed research choices |
| Gate | built | Top-3 accuracy and macro F1 may not fall by more than 0.01 |
| Publish | manual | Commit the outputs, then `docker compose up --build` loads them in one transaction and rebuilds the app with its models |
| Roll back | manual | Check out the previous data commit and run `docker compose up --build` |

**Keep the original CSVs in `../Article/`.** The publisher revises its history. A download made on 26 December 2026
did not reproduce the research tables (423,968 rows against 423,204; 26,851 IT ads against 26,817), and notebook 04
stopped on a skill missing from the ESCO file. A real refresh therefore needs the ESCO file extended and the dates in
the notebooks moved forward. That is why retraining is not automated.

## Can it see the next hot role?

Only partly.

- It **can** show skills and existing careers rising or falling. From 2015-17 to 2024-26, the share of IT ads asking
  for cyber security went from 0.9% to 10.0%, information security policies 1.9% to 10.9%, DevOps 1.2% to 11.0%,
  machine learning 1.5% to 7.3%.
- The **IT Security, Risk & Audit Specialist** career stayed flat at about 8% of ads (2027 projection 7.9%,
  range 6.4 to 9.4). Security is spreading into other jobs more than it is creating more security-titled jobs.
- It **cannot** discover a role it has never seen (such as forward deployed engineer): the 7 roles and 17 careers are
  fixed at training time.
- It **cannot** say which jobs pay more: the data has no salaries.
- It **cannot** foresee a shock. A forecast continues the past. The argument that AI raises security risk is
  reasonable, but the app cannot prove it, and should not show it as a prediction.

Options for new roles, cheapest first:

1. A yearly human review of fast-rising skill groups and of careers that no longer fit their ads.
2. Re-cluster each year and report new clusters for a person to name.
3. A second source with job titles and salaries for Malaysia. Check its licence first; scraping job sites usually
   breaks their terms.

## Security

| Threat | Control now |
|---|---|
| Harmful resume upload | Read in memory, size and type limits, never saved. pypdf 7.4.2, no known flaw at upgrade time (26 Dec 2026) |
| App changes data | Its database user can only read |
| Database reached from outside | No published port; internal network |
| Secrets in git | `.env` is ignored; `.env.example` holds no real value |
| Container takeover | Non-root, read-only file system, no Linux capabilities |
| Malicious model file | joblib files run code when loaded: load only your own |

`sh tests/scan.sh` (also in CI) checks packages, both app images, the Dockerfile, code and secrets. It fails on a new
high or critical flaw, code finding or secret; medium and low flaws do not fail it.
Two things are accepted. Flaws with no fixed release are not reported: `lightgbm` (high; notebooks only) and system
packages in the base image. The scan fails once a fix for a high or critical one exists. `pillow` has a medium flaw
(the affected function is not used) that the scan does not gate. Five placeholder and test passwords are listed by fingerprint in `.betterleaksignore`. Keep the app on
this computer.

Known gaps: the database container itself is not hardened beyond the image defaults, image tags are pinned by digest
but not rebuilt on a schedule, and there is no audit log because there are no users.

## Failure, recovery, operations

| Event | What happens |
|---|---|
| Database down at start | The app waits for the seed job, which waits for a healthy database |
| Database down later | What is already loaded keeps working. A screen that needs a new read says the database cannot be reached and offers "Try again"; details go to the log |
| New data published while running | The app notices within a minute and reloads. If the data needs other model files, it keeps what it has and logs that it must be rebuilt |
| Seed fails | One transaction: the old data stays |
| Data lost | `docker compose down -v && docker compose up` rebuilds it from the files. No backup needed |

Logs: `docker compose logs`. Health: `docker compose ps`. Metrics, tracing and alerts are left out: there is one
local user and nobody on call.

Cost: nothing beyond this computer.

## Next steps

1. Make the notebooks write the published figures themselves.
2. Agree clearer names for the careers before changing them (see [UI_REVIEW.md](UI_REVIEW.md)).
3. Test with a few students.

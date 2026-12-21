# Carevolve - Intelligent Career Forecasting and Skill Gap Prediction

Final year project (UiTM). Data: ADEM "Skills required in ADEM job vacancies" (data.public.lu, CC0 1.0).

## Folder layout

```
Article/                 <- the six luxembourg_skills_*.csv files (next to this folder)
carevolve/
  notebooks/             one notebook per phase (03_eda.ipynb, ...)
  src/                   reusable code (config, loading, cleaning, models)
  data/processed/        cleaned tables created by the notebooks
  reports/figures/       charts for the thesis
  reports/tables/        result tables for the thesis
  models/                saved models
  app/                   prototype (Phase 9)
```

If your CSVs are somewhere else, change `RAW_DIR` in `src/config.py`.

## Set up in VS Code (one time)

1. Install **Python 3.12** (3.9 to 3.11 should also work; 3.9.6 and 3.12.16 were tested) from python.org (Windows: tick "Add python.exe to PATH").
   Not 3.13 or newer, and not 3.9.7: some of the pinned packages have no installer for them.
   The final results were made with Python 3.12.16 (installed with `uv python install 3.12`) and give the same
   numbers on Python 3.9.6 (the one macOS includes as `/usr/bin/python3`).
2. Install **VS Code**, then open the `carevolve` folder: *File > Open Folder...*
3. Accept the pop-up to install the recommended extensions (Python, Pylance, Jupyter, Rainbow CSV).
4. Open a terminal in VS Code (*Terminal > New Terminal*) and create the environment:

   Windows (PowerShell):
   ```
   py -3.12 -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
   macOS / Linux (if you installed Python with uv, use `$(uv python find 3.12)` in place of `python3.12`):
   ```
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
   If PowerShell blocks activation, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

   `requirements.txt` pins the exact package versions used for the final results (Phase 10). Keep them, so that the
   notebooks give the same numbers as `reports/`.

5. Press `Ctrl+Shift+P` > **Python: Select Interpreter** > choose `.venv`.

## Run a phase

Open a notebook in `notebooks/` (for example `03_eda.ipynb`), click **Select Kernel** (top right) > `.venv`,
then **Run All**. Charts and tables are saved to `reports/`. Keep the computer awake during long runs: on an idle Mac,
notebooks 07 and 08 ran many times slower.

| Phase | Notebook | Run time |
| --- | --- | --- |
| 3 Data understanding | `03_eda.ipynb` | about 1 min |
| 4 Data preparation and skill taxonomy | `04_data_preparation.ipynb` | under 1 min (complete); first run downloads ESCO data, about 10 min |
| 5 Job market trend analysis (RO1) | `05_trends.ipynb` | about 1 min (complete); summary in `reports/05_RO1_summary.md` |
| 6 Forecasting skill and role demand (RO2) | `06_forecasting.ipynb` | about 4 min (complete); summary in `reports/06_RO2_summary.md` |
| 7 Role model and career specialisations (RO3, RO2) | `07_role_model.ipynb` | about 13 min (complete); summary in `reports/07_RO3_summary.md` |
| 8 Recommender, skill gaps, synthetic student test (RO2, RO3) | `08_recommender.ipynb` | about 2 min; summary in `reports/08_RO2_RO3_summary.md` |

## Run the app (Phase 9 prototype)

From the project folder, in a terminal:
```
python -m streamlit run app/Home.py
```
It opens in the browser at http://localhost:8501 and runs on this computer only (settings in `.streamlit/config.toml`).
Stop it with `Ctrl+C`. If `python` is not found (the environment is not active in that terminal), use the environment's
Python directly: `.venv/bin/python -m streamlit run app/Home.py` (Windows: `.venv\Scripts\python -m streamlit run app/Home.py`).
Tip: `http://localhost:8501/?example=data` opens the app with an example student (also `cs`, `network`, `is`, `web`, `security`).
On *My skills* a student can also import skills from a resume (a text-based PDF or a Word .docx file, or pasted text): the app suggests the skills it finds (`src/resume.py`, local rules, no AI service), the student ticks the ones to add, and nothing is saved. Fictional sample resumes for trying it are in `tests/fixtures/resumes/`.

Tests for the app: `python -m unittest discover -s tests -v`

Phase 9 evaluation (functional tests with simulated student profiles, no human participants):
- `python tests/test_simulated_profiles.py` writes the test-case tables `reports/tables/09_*.csv` (about 80 s)
- `python tests/screenshots.py` makes the 20 thesis screenshots in `reports/app_screenshots/final/` (needs Google Chrome, and pypdf from `requirements.txt`: two pictures upload a sample resume)
- `python tests/manual_checklist.py` writes the manual test checklist `docs/manual_test_checklist.docx`
- `python tests/phase9_summary.py` writes the Phase 9 summary `reports/09_RO3_summary.md`

Study window, time split and other fixed settings are in `src/config.py`.

`data/external/esco_skills_it.csv` holds ESCO's classification of every skill (downloaded once from the
ESCO API by `src/esco.py`). Keep this file: without it, notebook 04 downloads it again.
DOSM files for the Malaysia comparison (notebook 05, Step 6) are in `data/external/dosm/`, with their sources in `SOURCES.md`.
ESCO is © European Union, free to reuse with acknowledgement (Commission Decision 2011/833/EU).

The full plan for Phases 4-10 is in [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).

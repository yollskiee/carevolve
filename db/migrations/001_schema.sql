-- Carevolve data tier. Everything the screens show is read from these tables.
-- row_no keeps the order of the source files: the engine's ties are broken by order, so it must not change.

CREATE TABLE dataset_version (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    loaded_at    timestamptz NOT NULL DEFAULT now(),
    period_start date NOT NULL,
    period_end   date NOT NULL,
    vacancies    integer NOT NULL,
    checksum     text NOT NULL          -- SHA-256 of the source files, so an unchanged load is skipped
);

CREATE TABLE role_vacancy (
    row_no integer PRIMARY KEY, vac_key text NOT NULL, date timestamp NOT NULL, year integer NOT NULL,
    split text NOT NULL CHECK (split IN ('train', 'valid', 'test')), occupation_code text NOT NULL,
    role text NOT NULL, row_index integer NOT NULL UNIQUE, y integer NOT NULL
);
CREATE TABLE skill_feature (
    row_no integer PRIMARY KEY, col integer NOT NULL UNIQUE, skill text NOT NULL UNIQUE, label text NOT NULL UNIQUE,
    skill_type text NOT NULL, skill_group text NOT NULL, forecast_freq text
);
CREATE TABLE vacancy_skill (
    row_index integer NOT NULL REFERENCES role_vacancy (row_index),
    col integer NOT NULL REFERENCES skill_feature (col),
    PRIMARY KEY (row_index, col)
);
CREATE TABLE ad_specialisation (
    row_no integer PRIMARY KEY, vac_key text NOT NULL, specialisation integer NOT NULL, specialisation_name text
);
CREATE TABLE skill_role_push (
    row_no integer PRIMARY KEY, role text NOT NULL, col integer NOT NULL REFERENCES skill_feature (col),
    push_when_present double precision           -- empty: the model never used the skill for this role
);
CREATE TABLE market_skill (
    row_no integer PRIMARY KEY, skill text NOT NULL UNIQUE, label text, skill_type text, skill_group text,
    show_to_students boolean, recent_share_pct double precision, share_2015_17_pct double precision,
    trend_in_mentions text, trend_in_ads text, trend_slope_mentions double precision, long_run_trend text,
    outlook_2027_pct double precision, range_low_pct double precision, range_high_pct double precision,
    outlook_2027 text, momentum text, momentum_source text, category text
);
CREATE TABLE related_skill (
    row_no integer PRIMARY KEY, skill text NOT NULL, rank integer NOT NULL, related text NOT NULL,
    npmi double precision, co_ads integer, related_label text, skill_label text
);
CREATE INDEX related_skill_skill ON related_skill (skill);
CREATE TABLE specialisation (
    row_no integer PRIMARY KEY, role text NOT NULL, group_no integer NOT NULL, specialisation text NOT NULL UNIQUE,
    what_sets_it_apart text, training_ads integer, closest_esco_occupation text, isco text, esco_score double precision,
    match text, bootstrap_jaccard double precision, esco_uri text
);
CREATE TABLE specialisation_outlook (
    row_no integer PRIMARY KEY, specialisation text NOT NULL UNIQUE, role text NOT NULL, freq text,
    share_2025_pct double precision, share_2026_jan_jul_pct double precision, outlook_2027_pct double precision,
    range_low_pct double precision, range_high_pct double precision, direction_vs_2025 text, trend_2015_2025 text,
    method text
);
CREATE TABLE specialisation_demand (
    row_no integer PRIMARY KEY, specialisation text NOT NULL, period timestamp NOT NULL, ads integer NOT NULL,
    total integer NOT NULL
);
CREATE TABLE skill_month (
    row_no integer PRIMARY KEY, skill text NOT NULL, date timestamp NOT NULL, share double precision
);
CREATE TABLE forecast_series (
    row_no integer PRIMARY KEY, name text NOT NULL, kind text NOT NULL, year integer NOT NULL, y double precision
);
CREATE TABLE other_occupation (
    row_no integer PRIMARY KEY, rome_code text NOT NULL UNIQUE, attributes jsonb NOT NULL
);
CREATE TABLE other_occupation_skill (
    rome_code text NOT NULL REFERENCES other_occupation (rome_code), col integer NOT NULL,
    share_pct double precision NOT NULL, PRIMARY KEY (rome_code, col)
);
CREATE TABLE skill_idf (col integer PRIMARY KEY, idf double precision NOT NULL);

-- Small documents that are read whole: test results, model settings, ISCO titles.
CREATE TABLE document (name text PRIMARY KEY, body jsonb NOT NULL);

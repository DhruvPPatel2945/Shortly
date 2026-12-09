-- Shortly schema (PostgreSQL / Neon)
CREATE TABLE IF NOT EXISTS urls (
    id          BIGSERIAL PRIMARY KEY,
    short_code  TEXT        NOT NULL UNIQUE,
    long_url    TEXT        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS clicks (
    id          BIGSERIAL PRIMARY KEY,
    url_id      BIGINT      NOT NULL REFERENCES urls(id) ON DELETE CASCADE,
    referrer    TEXT,
    clicked_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_urls_short_code    ON urls (short_code);
CREATE INDEX IF NOT EXISTS idx_clicks_url_id      ON clicks (url_id);
CREATE INDEX IF NOT EXISTS idx_clicks_clicked_at  ON clicks (clicked_at);

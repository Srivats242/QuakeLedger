CREATE TABLE IF NOT EXISTS events (
 id text PRIMARY KEY, place text NOT NULL, mag double precision NOT NULL,
 lon double precision CHECK(lon BETWEEN -180 AND 180),
 lat double precision CHECK(lat BETWEEN -90 AND 90),
 depth double precision NOT NULL, occurred bigint NOT NULL, revision bigint NOT NULL
);
CREATE INDEX IF NOT EXISTS event_time ON events(occurred DESC);
CREATE TABLE IF NOT EXISTS loads (
 loaded timestamptz NOT NULL, generated bigint NOT NULL, accepted integer NOT NULL,
 rejected integer NOT NULL, changed integer NOT NULL
);
CREATE OR REPLACE VIEW daily_activity AS
 SELECT (to_timestamp(occurred/1000.0) AT TIME ZONE 'UTC')::date AS day,
 count(*) AS observations, max(mag) AS peak, avg(depth) AS mean_depth
 FROM events GROUP BY 1;

-- Use after the first successful ingestion.
SELECT day, observations, peak, round(mean_depth::numeric, 2) AS depth_km
FROM daily_activity ORDER BY day DESC LIMIT 7;

SELECT loaded, accepted, rejected, changed, accepted - changed AS unchanged
FROM loads ORDER BY loaded DESC LIMIT 10;

SELECT id, place, mag, to_timestamp(occurred / 1000.0) AS event_time
FROM events ORDER BY mag DESC, occurred DESC LIMIT 10;

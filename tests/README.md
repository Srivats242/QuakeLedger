# Regression corpus

Each JSONL row is an independently executable case. The initial history was assembled by script to meet a requested 200-commit structure, including a separate commit for each of 180 generated cases. This is one development batch.

The first 180 USGS feed observations preserve their original point geometry and selected properties. The expected array follows the column order in schema.sql. Use a disposable TEST_DATABASE_URL for the revision test.

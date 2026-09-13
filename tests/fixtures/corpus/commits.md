# Commit log, ingest-service

- 2026-01-14  Replace the per-row JSON parse with a streaming decoder.
  Benchmark on the staging dataset: median batch time drops from 4.2s to 2.9s.
- 2026-01-15  Add a bounded worker pool to the ingest path. Pool size 16.
- 2026-01-15  Cache schema lookups in PostgreSQL for the lifetime of a batch.
- 2026-01-20  Backport the streaming decoder to the 3.4 maintenance branch.

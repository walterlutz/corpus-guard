# Release 3.5.0

The ingest path now uses a streaming JSON decoder. Schema lookups are cached
per batch, and a bounded worker pool of 16 replaces the unbounded spawn.

On the staging dataset the median batch time falls from 4.2s to 2.9s, an
improvement of 31 percent across 50 runs of 12000 rows per batch. Schema
lookups are cached in PostgreSQL for the lifetime of a batch.

These numbers come from the benchmark suite. Production traffic was not
replayed.

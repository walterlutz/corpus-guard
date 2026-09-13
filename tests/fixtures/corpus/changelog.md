# Changelog

## 3.5.0 (2026-01-20)

The ingest path now uses a streaming JSON decoder instead of parsing each row
into memory. Schema lookups are cached per batch. A bounded worker pool
replaces the unbounded goroutine spawn.

Measured improvement on the staging dataset is 31 percent off the median batch
time. Throughput numbers come from the benchmark suite, not from production.

## 3.4.2 (2026-01-08)

Fix a deadlock in the retry path.

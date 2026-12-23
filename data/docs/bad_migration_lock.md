# Runbook: Database Migration Lock Contention

## Симптомы
- После старта деплоя зависли все запросы к таблице `incidents` или `orders`.
- В `pg_stat_activity` видны запросы в состоянии `waiting` / `AccessExclusiveLock`.

## Частые причины
1. Миграция Alembic запустила `ALTER TABLE ... ADD COLUMN ... DEFAULT ...` или `CREATE INDEX` без `CONCURRENTLY` на большой таблице.
2. Долгий `SELECT` держит таблицу, миграция ждёт `AccessExclusiveLock`, а за ней встают в очередь все новые запросы.

## План действий
1. Найти PID зависшей миграции в `pg_stat_activity` и отменить её (`SELECT pg_cancel_backend(pid)`), чтобы разблокировать прод.
2. Переписать миграцию с использованием `lock_timeout` и `CREATE INDEX CONCURRENTLY` (вне транзакции).

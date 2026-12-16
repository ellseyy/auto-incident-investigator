# Runbook: Redis Out of Memory / Key Eviction

## Симптомы
- Ошибки `OOM command not allowed when used memory > 'maxmemory'`.
- Перестаёт работать дедупликация или кэширование.

## План действий
1. Проверить ключи без TTL (`SET` без `EX`).
2. Проверить политику `maxmemory-policy` (для кэша и дедупликации рекомендуется `allkeys-lru` или `volatile-ttl`).
3. Очистить устаревшие тестовые/временные ключи и увеличить лимит памяти.
# Runbook: TLS / SSL Certificate Expired

## Симптомы
- Клиенты и интеграции падают с ошибками `SSL: CERTIFICATE_VERIFY_FAILED` или `ERR_CERT_DATE_INVALID`.
- Входящий трафик резко упал до нуля, хотя сам бэкенд здоров.

## Частые причины
1. Не сработало автообновление сертификата (`cert-manager` / Let's Encrypt).
2. Закрыт порт 80/443 для HTTP-01 challenge или истёк токен DNS-провайдера.

## План действий
1. Проверить дату окончания сертификата: `openssl s_client -connect domain:443`.
2. Посмотреть логи `cert-manager` на наличие ошибок ACME challenge.
3. Принудительно перевыпустить сертификат или загрузить резервный сертификат в Ingress / Load Balancer.

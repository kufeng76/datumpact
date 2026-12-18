SELECT COUNT(*) AS order_count
FROM orders
WHERE order_date = '2026-12-16'
  AND store_id = 'S001'
  AND status = 'PAID'

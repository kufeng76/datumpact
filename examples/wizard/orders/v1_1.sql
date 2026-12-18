SELECT COUNT(*) AS order_count
FROM orders
WHERE order_date = :order_date
  AND store_id = :store_id
  AND status = 'PAID'
  AND refunded = 0

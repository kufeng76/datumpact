SELECT COUNT(*) AS receipt_count FROM receipts
WHERE received_on = :biz_day AND warehouse = :site
  AND phase = 'OK'

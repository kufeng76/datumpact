SELECT COUNT(*) AS vehicle_count
FROM vehicle_pass
WHERE station_id = :station_id AND pass_date = :pass_date

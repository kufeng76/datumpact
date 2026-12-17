-- Synthetic events. Deliberate duplicate and incomplete partitions for regression tests.
CREATE TABLE vehicle_pass(pass_date DATE, station_id TEXT, event_id TEXT);
CREATE TABLE station_manifest(pass_date DATE, station_id TEXT, publication TEXT, total INTEGER);
INSERT INTO vehicle_pass VALUES
 ('2026-12-16','S001','A'), ('2026-12-16','S001','B'), ('2026-12-16','S001','C'),
 ('2026-12-15','S001','OLD'), ('2026-12-16','S003','D'),
 ('2026-12-16','S004','E'), ('2026-12-16','S004','E'),
 ('2026-12-16','S006','F'), ('2026-12-16','S009','G');
INSERT INTO station_manifest VALUES
 ('2026-12-16','S001','PUBLISHED',3), ('2026-12-16','S002','PUBLISHED',0),
 ('2026-12-16','S003','PUBLISHED',2), ('2026-12-16','S004','PUBLISHED',2),
 ('2026-12-16','S006','LOADING',1), ('2026-12-16','S007','PUBLISHED',0),
 ('2026-12-16','S007','PUBLISHED',0), ('2026-12-16','S009','PUBLISHED',1);

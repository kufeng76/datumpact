-- 测试库刻意不加唯一约束，以模拟异常导入。
CREATE TABLE project_daily(snapshot_date DATE, dept_id TEXT, project_id TEXT, status TEXT, planned_end_date DATE);
CREATE TABLE batch(snapshot_date DATE, dept_id TEXT, state TEXT, expected_rows INTEGER);
INSERT INTO project_daily VALUES
 ('2026-12-16','D01','A','ACTIVE','2026-12-15'),
 ('2026-12-16','D01','B','ACTIVE','2026-12-10'),
 ('2026-12-16','D01','C','DONE','2026-12-10'),
 ('2026-12-16','D01','D','ACTIVE','2026-12-16'),
 ('2026-12-16','D01','E','PAUSED','2026-12-10'),
 ('2026-12-15','D01','F','ACTIVE','2026-12-10'),
 ('2026-12-16','D02','G','ACTIVE','2026-12-20'),
 ('2026-12-16','D03','H','ACTIVE','2026-12-10'),
 ('2026-12-16','D05','I','ACTIVE',NULL),
 ('2026-12-16','D08','J','ACTIVE','2026-12-10'),
 ('2026-12-16','D08','J','ACTIVE','2026-12-10');
INSERT INTO batch VALUES
 ('2026-12-16','D01','READY',5),
 ('2026-12-16','D02','READY',1),
 ('2026-12-16','D03','READY',2),
 ('2026-12-16','D05','READY',1),
 ('2026-12-16','D06','READY',0),
 ('2026-12-16','D07','LOADING',0),
 ('2026-12-16','D08','READY',2);

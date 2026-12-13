-- Chapter 14.14 bitemporal audit of commercial plan versions
CREATE TABLE plan_versions (
  version TEXT PRIMARY KEY,
  desk TEXT NOT NULL,
  status TEXT NOT NULL,
  approved_at TEXT,
  service_received_at TEXT NOT NULL,
  total_counters INTEGER NOT NULL
);

INSERT INTO plan_versions VALUES
  ('V1', 'P22', 'approved', '2030-12-17T15:00Z', '2030-12-17T15:10Z', 6),
  ('V2', 'P22', 'approved', '2030-12-17T16:00Z', '2030-12-18T12:05Z', 4),
  ('S14', 'P22', 'approved', '2031-01-05T09:00Z', '2031-01-05T10:00Z', 4),
  ('RETRO', 'P22', 'unauthorised', NULL, '2031-04-02T11:00Z', 4);

-- Leaky query: selects latest received version without checking lock or authority
CREATE VIEW v_leaky_latest AS
SELECT version, status, total_counters
FROM plan_versions
WHERE desk = 'P22'
ORDER BY service_received_at DESC
LIMIT 1;

-- Point-in-time query: requires approval and service receipt at or before lock 2030-12-18T12:00Z
CREATE VIEW v_eligible_at_lock AS
SELECT version, status, total_counters
FROM plan_versions
WHERE desk = 'P22'
  AND status = 'approved'
  AND approved_at IS NOT NULL
  AND approved_at <= '2030-12-18T12:00Z'
  AND service_received_at <= '2030-12-18T12:00Z'
ORDER BY approved_at DESC
LIMIT 1;

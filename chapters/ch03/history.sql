-- One offline study per database. Only validated F01 / D-ALL / April.
CREATE TABLE clocks(
 actual_release TEXT PRIMARY KEY NOT NULL REFERENCES releases,
 desk TEXT NOT NULL CHECK(desk='BRIEF'),
 issued TEXT NOT NULL UNIQUE, received TEXT NOT NULL, granted TEXT NOT NULL,
 usable TEXT GENERATED ALWAYS AS (max(issued,received,granted)) STORED,
 CHECK(issued<=received)
) STRICT;
CREATE TABLE amounts(
 actual_release TEXT PRIMARY KEY NOT NULL REFERENCES releases,
 earned INTEGER NOT NULL, cost INTEGER NOT NULL
) STRICT;
CREATE VIEW events AS
 SELECT actual_release,desk,issued,usable,status,target_start,target_end,cohort_id,
        earned,cost,earned-cost AS nii
 FROM releases JOIN clocks USING(actual_release) JOIN amounts USING(actual_release);
CREATE VIEW changes AS
 WITH cuts AS (SELECT DISTINCT usable AS moment FROM events),
 choices AS (
 SELECT moment,
 (SELECT max(issued) FROM events WHERE usable<=moment) AS bulletin,
 (SELECT max(issued) FROM events WHERE usable<=moment AND status IN ('certified','restated')) AS retrospective,
 (SELECT min(issued) FROM events WHERE status='preliminary') AS flash,
 (SELECT min(issued) FROM events WHERE status='certified') AS historical
 FROM cuts),
 expanded AS (
 SELECT 'bulletin' AS purpose,moment,bulletin AS stamp FROM choices
 UNION ALL SELECT 'flash',moment,flash FROM choices
 UNION ALL SELECT 'historical',moment,historical FROM choices
 UNION ALL SELECT 'retrospective',moment,retrospective FROM choices)
 SELECT purpose,actual_release,min(moment) AS begins
 FROM expanded JOIN events ON stamp=issued AND usable<=moment
 GROUP BY purpose,actual_release;
-- No re-entry under AH1. Suppress events that do not change a winner.
CREATE TABLE tenure AS
 SELECT purpose,begins,lead(begins) OVER(PARTITION BY purpose ORDER BY begins) AS ends,events.*
 FROM changes JOIN events USING(actual_release);
CREATE UNIQUE INDEX starts ON tenure(purpose,begins);

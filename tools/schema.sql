-- Basis domain for one PC. Timestamps in UTC, day in Asia/Jakarta.
PRAGMA foreign_keys=ON;
PRAGMA journal_mode=WAL;
PRAGMA busy_timeout=5000;
PRAGMA synchronous=FULL;
CREATE TABLE IF NOT EXISTS employee(
 id INTEGER PRIMARY KEY, nik TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK(length(trim(nik))>0),
 name TEXT NOT NULL, position TEXT NOT NULL, operator TEXT NOT NULL,
 division TEXT, print_name TEXT, revision INTEGER NOT NULL DEFAULT 1,
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS attendance(
 id INTEGER PRIMARY KEY, employee_id INTEGER NOT NULL REFERENCES employee(id),
 day TEXT NOT NULL, queue_no INTEGER NOT NULL CHECK(queue_no>0),
 arrived_utc TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'waiting'
 CHECK(state IN ('waiting','called','shooting','review','done','retake','skipped')),
 UNIQUE(day,queue_no), UNIQUE(day,employee_id));
CREATE TABLE IF NOT EXISTS session(
 id TEXT PRIMARY KEY NOT NULL, attendance_id INTEGER NOT NULL REFERENCES attendance(id),
 state TEXT NOT NULL CHECK(state IN ('active','draining','review','approved','cancelled','interrupted')),
 opened_utc TEXT NOT NULL, closed_utc TEXT, revision INTEGER NOT NULL DEFAULT 1);
CREATE UNIQUE INDEX IF NOT EXISTS single_camera ON session((1))
 WHERE state IN ('active','draining','review');
CREATE TABLE IF NOT EXISTS capture(
 id TEXT PRIMARY KEY NOT NULL, observed_session TEXT REFERENCES session(id),
 session_id TEXT REFERENCES session(id), seen_utc TEXT NOT NULL,
 source_key TEXT NOT NULL UNIQUE, sha256 TEXT, original_rel TEXT UNIQUE,
 state TEXT NOT NULL CHECK(state IN ('pending','candidate','quarantine','confirmed','rejected')),
 reason TEXT, UNIQUE(id, session_id),
 CHECK(state NOT IN ('candidate','confirmed') OR
   (session_id IS NOT NULL AND sha256 IS NOT NULL AND original_rel IS NOT NULL)));
CREATE INDEX IF NOT EXISTS capture_hash ON capture(sha256);
CREATE TABLE IF NOT EXISTS approval(
 id TEXT PRIMARY KEY NOT NULL, session_id TEXT NOT NULL UNIQUE REFERENCES session(id),
 capture_id TEXT NOT NULL, identity_json TEXT NOT NULL, crops_json TEXT NOT NULL,
 template_hash TEXT NOT NULL, approved_utc TEXT NOT NULL, revoked_utc TEXT,
 FOREIGN KEY(capture_id,session_id) REFERENCES capture(id,session_id));
CREATE TRIGGER IF NOT EXISTS must_confirm BEFORE INSERT ON approval
 WHEN NOT EXISTS(SELECT 1 FROM capture c JOIN session s ON c.session_id=s.id
 WHERE c.id=NEW.capture_id AND s.id=NEW.session_id AND c.state='confirmed' AND s.state='review')
 BEGIN SELECT RAISE(ABORT,'review and confirmed photo required'); END;
CREATE TABLE IF NOT EXISTS job(
 id TEXT PRIMARY KEY NOT NULL, approval_id TEXT NOT NULL REFERENCES approval(id),
 input_hash TEXT NOT NULL, kind TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('queued','working','ready','failed','superseded')),
 path_rel TEXT, file_sha256 TEXT, error_code TEXT, UNIQUE(approval_id,input_hash,kind));
CREATE TABLE IF NOT EXISTS event_log(
 seq INTEGER PRIMARY KEY, at_utc TEXT NOT NULL, entity TEXT NOT NULL,
 entity_id TEXT NOT NULL, event TEXT NOT NULL, detail TEXT);

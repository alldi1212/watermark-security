PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin', 'super_admin')),
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login TEXT
);

CREATE TABLE IF NOT EXISTS watermark_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    original_filename TEXT NOT NULL,
    output_filename TEXT NOT NULL UNIQUE,
    watermark_type TEXT NOT NULL CHECK(watermark_type IN ('text', 'logo', 'text+logo')),
    watermark_text TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    file_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    description TEXT NOT NULL,
    ip_address TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS system_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    setting_key TEXT NOT NULL UNIQUE,
    setting_value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL COLLATE NOCASE,
    success INTEGER NOT NULL CHECK(success IN (0, 1)),
    attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subject TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open', 'under_review', 'resolved', 'rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    handled_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    handled_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_history_user_created ON watermark_history(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_attempt_user_time ON login_attempts(username, attempted_at DESC);
CREATE INDEX IF NOT EXISTS idx_reports_status_created ON user_reports(status, created_at DESC);

CREATE TRIGGER IF NOT EXISTS protect_last_super_admin_delete
BEFORE DELETE ON users
WHEN OLD.role = 'super_admin' AND (SELECT COUNT(*) FROM users WHERE role = 'super_admin') <= 1
BEGIN
    SELECT RAISE(ABORT, 'The last super admin cannot be deleted');
END;

CREATE TRIGGER IF NOT EXISTS protect_last_super_admin_demotion
BEFORE UPDATE OF role ON users
WHEN OLD.role = 'super_admin' AND NEW.role != 'super_admin'
 AND (SELECT COUNT(*) FROM users WHERE role = 'super_admin') <= 1
BEGIN
    SELECT RAISE(ABORT, 'The last super admin cannot be demoted');
END;

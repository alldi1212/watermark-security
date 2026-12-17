from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from database import db
from modules import history as history_module
from modules.auth import authenticate, register_user
from modules.history import owned_file, save_result
from modules.permissions import change_role, create_admin, delete_user, set_user_status
from modules.setup_admin import bootstrap_super_admin_from_mapping, create_first_super_admin, has_super_admin
from modules import backup as backup_module
from modules.reports import list_reports, submit_report, update_report
from modules.reset_password import reset_account_password


class AccountPermissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_db = db.DB_PATH
        self.old_output = history_module.OUTPUT_DIR
        db.DB_PATH = Path(self.temp.name) / "test.sqlite3"
        history_module.OUTPUT_DIR = Path(self.temp.name) / "output"
        history_module.OUTPUT_DIR.mkdir()
        db.init_db()
        super_id = create_first_super_admin("owner", "owner@example.test", "OwnerPassword123")
        from database.db import fetch_one
        self.super_admin = dict(fetch_one("SELECT * FROM users WHERE id=?", (super_id,)))
        self.user_a_id = register_user("alice", "alice@example.test", "AlicePassword123")
        self.user_b_id = register_user("bob", "bob@example.test", "BobPassword123")
        self.user_a = dict(fetch_one("SELECT * FROM users WHERE id=?", (self.user_a_id,)))
        self.user_b = dict(fetch_one("SELECT * FROM users WHERE id=?", (self.user_b_id,)))

    def tearDown(self):
        db.DB_PATH = self.old_db
        history_module.OUTPUT_DIR = self.old_output
        self.temp.cleanup()

    def test_first_super_admin_setup_is_one_time(self):
        self.assertTrue(has_super_admin())
        with self.assertRaises(ValueError):
            create_first_super_admin("another", "another@example.test", "AnotherPass123")

    def test_bootstrap_super_admin_from_mapping(self):
        fresh_db = Path(self.temp.name) / "fresh.sqlite3"
        old_db = db.DB_PATH
        db.DB_PATH = fresh_db
        try:
            db.init_db()
            self.assertFalse(has_super_admin())
            self.assertFalse(bootstrap_super_admin_from_mapping({}))
            created = bootstrap_super_admin_from_mapping({
                "SUPER_ADMIN_USERNAME": "cloudowner",
                "SUPER_ADMIN_EMAIL": "cloud@example.test",
                "SUPER_ADMIN_PASSWORD": "CloudPassword123",
            })
            self.assertTrue(created)
            self.assertTrue(has_super_admin())
            self.assertIsNotNone(authenticate("cloudowner", "CloudPassword123"))
            self.assertFalse(bootstrap_super_admin_from_mapping({
                "SUPER_ADMIN_USERNAME": "secondowner",
                "SUPER_ADMIN_EMAIL": "second@example.test",
                "SUPER_ADMIN_PASSWORD": "SecondPassword123",
            }))
        finally:
            db.DB_PATH = old_db

    def test_public_registration_is_user_and_login_works(self):
        from database.db import fetch_one
        row = fetch_one("SELECT role,password_hash FROM users WHERE id=?", (self.user_a_id,))
        self.assertEqual(row["role"], "user")
        self.assertNotEqual(row["password_hash"], "AlicePassword123")
        self.assertIsNotNone(authenticate("alice", "AlicePassword123"))
        self.assertIsNone(authenticate("alice", "bad-password"))

    def test_history_download_is_owner_only(self):
        output = b"verified image bytes"
        history_module.save_result(self.user_a, "../../private.png", "text", "Owner", output)
        from database.db import fetch_one
        row = fetch_one("SELECT id, original_filename FROM watermark_history WHERE user_id=?", (self.user_a_id,))
        self.assertEqual(row["original_filename"], "private.png")
        self.assertTrue(owned_file(self.user_a, row["id"]).is_file())
        with self.assertRaises(PermissionError):
            owned_file(self.user_b, row["id"])

    def test_admin_and_super_admin_permissions_are_enforced(self):
        admin_id = create_admin(self.super_admin, "manager", "manager@example.test", "ManagerPass123")
        from database.db import fetch_one
        admin = dict(fetch_one("SELECT * FROM users WHERE id=?", (admin_id,)))
        with self.assertRaises(PermissionError):
            create_admin(admin, "badadmin", "bad@example.test", "BadAdminPass123")
        with self.assertRaises(PermissionError):
            change_role(admin, self.user_a_id, "admin")
        with self.assertRaises(PermissionError):
            set_user_status(admin, admin_id, "inactive")
        set_user_status(admin, self.user_a_id, "inactive")
        with self.assertRaises(PermissionError):
            delete_user(admin, self.user_a_id)
        with self.assertRaises(PermissionError):
            delete_user(self.super_admin, self.super_admin["id"])

    def test_role_change_delete_and_audit(self):
        change_role(self.super_admin, self.user_a_id, "admin")
        with self.assertRaises(PermissionError):
            change_role(self.super_admin, self.super_admin["id"], "user")
        delete_user(self.super_admin, self.user_b_id)
        from database.db import fetch_one
        self.assertIsNone(fetch_one("SELECT id FROM users WHERE id=?", (self.user_b_id,)))
        self.assertGreater(fetch_one("SELECT COUNT(*) n FROM audit_logs WHERE user_id=?", (self.super_admin["id"],))["n"], 0)

    def test_backup_and_restore_are_super_admin_only(self):
        from database.db import fetch_one
        old_backup_dir, old_backup_db = backup_module.BACKUP_DIR, backup_module.DB_PATH
        backup_module.BACKUP_DIR = Path(self.temp.name) / "backups"
        backup_module.BACKUP_DIR.mkdir()
        backup_module.DB_PATH = db.DB_PATH
        try:
            backup_path = backup_module.create_backup(self.super_admin)
            self.assertTrue(backup_path.is_file())
            register_user("lateruser", "later@example.test", "LaterPassword123")
            backup_module.restore_backup(self.super_admin, backup_path.name)
            self.assertIsNone(fetch_one("SELECT id FROM users WHERE username='lateruser'"))
            with self.assertRaises(PermissionError):
                backup_module.create_backup(self.user_a)
        finally:
            backup_module.BACKUP_DIR, backup_module.DB_PATH = old_backup_dir, old_backup_db

    def test_user_reports_are_private_and_admin_managed(self):
        report_id = submit_report(self.user_a, "Watermark gagal", "Saya tidak bisa memproses gambar PNG.")
        self.assertEqual(len(list_reports(self.user_a)), 1)
        self.assertEqual(len(list_reports(self.user_b)), 0)
        with self.assertRaises(PermissionError):
            update_report(self.user_a, report_id, "resolved")
        admin_id = create_admin(self.super_admin, "reportadmin", "reportadmin@example.test", "ReportAdmin123")
        from database.db import fetch_one
        admin = dict(fetch_one("SELECT * FROM users WHERE id=?", (admin_id,)))
        update_report(admin, report_id, "under_review")
        self.assertEqual(list_reports(self.user_a)[0]["status"], "under_review")

    def test_local_password_reset_updates_hash_and_audit(self):
        from database.db import fetch_one
        role = reset_account_password("alice", "NewAlicePassword123")
        self.assertEqual(role, "user")
        self.assertIsNotNone(authenticate("alice", "NewAlicePassword123"))
        self.assertEqual(
            fetch_one("SELECT COUNT(*) n FROM audit_logs WHERE action='password_reset_cli'")["n"], 1
        )


if __name__ == "__main__":
    unittest.main()

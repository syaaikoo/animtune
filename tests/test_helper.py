import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from animtune import helper
from animtune.systemd import read_dropin

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "extension" / "schemas" / "io.github.syaaikoo.AnimTune.gschema.xml"


class HelperTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.dropin = self.root / "systemd" / "zz-animtune.conf"
        self.extension_dir = self.root / "system" / "animtune@test"
        self.data_dir = self.root / "share" / "animtune"

    def _run(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = helper.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def _root(self):
        return mock.patch("animtune.helper.os.geteuid", return_value=0)

    def test_apply_requires_root(self):
        with mock.patch("animtune.helper.os.geteuid", return_value=1000):
            code, _out, err = self._run(
                ["apply", "--factor", "7", "--force", "true"]
            )
        self.assertEqual(code, 1)
        self.assertIn("root", err)
        self.assertFalse(self.dropin.exists())

    def test_apply_writes_dropin(self):
        with self._root(), mock.patch.object(helper, "SYSTEMD_FILE", self.dropin):
            code, out, _err = self._run(
                [
                    "apply",
                    "--factor",
                    "7",
                    "--force",
                    "true",
                    "--llvmpipe",
                    "true",
                    "--threads",
                    "4",
                ]
            )

        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["config"]["factor"], 7.0)
        self.assertTrue(payload["config"]["force_animations"])
        self.assertTrue(payload["config"]["llvmpipe"])
        self.assertEqual(payload["config"]["threads"], 4)

        parsed = read_dropin(self.dropin)
        self.assertEqual(parsed["factor"], 7.0)
        self.assertTrue(parsed["force_animations"])

    def test_apply_rejects_invalid_factor(self):
        with self._root(), mock.patch.object(helper, "SYSTEMD_FILE", self.dropin):
            code, _out, err = self._run(["apply", "--factor", "99"])
        self.assertEqual(code, 1)
        self.assertIn("Faktor", err)
        self.assertFalse(self.dropin.exists())

    def test_remove_is_idempotent(self):
        self.dropin.parent.mkdir(parents=True)
        self.dropin.write_text("x", encoding="utf-8")

        with self._root(), mock.patch.object(helper, "SYSTEMD_FILE", self.dropin):
            code, out, _err = self._run(["remove"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["removed"])
        self.assertFalse(self.dropin.exists())

        with self._root(), mock.patch.object(helper, "SYSTEMD_FILE", self.dropin):
            code, out, _err = self._run(["remove"])
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(out)["removed"])

    def test_install_extension_rejects_missing_packaged_source(self):
        with (
            self._root(),
            mock.patch.object(helper, "SYSTEM_DATA_DIR", self.data_dir),
            mock.patch.object(helper, "SYSTEM_EXTENSION_DIR", self.extension_dir),
        ):
            code, _out, err = self._run(["install-extension"])
        self.assertEqual(code, 1)
        self.assertIn("tidak menyertakan", err)

    def test_install_extension_copies_packaged_source(self):
        source = self.data_dir / "extension"
        source.mkdir(parents=True)
        (source / "metadata.json").write_text("{}", encoding="utf-8")
        (source / "extension.js").write_text("", encoding="utf-8")

        with (
            self._root(),
            mock.patch.object(helper, "SYSTEM_DATA_DIR", self.data_dir),
            mock.patch.object(helper, "SYSTEM_EXTENSION_DIR", self.extension_dir),
        ):
            code, out, _err = self._run(["install-extension"])

        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["ok"])
        self.assertTrue((self.extension_dir / "metadata.json").is_file())
        self.assertTrue((self.extension_dir / "extension.js").is_file())

    def test_install_extension_compiles_schemas(self):
        source = self.data_dir / "extension"
        source_schemas = source / "schemas"
        source_schemas.mkdir(parents=True)
        (source / "metadata.json").write_text("{}", encoding="utf-8")
        (source / "extension.js").write_text("", encoding="utf-8")
        shutil.copy2(SCHEMA, source_schemas / SCHEMA.name)

        system_schemas = self.root / "system" / "glib-2.0" / "schemas"

        with (
            self._root(),
            mock.patch.object(helper, "SYSTEM_DATA_DIR", self.data_dir),
            mock.patch.object(helper, "SYSTEM_EXTENSION_DIR", self.extension_dir),
            mock.patch.object(helper, "SYSTEM_SCHEMA_DIR", system_schemas),
        ):
            code, _out, _err = self._run(["install-extension"])

        self.assertEqual(code, 0)
        self.assertTrue((system_schemas / SCHEMA.name).is_file())
        self.assertTrue((system_schemas / "gschemas.compiled").is_file())
        self.assertTrue(
            (self.extension_dir / "schemas" / "gschemas.compiled").is_file()
        )

    def test_status_reports_paths(self):
        with (
            mock.patch.object(helper, "SYSTEMD_FILE", self.dropin),
            mock.patch.object(helper, "SYSTEM_EXTENSION_DIR", self.extension_dir),
        ):
            code, out, _err = self._run(["status"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["dropin_path"], str(self.dropin))
        self.assertFalse(payload["extension_installed"])


if __name__ == "__main__":
    unittest.main()

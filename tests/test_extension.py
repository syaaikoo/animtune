import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from animtune import extension

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "extension" / "schemas" / "io.github.syaaikoo.AnimTune.gschema.xml"


class CompileSchemaTests(unittest.TestCase):
    def test_compiles_for_gui_and_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source_schemas = source / "schemas"
            source_schemas.mkdir(parents=True)
            shutil.copy2(SCHEMA, source_schemas / SCHEMA.name)

            user_extension = root / "user-extension"
            extension_schemas = user_extension / "schemas"
            extension_schemas.mkdir(parents=True)
            shutil.copy2(SCHEMA, extension_schemas / SCHEMA.name)

            user_schema_dir = root / "user-schemas"

            with (
                mock.patch.object(extension, "source_dir", return_value=source),
                mock.patch.object(extension, "USER_EXTENSION_DIR", user_extension),
                mock.patch.object(extension, "USER_SCHEMA_DIR", user_schema_dir),
            ):
                extension._compile_user_schema()

            self.assertTrue((user_schema_dir / "gschemas.compiled").is_file())
            self.assertTrue((extension_schemas / "gschemas.compiled").is_file())


if __name__ == "__main__":
    unittest.main()

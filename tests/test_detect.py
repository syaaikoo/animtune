import unittest

from animtune.detect import (
    RendererInfo,
    has_force_flag,
    major_version,
    parse_shell_version,
)


class ParseShellVersionTests(unittest.TestCase):
    def test_modern_output(self):
        self.assertEqual(parse_shell_version("GNOME Shell 50.1\n"), "50.1")

    def test_three_component_output(self):
        self.assertEqual(parse_shell_version("GNOME Shell 46.2.0"), "46.2.0")

    def test_legacy_output(self):
        self.assertEqual(parse_shell_version("GNOME Shell 3.36.9"), "3.36.9")

    def test_bare_version(self):
        self.assertEqual(parse_shell_version("48.4"), "48.4")

    def test_unknown(self):
        self.assertIsNone(parse_shell_version("not a shell"))


class VersionTests(unittest.TestCase):
    def test_major_version(self):
        self.assertEqual(major_version("50.1"), 50)
        self.assertEqual(major_version("3.36.9"), 3)
        self.assertIsNone(major_version(None))
        self.assertIsNone(major_version("abc"))


class ForceFlagTests(unittest.TestCase):
    def test_flag_present(self):
        help_text = "  --force-animations  Force animations\n  --version\n"
        self.assertTrue(has_force_flag(help_text))

    def test_flag_absent(self):
        self.assertFalse(has_force_flag("  --version\n  --help\n"))


class RendererInfoTests(unittest.TestCase):
    def test_as_dict(self):
        info = RendererInfo(
            hardware_accelerated=False,
            renderer="llvmpipe",
            render_nodes=[],
            cpu_threads=4,
            recommended_threads=4,
        )
        data = info.as_dict()
        self.assertEqual(data["renderer"], "llvmpipe")
        self.assertFalse(data["hardware_accelerated"])
        self.assertEqual(data["recommended_threads"], 4)


if __name__ == "__main__":
    unittest.main()

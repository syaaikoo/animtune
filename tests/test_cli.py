import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from animtune import cli


class CliTests(unittest.TestCase):
    def test_version(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["version"])
        self.assertEqual(code, 0)
        self.assertIn("AnimTune", out.getvalue())

    def test_invalid_factor_exits_with_usage_error(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = cli.main(["set", "100"])
        self.assertEqual(code, 2)
        self.assertIn("Faktor", err.getvalue())

    def test_parser_exposes_expected_commands(self):
        parser = cli.build_parser()
        argv = {
            "set": ["set", "7"],
            "force": ["force", "on"],
        }
        for command in (
            "status",
            "set",
            "force",
            "apply-system",
            "remove-system",
            "install-extension",
            "remove-extension",
            "reset",
            "doctor",
            "version",
        ):
            with self.subTest(command=command):
                args = parser.parse_args(argv.get(command, [command]))
                self.assertEqual(args.command, command)


if __name__ == "__main__":
    unittest.main()

import argparse
import os.path
import subprocess
import sys
import tarfile
import tempfile
import unittest

sys.path = [os.path.join(os.path.dirname(os.path.realpath(__file__)),'..')]+sys.path

from argparse_testlib import skip_on_python_older_than

from build_manpages.manpage import Manpage



class Tests(unittest.TestCase):
    def test_backslash_escape(self):
        parser = argparse.ArgumentParser('duh')
        parser.add_argument("--jej", help="c:\\something")
        man = Manpage(parser)
        assert 'c:\\\\something' in str(man).split('\n')
        assert '.SH OPTIONS' in str(man).split('\n')

    def test_argument_groups(self):
        parser1 = argparse.ArgumentParser('duh')
        parser = parser1.add_argument_group('g1')
        parser.add_argument("--jej", help="c:\\something")
        parser2 = parser1.add_argument_group('g2')
        parser2.add_argument("--jej2", help="c:\\something")
        parser2.add_argument("--else", help="c:\\something")
        man = Manpage(parser1)
        self.assertIn('.SH G1', str(man).split('\n'))
        self.assertIn('.SH G2', str(man).split('\n'))
        self.assertNotIn('.SH OPTIONS', str(man).split('\n'))

    def test_aliases(self):
        skip_on_python_older_than("3", "Python 2 doesn't support aliases=")
        parser = argparse.ArgumentParser('aliases_test')
        subparsers = parser.add_subparsers(title="actions")
        parser_list = subparsers.add_parser(
            "list",
            # TEST: add an alias that should not be rendered in the output
            aliases=["ls"],
            help="List all the copr of the "
                 "provided "
        )

        manpage_lines = str(Manpage(parser)).split("\n")
        exp_line = '\\fBaliases_test\\fR \\fI\\,list\\/\\fR'
        not_exp_line = '\\fBaliases_test\\fR \\fI\\,ls\\/\\fR'
        assert exp_line in manpage_lines
        assert not_exp_line not in manpage_lines
        assert 1 == sum([1 if "COMMAND" in line else 0 for line in manpage_lines])

    def test_no_color_escapes(self):
        """
        Python 3.14+ adds ANSI escape sequences by default which should not be
        presented in generated man pages
        """
        os.environ['FORCE_COLOR'] = '1'
        parser = argparse.ArgumentParser("color_test")
        parser.add_argument("--option", help="something")
        subparsers = parser.add_subparsers(title="actions")
        subparser = subparsers.add_parser("subparser", help="something else")
        subparser.add_argument("--actually", help="something")
        man = Manpage(parser)
        self.assertNotIn('\x1b', str(man))


    def test_sdist_includes_tox_ini(self):
        """
        Verify that the source distribution includes tox.ini for downstream
        testing.
        """
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.check_call(
                [
                    sys.executable,
                    "setup.py",
                    "egg_info",
                    "--egg-base",
                    tmpdir,
                    "sdist",
                    "--dist-dir",
                    tmpdir,
                ],
                cwd=root_dir,
            )
            sdists = [
                name for name in os.listdir(tmpdir) if name.endswith(".tar.gz")
            ]
            self.assertEqual(len(sdists), 1)
            with tarfile.open(os.path.join(tmpdir, sdists[0]), "r:gz") as tar:
                members = [os.path.basename(name) for name in tar.getnames()]
            self.assertIn("tox.ini", members)


if __name__ == "__main__":
    unittest.main()

"""The generated CLI reference must survive argparse's wrapping changes."""
import argparse
import importlib.util
from pathlib import Path
import re
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('cli_reference', ROOT / 'scripts/generate-cli-reference.py')
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


class CliReferenceTests(unittest.TestCase):
    def test_subcommand_ellipsis_wrapping_does_not_change_the_reference(self):
        expected = reference.generate()
        original = argparse.ArgumentParser.format_usage

        def rewrapped(parser):
            # Python 3.11 and 3.13 place the same ellipsis on different lines.
            return re.sub(r'\s+\.\.\.', '\n    ...', original(parser))

        with patch.object(argparse.ArgumentParser, 'format_usage', rewrapped):
            self.assertEqual(reference.generate(), expected)

    def test_actual_parameter_changes_still_change_the_reference(self):
        expected = reference.generate()
        parser = reference.build_parser()
        parser.add_argument('--example-option', help='A new option to document')
        with patch.object(reference, 'build_parser', return_value=parser):
            changed = reference.generate()
        self.assertNotEqual(changed, expected)
        self.assertIn('--example-option EXAMPLE_OPTION', changed)
        self.assertIn('A new option to document', changed)

"""Lookup order, empty values, and error cases of the specification-root resolver.

The resolver reads the environment and the filesystem only, so each case runs in
process against a temporary layout with the environment patched."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RESOLVER = Path(__file__).parents[1] / "scripts" / "locations.py"


class SpecificationRootTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.first = self.parent / "first"
        self.first.mkdir()
        self.second = self.parent / "second"
        self.second.mkdir()
        patched = mock.patch.dict(os.environ)
        patched.start()
        self.addCleanup(patched.stop)
        os.environ.pop("SPEC_ROOT", None)

    def load(self):
        spec = importlib.util.spec_from_file_location("locations_case", RESOLVER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_flag_value_wins_over_the_environment(self) -> None:
        os.environ["SPEC_ROOT"] = str(self.second)
        self.assertEqual(
            self.first, self.load().specification_root(str(self.first))
        )

    def test_environment_is_used_without_a_flag(self) -> None:
        os.environ["SPEC_ROOT"] = str(self.second)
        self.assertEqual(self.second, self.load().specification_root())
        self.assertEqual(self.second, self.load().specification_root(None))

    def test_empty_flag_falls_through_to_the_environment(self) -> None:
        os.environ["SPEC_ROOT"] = str(self.second)
        self.assertEqual(self.second, self.load().specification_root(""))

    def test_unset_flag_and_variable_raise_naming_both(self) -> None:
        module = self.load()
        with self.assertRaises(module.SpecificationRootError) as caught:
            module.specification_root()
        message = str(caught.exception)
        self.assertIn("--spec-root", message)
        self.assertIn("SPEC_ROOT", message)
        self.assertIn("is not set", message)

    def test_empty_variable_raises_naming_the_empty_value(self) -> None:
        os.environ["SPEC_ROOT"] = ""
        module = self.load()
        with self.assertRaises(module.SpecificationRootError) as caught:
            module.specification_root()
        message = str(caught.exception)
        self.assertIn("SPEC_ROOT=''", message)
        self.assertIn("--spec-root", message)

    def test_empty_flag_raises_naming_the_empty_flag(self) -> None:
        module = self.load()
        with self.assertRaises(module.SpecificationRootError) as caught:
            module.specification_root("")
        message = str(caught.exception)
        self.assertIn("--spec-root=''", message)
        self.assertIn("SPEC_ROOT", message)

    def test_empty_flag_and_variable_raise(self) -> None:
        os.environ["SPEC_ROOT"] = ""
        module = self.load()
        with self.assertRaises(module.SpecificationRootError) as caught:
            module.specification_root("")
        self.assertIn("SPEC_ROOT=''", str(caught.exception))

    def test_missing_root_names_the_path(self) -> None:
        missing = self.parent / "missing"
        module = self.load()
        with self.assertRaises(module.SpecificationRootError) as caught:
            module.specification_root(str(missing))
        self.assertEqual(
            f"specification root does not exist: {missing}",
            str(caught.exception),
        )

    def test_non_directory_root_names_the_path(self) -> None:
        sink = self.parent / "sink.md"
        sink.write_text("x\n", encoding="utf-8")
        module = self.load()
        with self.assertRaises(module.SpecificationRootError) as caught:
            module.specification_root(str(sink))
        self.assertEqual(
            f"specification root is not a directory: {sink}",
            str(caught.exception),
        )

    def test_uncheckable_root_reports_cannot_be_read(self) -> None:
        too_long = self.parent / ("x" * 256)
        module = self.load()
        with self.assertRaises(module.SpecificationRootError) as caught:
            module.specification_root(str(too_long))
        self.assertEqual("specification root cannot be read", str(caught.exception))

    def test_symbolic_link_root_is_returned_as_named(self) -> None:
        link = self.parent / "root link"
        link.symlink_to(self.first, target_is_directory=True)
        root = self.load().specification_root(str(link))
        self.assertEqual(link, root)
        self.assertNotEqual(self.first, root)

    def test_home_directory_is_expanded(self) -> None:
        os.environ["HOME"] = str(self.parent)
        self.assertEqual(self.first, self.load().specification_root("~/first"))


if __name__ == "__main__":
    unittest.main()

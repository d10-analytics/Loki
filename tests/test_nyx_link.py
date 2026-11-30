"""Lookup order, error cases and path insertion of the Nyx locator.

The locator never imports `nyx`, so each case loads a copy of the module by
path from a temporary layout and runs in process."""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LOCATOR = Path(__file__).parents[1] / "scripts" / "nyx_link.py"


def make_nyx(directory: Path) -> Path:
    (directory / "nyx").mkdir(parents=True)
    (directory / "nyx" / "spec_validation.py").write_text("")
    return directory


class LocatorTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.clone = self.parent / "Loki"
        (self.clone / "scripts").mkdir(parents=True)
        (self.clone / "scripts" / "nyx_link.py").write_bytes(LOCATOR.read_bytes())
        saved = list(sys.path)
        self.addCleanup(lambda: sys.path.__setitem__(slice(None), saved))
        patched = mock.patch.dict(os.environ)
        patched.start()
        self.addCleanup(patched.stop)
        os.environ.pop("NYX_CHECKOUT", None)

    def load(self, script: Path):
        spec = importlib.util.spec_from_file_location("nyx_link_case", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def locator(self):
        return self.load(self.clone / "scripts" / "nyx_link.py")

    def test_sibling_is_used_when_the_variable_is_unset(self) -> None:
        sibling = make_nyx(self.parent / "Nyx")
        self.assertEqual(self.locator().nyx_checkout(), sibling)

    def test_missing_sibling_raises_naming_both_places_and_cloning(self) -> None:
        module = self.locator()
        with self.assertRaises(module.NyxCheckoutError) as caught:
            module.nyx_checkout()
        message = str(caught.exception)
        self.assertIn("NYX_CHECKOUT", message)
        self.assertIn(str(self.parent / "Nyx"), message)
        self.assertIn("clone Nyx", message)
        self.assertNotIn(str(self.parent / "Nyx"), sys.path)

    def test_sibling_is_found_through_a_symbolic_link_to_the_clone(self) -> None:
        sibling = make_nyx(self.parent / "Nyx")
        elsewhere = self.parent / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "link").symlink_to(self.clone, target_is_directory=True)
        # No Nyx beside the link: only the resolved path leads to the sibling.
        self.assertFalse((elsewhere / "Nyx").exists())
        found = self.load(elsewhere / "link" / "scripts" / "nyx_link.py").nyx_checkout()
        self.assertEqual(found, sibling)

    def test_valid_override_wins_over_the_sibling(self) -> None:
        make_nyx(self.parent / "Nyx")
        other = make_nyx(self.parent / "other")
        os.environ["NYX_CHECKOUT"] = str(other)
        self.assertEqual(self.locator().nyx_checkout(), other)

    def test_invalid_override_never_falls_through_to_a_valid_sibling(self) -> None:
        make_nyx(self.parent / "Nyx")
        empty = self.parent / "empty"
        empty.mkdir()
        for label, value in (
            ("empty folder", str(empty)),
            ("missing folder", str(self.parent / "missing")),
            ("empty value", ""),
        ):
            with self.subTest(case=label):
                os.environ["NYX_CHECKOUT"] = value
                module = self.locator()
                with self.assertRaises(module.NyxCheckoutError) as caught:
                    module.nyx_checkout()
                self.assertIn("NYX_CHECKOUT", str(caught.exception))
                self.assertIn(str(self.parent / "Nyx"), str(caught.exception))
                self.assertNotIn(str(self.parent / "Nyx"), sys.path)

    def test_two_calls_leave_the_directory_once_at_the_front(self) -> None:
        sibling = make_nyx(self.parent / "Nyx")
        module = self.locator()
        module.nyx_checkout()
        module.nyx_checkout()
        self.assertEqual(sys.path[0], str(sibling))
        self.assertEqual(sys.path.count(str(sibling)), 1)


if __name__ == "__main__":
    unittest.main()

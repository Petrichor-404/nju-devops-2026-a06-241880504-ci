"""Independent expectations, including removal and failed dependency collection."""
import tempfile
import unittest
from pathlib import Path
from lab import commit, fixture, scan
from student_241880538 import CASES, check_expected, prepare_case


class Student241880538Tests(unittest.TestCase):
    def test_e8_two_level_include_refreshes_and_adds_exact_edges(self):
        self.check_case(CASES[0])

    def test_e9_removed_includes_and_deleted_files_resolve_exact_edges(self):
        self.check_case(CASES[1])

    def test_e10_macro_activates_conditional_dependency(self):
        self.check_case(CASES[2])

    def check_case(self, case):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / 'sample'
            previous = prepare_case(case, project)
            incremental = scan(project, previous)
            check_expected(case, incremental)
            full = scan(project)
            for key in ('actual', 'declared', 'findings'):
                self.assertEqual(incremental[key], full[key])

    def test_deleted_required_header_rejects_stale_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / 'sample'
            fixture(project)
            previous = scan(project)
            (project / 'config.h').unlink()
            commit(project, 'student: remove still-required input')
            with self.assertRaisesRegex(ValueError, 'COMMAND_FAILED'):
                scan(project, previous)
            self.assertEqual(previous['actual']['main.o'], ['config.h', 'main.c'])

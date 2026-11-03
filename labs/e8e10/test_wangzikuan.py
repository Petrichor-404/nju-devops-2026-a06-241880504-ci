"""Wang Zikuan (241880504): independent E8-E10 expectations and regressions.

Run on Linux with GCC and Git:
    python3 -m unittest discover -s labs/e8e10 -p 'test_*.py' -v
"""
import copy
import tempfile
import unittest
from pathlib import Path

from lab import commit, fixture, missing_handoff, scan


class WangZikuanTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.project = Path(self.directory.name) / 'sample'
        fixture(self.project)

    def assert_findings(self, report, expected):
        actual = {(f['type'], f['target'], f['dependency']) for f in report['findings']}
        self.assertEqual(actual, expected)

    def assert_refreshed(self, report):
        self.assertEqual(report['reused'], [])
        self.assertEqual(report['refreshed'], ['main.o', 'helper.o'])

    def test_e8_header_include_invalidates_with_independent_edges(self):
        old = scan(self.project)
        (self.project / 'config.h').write_text('#include "extra.h"\n#define VALUE 1\n')
        commit(self.project, 'student E8: indirect include')
        result = scan(self.project, old)
        self.assertEqual(result['actual'], {
            'main.o': ['config.h', 'extra.h', 'main.c'], 'helper.o': ['helper.c']})
        self.assert_findings(result, {
            ('MISSING', 'main.o', 'config.h'), ('MISSING', 'main.o', 'extra.h'),
            ('REDUNDANT', 'main.o', 'unused.h')})
        self.assert_refreshed(result)

    def test_e9_delta_partitions_added_resolved_and_unchanged(self):
        baseline = scan(self.project)
        (self.project / 'config.h').write_text('#include "extra.h"\n#define VALUE 1\n')
        commit(self.project, 'student E9: new indirect dependency')
        added = scan(self.project, baseline)
        self.assertEqual(added['added'], [['MISSING', 'main.o', 'extra.h']])
        self.assertEqual(added['resolved'], [])
        self.assertEqual(added['unchanged'], [
            ['MISSING', 'main.o', 'config.h'], ['REDUNDANT', 'main.o', 'unused.h']])

        makefile = self.project / 'Makefile'
        makefile.write_text(makefile.read_text().replace(
            'main.c unused.h', 'main.c unused.h config.h extra.h'))
        commit(self.project, 'student E9: repair declarations only')
        repaired = scan(self.project, added)
        self.assertEqual(repaired['actual'], added['actual'])
        self.assertEqual(repaired['reused'], ['main.o', 'helper.o'])
        self.assertEqual(repaired['refreshed'], [])
        self.assertEqual(repaired['added'], [])
        self.assertEqual(repaired['resolved'], [
            ['MISSING', 'main.o', 'config.h'], ['MISSING', 'main.o', 'extra.h']])
        self.assertEqual(repaired['unchanged'], [['REDUNDANT', 'main.o', 'unused.h']])
        self.assert_findings(repaired, {('REDUNDANT', 'main.o', 'unused.h')})

    def test_e10_transitive_include_complete_graph_matches_full(self):
        old = scan(self.project)
        (self.project / 'config.h').write_text('#include "extra.h"\n#define VALUE 1\n')
        (self.project / 'extra.h').write_text('#include "leaf.h"\n')
        (self.project / 'leaf.h').write_text('#define LEAF 7\n')
        commit(self.project, 'student E10: transitive include chain')
        incremental, full = scan(self.project, old), scan(self.project)
        self.assertEqual(incremental['actual'], {
            'main.o': ['config.h', 'extra.h', 'leaf.h', 'main.c'],
            'helper.o': ['helper.c']})
        self.assert_findings(incremental, {
            ('MISSING', 'main.o', 'config.h'), ('MISSING', 'main.o', 'extra.h'),
            ('MISSING', 'main.o', 'leaf.h'), ('REDUNDANT', 'main.o', 'unused.h')})
        for key in ['actual', 'declared', 'findings']:
            self.assertEqual(incremental[key], full[key], key)
        self.assert_refreshed(incremental)

    def test_flags_change_refreshes_despite_equal_edges(self):
        old = scan(self.project)
        makefile = self.project / 'Makefile'
        makefile.write_text(makefile.read_text().replace('-O0', '-O1'))
        commit(self.project, 'student: compiler flags change')
        result = scan(self.project, old)
        self.assert_refreshed(result)
        self.assertEqual(result['actual'], {
            'main.o': ['config.h', 'main.c'], 'helper.o': ['helper.c']})
        self.assertEqual(result['added'], [])
        self.assertEqual(result['resolved'], [])
        self.assertEqual(result['unchanged'], [
            ['MISSING', 'main.o', 'config.h'], ['REDUNDANT', 'main.o', 'unused.h']])

    def test_continued_include_operand_change_invalidates(self):
        source = self.project / 'main.c'
        source.write_text('#include \\\n"config.h"\nint main(void){return 0;}\n')
        commit(self.project, 'student: continued include baseline')
        old = scan(self.project)
        self.assertEqual(old['actual']['main.o'], ['config.h', 'main.c'])
        source.write_text(source.read_text().replace('"config.h"', '"extra.h"'))
        commit(self.project, 'student: change only continuation operand')
        incremental, full = scan(self.project, old), scan(self.project)
        self.assertEqual(incremental['actual']['main.o'], ['extra.h', 'main.c'])
        self.assertEqual(incremental['actual'], full['actual'])
        self.assertEqual(incremental['added'], [['MISSING', 'main.o', 'extra.h']])
        self.assertEqual(incremental['resolved'], [['MISSING', 'main.o', 'config.h']])
        self.assert_refreshed(incremental)

    def test_continued_macro_operand_change_invalidates(self):
        source = self.project / 'main.c'
        source.write_text('#define HEADER \\\n"config.h"\n#include HEADER\nint main(void){return 0;}\n')
        commit(self.project, 'student: continued macro baseline')
        old = scan(self.project)
        source.write_text(source.read_text().replace('"config.h"', '"extra.h"'))
        commit(self.project, 'student: change continued macro value')
        result = scan(self.project, old)
        self.assertEqual(result['actual']['main.o'], ['extra.h', 'main.c'])
        self.assert_refreshed(result)

    def test_deleted_required_header_fails_instead_of_reusing(self):
        old = scan(self.project)
        (self.project / 'config.h').unlink()
        commit(self.project, 'student: delete required input')
        with self.assertRaisesRegex(ValueError, 'COMMAND_FAILED'):
            scan(self.project, old)

    def test_unsupported_flags_cannot_reuse_a_valid_baseline(self):
        old = scan(self.project)
        makefile = self.project / 'Makefile'
        makefile.write_text(makefile.read_text().replace('-O0', '-Ioutside'))
        commit(self.project, 'student: unsupported configuration')
        with self.assertRaisesRegex(ValueError, 'UNSUPPORTED_FLAGS'):
            scan(self.project, old)

    def test_handoff_contains_current_missing_only(self):
        report = scan(self.project)
        before = copy.deepcopy(report)
        handoff = missing_handoff(self.project, report)
        self.assertEqual(handoff['commit'], report['commit'])
        self.assertEqual(handoff['findings'], [
            {'type': 'MISSING', 'target': 'main.o', 'dependency': 'config.h'}])
        self.assertEqual(handoff['b06_interop'], 'NOT_RUN')
        self.assertEqual(handoff['verification'], 'LOCAL_RESCAN_ONLY')
        self.assertEqual(report, before)

    def test_handoff_after_repair_is_empty(self):
        makefile = self.project / 'Makefile'
        makefile.write_text(makefile.read_text().replace(
            'main.c unused.h', 'main.c unused.h config.h'))
        commit(self.project, 'student: repair before local handoff')
        report = scan(self.project)
        self.assert_findings(report, {('REDUNDANT', 'main.o', 'unused.h')})
        self.assertEqual(missing_handoff(self.project, report)['findings'], [])

    def test_handoff_rejects_previous_commit(self):
        old = scan(self.project)
        (self.project / 'helper.c').write_text('int helper(void){return 0+0;}\n')
        commit(self.project, 'student: advance report version')
        with self.assertRaisesRegex(ValueError, 'STALE_REPORT'):
            missing_handoff(self.project, old)

    def test_handoff_rejects_uncommitted_changes(self):
        report = scan(self.project)
        (self.project / 'config.h').write_text('#define VALUE 2\n')
        with self.assertRaisesRegex(ValueError, 'DIRTY_WORKTREE'):
            missing_handoff(self.project, report)

    def test_handoff_rejects_tampered_finding_and_configuration(self):
        report = scan(self.project)
        for field in ['findings', 'key']:
            with self.subTest(field=field):
                tampered = copy.deepcopy(report)
                tampered[field] = [] if field == 'findings' else {'flags': '-O1'}
                with self.assertRaisesRegex(ValueError, 'REPORT_MISMATCH'):
                    missing_handoff(self.project, tampered)


if __name__ == '__main__':
    unittest.main()

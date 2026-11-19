"""A06 E13: single-object projects, cache correctness and rollback."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from lab import commit, fixture, run
from real_project import Project
import pipeline
import server


class ConfiguredProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / 'project'
        fixture(self.project)
        (self.project / 'helper.c').unlink()
        (self.project / 'main.c').write_text('#include <stdio.h>\n#include "config.h"\nint main(void){printf("%d\\n",VALUE);return 0;}\n')
        (self.project / 'Makefile').write_text('CC = gcc\nCFLAGS = -Wall -Wextra\napp: main.o\n\t$(CC) main.o -o app\nmain.o: main.c\n\t$(CC) $(CFLAGS) -c main.c -o main.o\nclean:\n\trm -f main.o app\n')
        (self.project / 'test_app.py').write_text(
            'import re,subprocess\nfrom pathlib import Path\n'
            'value=re.search(r"#define VALUE (\\d+)",Path("config.h").read_text())[1]\n'
            'assert subprocess.check_output(["./app"],text=True).strip()==value\n')
        self.config = {'subdirectory': '.', 'makefile': 'Makefile', 'object_sources': {'main.o': 'main.c'},
                       'compiler': 'gcc', 'flags': ['-Wall', '-Wextra'], 'clean': ['make', 'clean'],
                       'build': ['make', 'CC=gcc', 'app'], 'test': ['python3', 'test_app.py'],
                       'header_probe': {'path': 'config.h', 'target': 'main.o',
                                        'replace': {'old': '#define VALUE 1', 'new': '#define VALUE 2'}}}
        self.adapter = Project(self.config)
        self.sha = commit(self.project, 'single-object E13 test input')

    def test_single_object_matches_independent_full_graph(self):
        report = self.adapter.scan(self.project)
        full = pipeline.full(self.project, self.root / 'full', self.adapter)
        self.assertEqual(report['actual'], {'main.o': ['config.h', 'main.c']})
        self.assertEqual(report['findings'], [{'type': 'MISSING', 'target': 'main.o', 'dependency': 'config.h'}])
        self.assertEqual(pipeline.normalized(full['findings'], self.adapter.sources),
                         pipeline.normalized(report['findings'], self.adapter.sources))

    def test_body_reuse_and_continued_include_invalidation(self):
        baseline = self.adapter.scan(self.project)
        path = self.project / 'main.c'
        path.write_text(path.read_text().replace('VALUE);', 'VALUE+0);'))
        commit(self.project, 'body-only change')
        current = self.adapter.scan(self.project, baseline)
        self.assertEqual(current['reused'], ['main.o'])
        path.write_text('#include ' + chr(92) + '\n "extra.h"\n' + path.read_text())
        commit(self.project, 'continued preprocessing include')
        changed = self.adapter.scan(self.project, current)
        self.assertEqual(changed['refreshed'], ['main.o'])
        self.assertIn('extra.h', changed['actual']['main.o'])

    def test_transitive_include_in_nonstandard_header_invalidates_cache(self):
        source = self.project / 'main.c'
        source.write_text(source.read_text().replace('"config.h"', '"bridge.inc"'))
        bridge = self.project / 'bridge.inc'
        bridge.write_text('#include "config.h"\n')
        commit(self.project, 'use a tracked transitive include')
        baseline = self.adapter.scan(self.project)
        self.assertNotIn('extra.h', baseline['actual']['main.o'])

        bridge.write_text('#include "config.h"\n#include "extra.h"\n')
        commit(self.project, 'change only the transitive include')
        current = self.adapter.scan(self.project, baseline)
        full = pipeline.full(self.project, self.root / 'transitive-full', self.adapter)
        graph = json.loads((self.root / 'transitive-full/actual-graph.json').read_text())
        observed = sorted({edge['dependency'] for edge in graph if edge['target'] == 'main.o'})
        self.assertIn('extra.h', observed)
        self.assertEqual(current['actual']['main.o'], observed)
        self.assertEqual(current['refreshed'], ['main.o'])
        self.assertIn(('MISSING', 'main.o', 'extra.h'), current['added'])
        self.assertEqual(pipeline.normalized(current['findings'], self.adapter.sources),
                         pipeline.normalized(full['findings'], self.adapter.sources))

    def test_current_report_cannot_hide_changed_findings(self):
        report = self.adapter.scan(self.project)
        report['findings'] = []
        with self.assertRaisesRegex(ValueError, 'REPORT_MISMATCH'):
            self.adapter.missing_handoff(self.project, report)

    def test_good_patch_rebuilds_header_and_keeps_original_commit(self):
        report = self.adapter.scan(self.project)
        diff, _ = self.adapter.patch(self.project, report)
        path = self.root / 'candidate.patch'
        path.write_text(diff)
        verdict = self.adapter.validate(self.project, path, self.root / 'validation')
        self.assertTrue(verdict['accepted'], verdict)
        self.assertTrue(verdict['checks']['header_change'])
        self.assertEqual(run(['git', 'rev-parse', 'HEAD'], self.project).strip(), self.sha)
        self.assertEqual((self.project / 'config.h').read_text(), '#define VALUE 1\n')
        self.assertEqual(self.adapter.scan(self.project)['findings'], [])

    def test_wrong_patch_is_rejected_without_source_changes(self):
        before = (self.project / 'Makefile').read_bytes()
        candidate = self.root / 'bad.patch'
        candidate.write_text('invalid patch\n')
        verdict = self.adapter.validate(self.project, candidate, self.root / 'rejected')
        self.assertFalse(verdict['accepted'])
        self.assertTrue(verdict['rollback'])
        self.assertEqual((self.project / 'Makefile').read_bytes(), before)
        self.assertEqual(run(['git', 'rev-parse', 'HEAD'], self.project).strip(), self.sha)

    def test_api_validates_configuration_and_hash_before_queueing(self):
        request = {'mode': 'e11-a', 'repo': str(pipeline.ROOT / 'data/e13'),
                   'base': 'a' * 40, 'target': 'b' * 40, 'project': copy.deepcopy(self.config)}
        server.validate_request(request)
        request['project']['object_sources'] = {'main.o': '../main.c'}
        with self.assertRaises(ValueError):
            server.validate_request(request)
        request['project'] = self.config
        request['fixed_report_sha256'] = 'not-a-hash'
        with self.assertRaises(ValueError):
            server.validate_request(request)


if __name__ == '__main__':
    unittest.main()

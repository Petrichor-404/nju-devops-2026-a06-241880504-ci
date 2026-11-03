import json, tempfile, unittest
from pathlib import Path
from lab import fixture,scan,patch,commit

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/'sample';fixture(self.p)

    def test_independent_known_edges(self):
        r=scan(self.p)
        self.assertEqual(r['actual']['main.o'],['config.h','main.c'])
        self.assertEqual({(f['type'],f['dependency']) for f in r['findings']},{('MISSING','config.h'),('REDUNDANT','unused.h')})

    def test_unchanged_reuses_both_targets(self):
        r=scan(self.p,scan(self.p));self.assertEqual(r['reused'],['main.o','helper.o']);self.assertEqual(r['refreshed'],[])

    def test_include_added_invalidates_cache(self):
        old=scan(self.p)
        (self.p/'main.c').write_text('#include "extra.h"\n'+(self.p/'main.c').read_text());commit(self.p,'new include')
        r=scan(self.p,old)
        self.assertIn(['MISSING','main.o','extra.h'],r['added']);self.assertEqual(len(r['refreshed']),2)

    def test_indirect_include_invalidates_old_graph(self):
        old = scan(self.p)
        header = self.p / 'config.h'
        header.write_text('#include "extra.h"\n' + header.read_text())
        commit(self.p, 'add indirect include')

        result = scan(self.p, old)
        self.assertEqual(result['actual']['main.o'], ['config.h', 'extra.h', 'main.c'])
        self.assertEqual(result['actual']['helper.o'], ['helper.c'])
        self.assertEqual(result['refreshed'], ['main.o', 'helper.o'])
        self.assertEqual(result['reused'], [])
        self.assertEqual(result['added'], [['MISSING', 'main.o', 'extra.h']])
        self.assertEqual(result['resolved'], [])
        self.assertEqual(
            {(f['type'], f['target'], f['dependency']) for f in result['findings']},
            {
                ('MISSING', 'main.o', 'config.h'),
                ('MISSING', 'main.o', 'extra.h'),
                ('REDUNDANT', 'main.o', 'unused.h'),
            },
        )

    def test_continued_include_change_invalidates_old_graph(self):
        # Regression for the continuation fix from Wang Zikuan's commit 536c881.
        source = self.p / 'main.c'
        source.write_text(source.read_text().replace(
            '#include "config.h"', '#include \\\n"config.h"'
        ))
        commit(self.p, 'use continued include')
        old = scan(self.p)
        source.write_text(source.read_text().replace('"config.h"', '"extra.h"'))
        commit(self.p, 'change continued include')

        result = scan(self.p, old)
        self.assertEqual(result['actual']['main.o'], ['extra.h', 'main.c'])
        self.assertEqual(result['refreshed'], ['main.o', 'helper.o'])
        self.assertEqual(result['reused'], [])
        self.assertEqual(result['added'], [['MISSING', 'main.o', 'extra.h']])
        self.assertEqual(result['resolved'], [['MISSING', 'main.o', 'config.h']])

    def test_patch_preserves_redundant_dependency(self):
        r=scan(self.p);diff,plan=patch(self.p,r)
        self.assertIn('+main.o: main.c unused.h config.h',diff)
        self.assertNotIn('-\tgcc',diff)
        self.assertNotIn('config.h',(self.p/'Makefile').read_text())

    def test_old_report_rejected(self):
        r=scan(self.p);r['commit']='0'*40
        with self.assertRaisesRegex(ValueError,'STALE_REPORT'):patch(self.p,r)

    def test_unsafe_dependency_rejected(self):
        r=scan(self.p);r['findings']=[{'type':'MISSING','target':'main.o','dependency':'../outside.h'}]
        with self.assertRaisesRegex(ValueError,'UNSAFE_PATH'):patch(self.p,r)

    def test_unsupported_configuration_rejected(self):
        (self.p/'Makefile').write_text((self.p/'Makefile').read_text().replace('-O0','-include unknown.h'))
        with self.assertRaisesRegex(ValueError,'UNSUPPORTED_FLAGS'):scan(self.p)

from test_student_241880538 import Student241880538Tests

if __name__=='__main__':unittest.main()

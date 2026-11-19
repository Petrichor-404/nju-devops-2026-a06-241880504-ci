"""A06 explicit C/Make configuration adapter for E13 cross testing.

The request fields follow B06's published project contract (DevOps-Pro,
e4ef5310fada6a9d43965f07e1a1ab4c896f14f7). Dependency observation continues
to use A06's GCC preprocessing cache and independent BuildChecker strace graph.
"""
import copy
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path, PurePosixPath

from lab import patch, preprocessor_directives


def safe_path(value, dot=False):
    if not isinstance(value, str) or not value or (value == '.' and not dot):
        raise ValueError('UNSUPPORTED_PROJECT: invalid relative path')
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or not re.fullmatch(r'[A-Za-z0-9_./-]+', value):
        raise ValueError('UNSUPPORTED_PROJECT: path escapes project')
    return value


def run(argv, cwd, log=None):
    result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                            encoding='utf-8', errors='replace', timeout=120)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        log.with_suffix(log.suffix + '.json').write_text(json.dumps(
            {'argv': argv, 'exit_code': result.returncode}) + '\n', encoding='utf-8')
    if result.returncode:
        raise ValueError('COMMAND_FAILED ' + repr(argv) + '\n' + result.stdout + result.stderr)
    return result.stdout


class Project:
    def __init__(self, config):
        if not isinstance(config, dict):
            raise ValueError('project must be an object')
        self.config = copy.deepcopy(config)
        self.subdir = safe_path(config.get('subdirectory', '.'), dot=True)
        if config.get('makefile', 'Makefile') != 'Makefile':
            raise ValueError('UNSUPPORTED_PROJECT: only Makefile is supported')
        self.sources = config.get('object_sources')
        if not isinstance(self.sources, dict) or not self.sources:
            raise ValueError('object_sources must be a nonempty object')
        for target, source in self.sources.items():
            if not safe_path(target).endswith('.o') or not safe_path(source).endswith('.c'):
                raise ValueError('UNSUPPORTED_PROJECT: explicit object/source mappings required')
        self.compiler = config.get('compiler', 'gcc')
        if self.compiler != 'gcc':
            raise ValueError('UNSUPPORTED_PROJECT: GCC observation required')
        self.flags = config.get('flags', ['-O0'])
        if not isinstance(self.flags, list) or not all(isinstance(x, str) and x.startswith('-') for x in self.flags):
            raise ValueError('flags must be an argument list')
        for field in ('clean', 'build', 'test'):
            argv = config.get(field)
            if not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x for x in argv):
                raise ValueError(field + ' must be a nonempty argument list')
        if config['build'][0] not in ('make', 'gmake') or config['clean'][0] not in ('make', 'gmake'):
            raise ValueError('UNSUPPORTED_PROJECT: GNU Make commands required')
        self.probe = config.get('header_probe')
        if not isinstance(self.probe, dict) or self.probe.get('target') not in self.sources:
            raise ValueError('header_probe must reference a mapped target')
        safe_path(self.probe.get('path'))

    def directory(self, project):
        project = Path(project).resolve()
        if any(p.is_symlink() for p in project.rglob('*')):
            raise ValueError('UNSUPPORTED_PROJECT: symlinks require a richer snapshot model')
        for value in ('Makefile', *self.sources.values(), self.probe['path']):
            path = (project / value).resolve()
            if not path.is_relative_to(project) or not path.is_file():
                raise ValueError('UNSUPPORTED_PROJECT: missing project input ' + value)
        c_sources = {p.relative_to(project).as_posix() for p in project.rglob('*.c')}
        if c_sources != set(self.sources.values()):
            raise ValueError('UNSUPPORTED_PROJECT: object_sources must cover all C sources')
        return project

    def scan(self, project, old=None):
        from buildchecker.fullcheck import declaration_graph
        started = time.monotonic()
        project = self.directory(project)
        database = subprocess.run([self.config['build'][0], '-qp', *self.config['build'][1:]],
                                  cwd=project, capture_output=True, text=True, timeout=120)
        if database.returncode not in (0, 1):
            raise ValueError('MAKE_DATABASE_FAILED ' + database.stderr)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'make-db.txt'
            path.write_text(database.stdout, encoding='utf-8')
            graph = declaration_graph(path, project.as_posix())
        if not set(self.sources).issubset(graph):
            raise ValueError('UNSUPPORTED_PROJECT: mapped targets absent from Make database')
        declared = {t: sorted(graph[t]['dependencies']) for t in self.sources}
        directives = {p.relative_to(project).as_posix(): preprocessor_directives(p.read_text())
                      for p in sorted(project.rglob('*')) if p.is_file() and p.suffix in ('.c', '.h')}
        # A local include can have any extension. Use tracked contents so build
        # outputs cannot invalidate the cache when comparing clean snapshots.
        tracked = run(['git', 'ls-files', '-z', '--', '.'], project).split('\0')
        other_inputs = {
            name: hashlib.sha256((project / name).read_bytes()).hexdigest()
            for name in tracked if name and name != 'Makefile'
            and Path(name).suffix not in ('.c', '.h') and (project / name).is_file()
        }
        key = {'version': 'a06-configured-logical-directives-v2', 'directives': directives,
               'other_inputs': other_inputs,
               'makefile_sha256': hashlib.sha256((project / 'Makefile').read_bytes()).hexdigest(),
               'project': self.config, 'compiler': run([self.compiler, '--version'], project).splitlines()[0]}
        actual, reused, refreshed = {}, [], []
        for target, source in self.sources.items():
            if old and old.get('key') == key and target in old.get('actual', {}):
                actual[target] = list(old['actual'][target])
                reused.append(target)
            else:
                text = run([self.compiler, *self.flags, '-MM', '-MT', target, source], project)
                actual[target] = sorted({safe_path(x) for x in text.replace('\\\n', ' ').split(':', 1)[1].split()})
                refreshed.append(target)
        findings = []
        for target in actual:
            for kind, deps in [('MISSING', set(actual[target]) - set(declared[target])),
                               ('REDUNDANT', set(declared[target]) - set(actual[target]))]:
                findings.extend({'type': kind, 'target': target, 'dependency': dep} for dep in sorted(deps))
        current = {(f['type'], f['target'], f['dependency']) for f in findings}
        previous = {(f['type'], f['target'], f['dependency']) for f in old['findings']} if old else set()
        return {'schema_version': 'e8e10-1', 'profile': 'A06_EXPLICIT_C_MAKE_PROJECT_V1',
                'commit': run(['git', 'rev-parse', 'HEAD'], project).strip(), 'key': key,
                'actual': actual, 'declared': declared, 'findings': findings,
                'added': sorted(current - previous), 'resolved': sorted(previous - current),
                'unchanged': sorted(current & previous), 'reused': reused, 'refreshed': refreshed,
                'elapsed_s': time.monotonic() - started}

    def missing_handoff(self, project, report):
        if run(['git', 'status', '--porcelain', '--untracked-files=all'], project).strip():
            raise ValueError('DIRTY_WORKTREE')
        current = self.scan(project)
        if report.get('commit') != current['commit']:
            raise ValueError('STALE_REPORT')
        if any(report.get(k) != current[k] for k in ('schema_version', 'profile', 'key', 'actual', 'declared', 'findings')):
            raise ValueError('REPORT_MISMATCH')
        payload = {key: current[key] for key in ('schema_version', 'profile', 'commit', 'key')}
        payload['findings'] = [f for f in current['findings'] if f['type'] == 'MISSING']
        return payload

    def patch(self, project, report):
        return patch(project, report)

    def validate(self, project, patchfile, evidence):
        evidence.mkdir(parents=True)
        before = (project / 'Makefile').read_bytes()
        sandbox = evidence / 'sandbox'
        shutil.copytree(project, sandbox, ignore=shutil.ignore_patterns('.git', '*.o', 'app', '__pycache__'))
        run(['git', 'init', '-q', str(sandbox)], evidence)
        checks, error = {}, None
        try:
            run(['git', 'apply', '--check', str(patchfile.resolve())], sandbox, evidence / 'apply-check.log')
            run(['git', 'apply', str(patchfile.resolve())], sandbox, evidence / 'apply.log')
            checks['patch_applies'] = True
            run(self.config['clean'], sandbox, evidence / 'clean.log')
            run(self.config['build'], sandbox, evidence / 'build.log')
            checks['build'] = True
            run(self.config['test'], sandbox, evidence / 'test.log')
            checks['test'] = True
            target = sandbox / self.probe['target']
            previous_mtime = target.stat().st_mtime_ns
            time.sleep(1.1)
            header = sandbox / self.probe['path']
            replacement = self.probe.get('replace')
            data = header.read_bytes()
            if replacement:
                old, new = replacement['old'].encode(), replacement['new'].encode()
                if not old or old == new or data.count(old) != 1:
                    raise ValueError('HEADER_PROBE_REPLACEMENT must change exactly one match')
                header.write_bytes(data.replace(old, new))
            else:
                header.write_bytes(data + b'\n/* E13 rebuild probe */\n')
            run(self.config['build'], sandbox, evidence / 'incremental.log')
            checks['header_change'] = target.stat().st_mtime_ns > previous_mtime
            run(self.config['test'], sandbox, evidence / 'incremental-test.log')
            checks['incremental_test'] = True
        except (ValueError, OSError, KeyError, subprocess.TimeoutExpired) as exc:
            error = str(exc)
        accepted = len(checks) == 5 and all(checks.values()) and error is None
        if accepted:
            (project / 'Makefile').write_bytes((sandbox / 'Makefile').read_bytes())
        unchanged = (project / 'Makefile').read_bytes() == before
        verdict = {'accepted': accepted, 'checks': checks, 'error': error,
                   'source_unchanged': unchanged, 'rollback': not accepted and unchanged}
        (evidence / 'validation.json').write_text(json.dumps(verdict, indent=2) + '\n', encoding='utf-8')
        return verdict

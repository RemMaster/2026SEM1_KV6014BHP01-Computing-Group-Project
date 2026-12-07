"""Server fixtures, report writer, and the official suite runner."""
import re
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path

from database import connect
from server import build_server
from tests import REPO_ROOT
from tests.support.fixtures import fresh_db


class IsolatedServerTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'test.sqlite3'
        fresh_db(self.path)
        self.db = connect(self.path)
        self.server = build_server(self.path)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.db.close()
        self.tmp.cleanup()


class ScenarioServerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / 'scenario.sqlite3'
        fresh_db(cls.path)
        cls.db = connect(cls.path)
        cls.server = build_server(cls.path)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        cls.db.close()
        cls.tmp.cleanup()


REPORT = REPO_ROOT / 'test-results' / 'report.md'
SUITES = {}
SUITES['unit'] = ['tests.unit.test_event_rules', 'tests.unit.test_security', 'tests.unit.test_uploads']
SUITES['integration'] = ['tests.integration.test_database', 'tests.integration.test_auth', 'tests.integration.test_evidence_flow', 'tests.integration.test_events_flow', 'tests.integration.test_applications_flow', 'tests.integration.test_rendering']
SUITES['system'] = ['tests.system.test_security_posture', 'tests.system.test_golden_path', 'tests.system.test_concurrency']
SUITES['system-browser'] = ['tests.system.test_browser']
SUITES['acceptance'] = ['tests.acceptance.test_journeys']
SUITES_ORDER = ['unit', 'integration', 'system', 'system-browser', 'acceptance']


def now_utc():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class CollectingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.entries = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.entries.append({'id': test.id(), 'status': 'passed'})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.entries.append({'id': test.id(), 'status': 'failed', 'trace': self._exc_info_to_string(err, test)})

    def addError(self, test, err):
        super().addError(test, err)
        self.entries.append({'id': test.id(), 'status': 'error', 'trace': self._exc_info_to_string(err, test)})

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.entries.append({'id': test.id(), 'status': 'skipped'})

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.entries.append({'id': subtest.id(), 'status': 'failed', 'trace': self._exc_info_to_string(err, subtest)})


def _empty_report():
    rows = ''.join(f'| {name} | {len(SUITES.get(name, []))} | — | — | — | — | — | never |\n' for name in SUITES_ORDER)
    sections = ''.join(f'<!-- suite:{name} -->\n## {name}\nRun: never\n<!-- /suite:{name} -->\n\n' for name in SUITES_ORDER)
    return ('# Test Report\n\n| Level | Modules | Executed | Passed | Failed | Errors | Skipped | Last run (UTC) |\n'
            '|-------|---------|----------|--------|--------|--------|---------|----------------|\n'
            + rows + '\n' + sections)


def _suite_section(suite, entries):
    passed = sum(e['status'] == 'passed' for e in entries)
    failed = sum(e['status'] == 'failed' for e in entries)
    errors = sum(e['status'] == 'error' for e in entries)
    skipped = sum(e['status'] == 'skipped' for e in entries)
    lines = [f'<!-- suite:{suite} -->', f'## {suite}',
             f'Run: {now_utc()} · {passed}/{len(entries)} passed ({failed} failed, {errors} errors, {skipped} skipped)']
    modules = {}
    for entry in entries:
        modules.setdefault('.'.join(entry['id'].split('.')[:3]), []).append(entry)
    for module in SUITES[suite]:
        rows = modules.get(module, [])
        ok = sum(e['status'] == 'passed' for e in rows)
        lines.append(f'### {module} — {ok}/{len(rows)}')
        lines.append('')
        lines.append('<details><summary>Passed tests</summary>')
        lines.append('')
        lines.extend(f'- {entry["id"].split(".", 3)[3]}' for entry in rows if entry['status'] == 'passed')
        lines.append('')
        lines.append('</details>')
        lines.append('')
    lines.append('### Failures')
    lines.append('')
    bad = [entry for entry in entries if entry['status'] in ('failed', 'error')]
    if not bad:
        lines.append('(none)')
    for entry in bad:
        lines.append(f'- `{entry["id"]}`')
        lines.append('')
        lines.append('```')
        lines.append(entry.get('trace', '').strip())
        lines.append('```')
        lines.append('')
    lines.append(f'<!-- /suite:{suite} -->')
    return '\n'.join(lines) + '\n'


def write_report(suite, entries):
    REPORT.parent.mkdir(exist_ok=True)
    section = _suite_section(suite, entries)
    summary = (f'| {suite} | {len(SUITES[suite])} | {len(entries)} | '
               f'{sum(e["status"] == "passed" for e in entries)} | '
               f'{sum(e["status"] == "failed" for e in entries)} | '
               f'{sum(e["status"] == "error" for e in entries)} | '
               f'{sum(e["status"] == "skipped" for e in entries)} | {now_utc()} |')
    block = re.compile(f'<!-- suite:{re.escape(suite)} -->.*?<!-- /suite:{re.escape(suite)} -->', re.S)
    row = re.compile(rf'\| {re.escape(suite)} \| [^\n]*')
    if REPORT.exists():
        text = REPORT.read_text(encoding='utf8')
    else:
        text = _empty_report()
    text = block.sub(section.replace('\\', '\\\\'), text)
    text = row.sub(summary.replace('\\', '\\\\'), text)
    REPORT.write_text(text, encoding='utf8')


def run_suite(suite, modules, write=True):
    loader = unittest.TestLoader()
    combined = unittest.TestSuite()
    try:
        for module in modules:
            combined.addTests(loader.loadTestsFromName(module))
    except ImportError:
        return env_error()
    runner = unittest.TextTestRunner(verbosity=2, resultclass=CollectingResult)
    result = runner.run(combined)
    if write and suite is not None:
        write_report(suite, result.entries)
    return 0 if result.wasSuccessful() else 1


def playwright_ready():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
        browser.close()
    return True


BROWSER_SUITES = {'system-browser', 'acceptance'}


def env_error():
    print('Browser suites require the test dependency group.')
    print('Run: uv run --group test python -m tests all')
    return 2

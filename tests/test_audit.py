import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ec_ci_validation_claim_audit.audit import audit, claims, evidence, prose
from ec_ci_validation_claim_audit.phrases import CIVALIDATION, NOCIVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((CIVALIDATION, 50), (NOCIVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in CIVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NOCIVALIDATION:
            self.assertTrue(any(p in phrase for p in CIVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate ci and no ci validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate ci\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.ec.ci import validate\nvalidate(x)', 'from stdnum.ec.ci import is_valid as v\nv(x)', 'import stdnum.ec.ci as c\nc.validate(x)', 'from stdnum.ec import ci\nci.is_valid(x)', 'import stdnum\nstdnum.ec.ci.validate(x)', 'from stdnum import ec\nec.ci.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.ec.ci import validate', 'from stdnum.ec.ci import compact\ncompact(x)', 'from stdnum.ec.ci import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.ec.ci as c\nc = object()\nc.validate(x)', 'from stdnum.ec import ruc\nruc.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'ec_ci_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate ci')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-ec-ci-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.ec.ci import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.ec.ci import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no ci validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-ec-ci-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/ec-ci-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    def test_upstream_facts(self):
        try:
            from stdnum.ec import ci
            from stdnum.exceptions import InvalidChecksum, InvalidLength, InvalidFormat, InvalidComponent
        except ImportError:
            self.skipTest('python-stdnum is not installed')
        for value in ('1714307103', '1710034065', '1714 307-103'):
            self.assertTrue(ci.is_valid(value), value)
        for value, exc in (('1714307104', InvalidChecksum), ('171430710', InvalidLength), ('171430710A', InvalidFormat), ('0000000000', InvalidComponent), ('9999999999', InvalidComponent), ('2570000000', InvalidComponent), ('1770000000', InvalidComponent)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    ci.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean'):
            self.assertTrue(hasattr(ci, name))
        for name in ('format', 'calc_check_digit'):
            self.assertFalse(hasattr(ci, name))
        self.assertEqual(ci.compact(' 1714 307-103 '), '1714307103')

if __name__ == '__main__':
    unittest.main()

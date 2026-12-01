"""Run existing engine + SPARQL Guard and new LLM contract tests, record outcomes."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from run_nara_llm_benchmark import fixture_engine
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
with patch('sqlalchemy.create_engine', fixture_engine):
    import test_nara_llm
    import test_nara3
from app.config import settings
settings.nara_llm_enabled = False  # Never spend live quota in an offline regression run.
suite = unittest.TestSuite()
for module in (test_nara3, test_nara_llm):
    suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
sys.path.insert(0, str(ROOT / 'backend/tests'))
import test_sparql_guard
for test_fn in test_sparql_guard.ALL_TESTS:
    def check(fn=test_fn):
        assert fn(), fn.__name__
    suite.addTest(unittest.FunctionTestCase(check, description=test_fn.__name__))
import test_p0_transaction_integrity
suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(test_p0_transaction_integrity))
import test_gemini_provider
suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(test_gemini_provider))
result = unittest.TextTestRunner(verbosity=1).run(suite)
report = {'run': result.testsRun, 'failures': [(str(t), e) for t,e in result.failures],
          'errors': [(str(t), e) for t,e in result.errors], 'skipped': len(result.skipped)}
(ROOT / 'docs/nara/NARA_LLM_GEMINI_REGRESSION.json').write_text(json.dumps(report, indent=2), encoding='utf8')
sys.exit(not result.wasSuccessful())

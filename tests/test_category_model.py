"""Test portable model imports and the exact notebook-to-app artifact round trip."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from financeflow.data.database import Database
from financeflow.ml.demo_data import DEMO_EXAMPLES
from financeflow.ml.model import CategoryModel, FORMAT, LABELS, MAX_MODEL_BYTES, train
from financeflow.services.settings_service import SettingsService
from financeflow.services.suggestion_service import SuggestionService
from tools.build_kaggle_notebook import make_notebook

ROOT = Path(__file__).resolve().parents[1]


class ModelTests(unittest.TestCase):
    def test_expected_categories_in_five_languages(self):
        model = CategoryModel(train(DEMO_EXAMPLES))
        pairs = [('такси домой','transport'),('молоко и хлеб','food'),
                 ('лекарства в аптеке','health'),('cinema tickets','entertainment'),
                 ('kvartira ijarasi','housing'),('regalo para amigo','other'),
                 ('Wohnungsmiete','housing')]
        for note,category in pairs:
            with self.subTest(note=note):
                self.assertEqual(model.predict(note).category,category)

    def test_empty_and_unseen_notes_abstain(self):
        model = CategoryModel(train(DEMO_EXAMPLES))
        for text in ('','   ','12345','за и для','xyzzy quux',None):
            self.assertIsNone(model.predict(text))

    def test_json_roundtrip_preserves_predictions(self):
        data = train(DEMO_EXAMPLES)
        first,second = CategoryModel(data),CategoryModel(json.loads(json.dumps(data)))
        for row in DEMO_EXAMPLES:
            self.assertEqual(first.predict(row['note']),second.predict(row['note']))

    def test_invalid_models_are_rejected(self):
        data = train(DEMO_EXAMPLES)
        cases = [None,[],{},dict(data,format='pickle'),dict(data,counts=[]),
                 dict(data,documents={'food':1}),dict(data,provenance=[])]
        for invalid_count in (0,-1,True,1.5,float('nan')):
            broken = json.loads(json.dumps(data))
            broken['counts']['food']['молоко'] = invalid_count
            cases.append(broken)
        for invalid in cases:
            with self.assertRaises(ValueError):
                CategoryModel(invalid)

    def test_training_rejects_conflicting_and_missing_categories(self):
        with self.assertRaises(ValueError):
            train(DEMO_EXAMPLES+[{'category':'health','note':'такси до аэропорта'}])
        with self.assertRaises(ValueError):
            train([row for row in DEMO_EXAMPLES if row['category']!='other'])

    def test_notebook_is_generated_from_current_code(self):
        committed = json.loads((ROOT/'notebooks/FinanceFlow_Kaggle.ipynb').read_text(encoding='utf-8'))
        self.assertEqual(committed,make_notebook(ROOT))
        self.assertFalse(committed['metadata']['kaggle']['isGpuEnabled'])
        self.assertFalse(committed['metadata']['kaggle']['isInternetEnabled'])

    def test_notebook_executes_and_its_artifact_is_accepted_by_app(self):
        notebook = make_notebook(ROOT)
        old_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            namespace = {'__name__':'__main__'}
            try:
                os.chdir(folder)
                with contextlib.redirect_stdout(io.StringIO()):
                    for index,cell in enumerate(notebook['cells']):
                        if cell['cell_type']=='code':
                            exec(compile(''.join(cell['source']),f'notebook-cell-{index}','exec'),namespace)
            finally:
                os.chdir(old_cwd)
            output = folder/'financeflow-kaggle-output'
            path = output/'category-model.json'
            self.assertTrue(path.exists())
            metrics = json.loads((output/'metrics.json').read_text())
            self.assertEqual(metrics['evaluation_examples'],30)
            self.assertEqual(metrics['training_examples'],150)
            db = Database(folder/'test.db')
            db.initialize()
            settings = SettingsService(db.connection)
            service = SuggestionService(settings)
            service.import_model(path)
            self.assertTrue(service.imported)
            self.assertEqual(service.predict('такси домой').category,'transport')
            recreated = SuggestionService(settings)
            self.assertTrue(recreated.imported)
            self.assertEqual(recreated.predict('такси домой'),service.predict('такси домой'))
            settings.set('category_suggestions','0')
            self.assertIsNone(service.predict('такси домой'))
            service.reset()
            self.assertFalse(service.imported)
            db.close()

    def test_failed_import_preserves_current_model(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            db = Database(folder/'test.db')
            db.initialize()
            settings = SettingsService(db.connection)
            service = SuggestionService(settings)
            valid = folder/'valid.json'
            valid.write_text(json.dumps(train(DEMO_EXAMPLES)),encoding='utf-8')
            service.import_model(valid)
            original = settings.get('category_model')
            invalid = folder/'invalid.json'
            invalid.write_text('{"format":"not-a-model"}')
            with self.assertRaises(ValueError):
                service.import_model(invalid)
            self.assertEqual(settings.get('category_model'),original)
            self.assertTrue(service.imported)
            invalid.write_bytes(b'x'*(MAX_MODEL_BYTES+1))
            with self.assertRaises(ValueError):
                service.import_model(invalid)
            self.assertEqual(settings.get('category_model'),original)
            db.close()


if __name__=='__main__':
    unittest.main()

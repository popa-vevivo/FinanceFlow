"""Optional local suggestions; importing a model never sends financial data."""
import json
import logging
from pathlib import Path

from financeflow.ml.demo_data import DEMO_EXAMPLES
from financeflow.ml.model import CategoryModel, MAX_MODEL_BYTES, train

logger = logging.getLogger(__name__)


class SuggestionService:
    def __init__(self,settings):
        self.settings = settings
        self.imported = False
        self.model = None
        raw = settings.get('category_model','')
        if raw:
            try:
                self.model = CategoryModel(json.loads(raw))
                self.imported = True
            except (ValueError,TypeError,KeyError):
                logger.warning('Invalid saved category model; using demo model')
        if self.model is None:
            self.model = CategoryModel(train(DEMO_EXAMPLES))

    @property
    def enabled(self):
        return self.settings.get('category_suggestions','1')=='1'

    def predict(self,note):
        return self.model.predict(note) if self.enabled else None

    def import_model(self,path):
        with Path(path).open('rb') as stream:
            raw = stream.read(MAX_MODEL_BYTES+1)
        if len(raw)>MAX_MODEL_BYTES:
            raise ValueError('Model is too large')
        model = CategoryModel(json.loads(raw))
        self.settings.set('category_model',json.dumps(model.data,ensure_ascii=False))
        self.model, self.imported = model, True

    def reset(self):
        self.settings.set('category_model','')
        self.model, self.imported = CategoryModel(train(DEMO_EXAMPLES)),False

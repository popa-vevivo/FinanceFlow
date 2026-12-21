"""A small multinomial Naive Bayes model shared by the app and Kaggle notebook.

JSON contains counts, never executable Python or pickle objects. Suggestions are
optional and the user always chooses whether to apply them.
"""
from collections import Counter
from dataclasses import dataclass
import math
import re
import unicodedata

LABELS = ('food', 'transport', 'housing', 'entertainment', 'health', 'other')
FORMAT = 'financeflow-category-nb-v1'
MAX_MODEL_BYTES = 2_000_000
STOP_WORDS = set('за на в и с по для из оплата покупка the a an for and of to in '
                 'de del la el los las por para y un una der die das den für und im '
                 'von zu bir va uchun bilan'.split())


def tokens(text):
    text = unicodedata.normalize('NFKC', text.casefold()).replace('ё','е')
    words = re.findall(r'[^\W\d_]{2,64}',text[:2000],flags=re.UNICODE)
    return [word for word in words if word not in STOP_WORDS][:200]


def train(examples, *, provenance='synthetic-demo'):
    counts = {label:Counter() for label in LABELS}
    documents = dict.fromkeys(LABELS,0)
    seen = {}
    for row in examples:
        label, text = row['category'], row['note']
        if label not in LABELS or not isinstance(text,str):
            raise ValueError('Invalid training example')
        words = tokens(text)
        if not words:
            raise ValueError('Empty training note')
        normalized = ' '.join(words)
        if normalized in seen:
            if seen[normalized] != label:
                raise ValueError('Conflicting labels for identical notes')
            continue
        seen[normalized] = label
        documents[label] += 1
        counts[label].update(words)
    if any(value==0 for value in documents.values()):
        raise ValueError('Provide at least one example for every category')
    result = {'format':FORMAT,'provenance':str(provenance)[:120],
              'documents':documents,'counts':{label:dict(sorted(counts[label].items())) for label in LABELS}}
    CategoryModel(result)
    return result


@dataclass(frozen=True)
class Suggestion:
    category: str
    matched_words: int


class CategoryModel:
    def __init__(self,data):
        if not isinstance(data,dict) or data.get('format')!=FORMAT:
            raise ValueError('Unsupported model format')
        documents,counts = data.get('documents'),data.get('counts')
        if not isinstance(documents,dict) or set(documents)!=set(LABELS):
            raise ValueError('Invalid category list')
        if not isinstance(counts,dict) or set(counts)!=set(LABELS):
            raise ValueError('Invalid token counts')
        def positive(value):
            return type(value) is int and 0<value<=1_000_000_000
        vocabulary = set()
        for label in LABELS:
            if not positive(documents[label]) or not isinstance(counts[label],dict):
                raise ValueError('Invalid category counts')
            if not 1<=len(counts[label])<=10000:
                raise ValueError('Invalid vocabulary size')
            for token,count in counts[label].items():
                if not isinstance(token,str) or tokens(token)!=[token] or not positive(count):
                    raise ValueError('Invalid word count')
                vocabulary.add(token)
        if len(vocabulary)>20000:
            raise ValueError('Model vocabulary is too large')
        provenance = data.get('provenance','custom')
        if not isinstance(provenance,str) or len(provenance)>120:
            raise ValueError('Invalid provenance')
        self.data = {'format':FORMAT,'provenance':provenance,
                     'documents':{k:documents[k] for k in LABELS},
                     'counts':{k:dict(counts[k]) for k in LABELS}}
        self.vocabulary = frozenset(vocabulary)
        self.denominators = {label:sum(counts[label].values())+len(vocabulary) for label in LABELS}
        total = sum(documents.values())+len(LABELS)
        self.priors = {label:math.log((documents[label]+1)/total) for label in LABELS}

    def predict(self,text):
        if not isinstance(text,str):
            return None
        words = Counter(word for word in tokens(text) if word in self.vocabulary)
        if not words:
            return None
        scores = {}
        for label in LABELS:
            counts = self.data['counts'][label]
            scores[label] = self.priors[label]+sum(min(frequency,3)*math.log(
                (counts.get(word,0)+1)/self.denominators[label]) for word,frequency in words.items())
        ordered = sorted(scores,key=scores.get,reverse=True)
        # This is an abstention margin, not a calibrated confidence percentage.
        if scores[ordered[0]]-scores[ordered[1]]<math.log(1.8):
            return None
        return Suggestion(ordered[0],len(words))

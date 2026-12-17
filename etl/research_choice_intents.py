"""Small trained choice-intent model; used only with confirmed conversation options."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json, math, re
from research_data_store import normalize


def features(text):
    text=' '.join(re.findall(r'\w+',normalize(text)))[:240]
    words=text.split()
    values=[word for word in words for _ in range(5)]+[token for a,b in zip(words,words[1:]) for token in ['w:'+a+' '+b]*2]
    compact=' '+text+' '
    values+=['c:'+compact[i:i+n] for n in (3,4) for i in range(max(0,len(compact)-n+1))]
    return Counter(values)


@lru_cache(maxsize=1)
def model():
    return json.loads(Path(__file__).with_name('choice_intents_model.json').read_text(encoding='utf-8'))


def predict(text):
    data=model();scores={};items=features(text);size=data['vocabulary_size']
    for label,record in data['classes'].items():
        denominator=record['total']+size
        scores[label]=sum(count*math.log((record['counts'].get(token,0)+1)/denominator) for token,count in items.items())
    ordered=sorted(scores,key=scores.get,reverse=True)
    margin=scores[ordered[0]]-scores[ordered[1]]
    return (ordered[0] if margin>=data['minimum_margin'] else 'uncertain'),round(margin,3)

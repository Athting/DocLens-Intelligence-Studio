import hashlib
import math
import re
from collections import Counter

STOP = set("a an the is are was were of in on at to for from and or what which who how where when does did do it its this that with by as me tell about document page used use units unit".split())
FORMS = {"opened":"open","opening":"open","feeds":"feed","sends":"send","prioritised":"prioritise",
         "prioritized":"prioritise","regional":"region","percentage":"percent","reduction":"reduce",
         "reduced":"reduce","outages":"outage","operates":"operate","regions":"region"}
def words(text):
    return [FORMS.get(w,w) for w in re.findall(r"[\w]+", text.lower()) if w not in STOP]

def embed(text):
    v = [0.0] * 128
    for w, count in Counter(words(text)).items():
        h = hashlib.blake2b(w.encode(), digest_size=4).digest()
        v[int.from_bytes(h, "big") % 128] += 1 + math.log(count)
    norm = math.sqrt(sum(x*x for x in v)) or 1
    return [x/norm for x in v]

def retrieve(question, elements, k=8):
    q = Counter(words(question))
    v = embed(question)
    if not q:
        return []
    docs = [Counter(words(e.text)) for e in elements]
    df = Counter(w for d in docs for w in d)
    n = len(docs)
    ranked = []
    for e, d in zip(elements, docs):
        overlap = set(q) & set(d)
        if not overlap:
            continue
        lexical = sum(math.log(1 + (n-df[w]+0.5)/(df[w]+0.5)) * d[w]/(d[w]+1.2) for w in overlap)
        cosine = sum(a*b for a,b in zip(v,e.embedding))
        coverage = len(overlap)/len(q)
        ranked.append((lexical + 1.5*coverage + 0.25*cosine, e))
    return sorted(ranked, key=lambda x: x[0], reverse=True)[:k]

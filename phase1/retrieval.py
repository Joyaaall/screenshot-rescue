"""Small deterministic baselines; no model or network imports."""
import math
import re
from collections import Counter
from decimal import Decimal

# Currency markers are required: an arbitrary transaction ID is not an amount.
_AMOUNT = re.compile(r'(?:₹|\bINR\s*|\bRs\.?\s*)(\d+(?:,\d{3})*(?:\.\d{1,2})?)(?![\d.])', re.I)


def amount_candidates(query, texts):
    """Return None without a currency constraint, otherwise matching OCR IDs."""
    requested = {Decimal(x.replace(',', '')) for x in _AMOUNT.findall(query)}
    if not requested:
        return None
    return [key for key, text in texts.items()
            if requested.issubset({Decimal(x.replace(',', '')) for x in _AMOUNT.findall(text)})]


def fuse(rankings, allowed=None, k=60):
    """Reciprocal-rank fusion; each source contributes at most once per ID."""
    scores = Counter()
    allowed = None if allowed is None else set(allowed)
    for ranking in rankings:
        for rank, key in enumerate(dict.fromkeys(ranking), start=1):
            if allowed is None or key in allowed:
                scores[key] += 1 / (k + rank)
    return sorted(scores, key=lambda key: (-scores[key], key))


def metrics(positive_labels, results):
    """Hit@k and reciprocal rank over the predeclared positive queries only."""
    first = fifth = 0
    reciprocals = []
    for query in positive_labels:
        relevant = set(query['relevant_ids'])
        hits = [i for i, key in enumerate(results.get(query['id'], [])[:5], 1) if key in relevant]
        first += bool(hits and hits[0] == 1)
        fifth += bool(hits)
        reciprocals.append(1 / hits[0] if hits else 0)
    n = len(positive_labels)
    return {'queries': n, 'hits_at_1': first, 'hits_at_5': fifth,
            'hit_rate_at_5': fifth / n if n else 0,
            'mrr_at_5': sum(reciprocals) / n if n else 0}


def keyword_rank(query, texts):
    """BM25-style ranking of extracted OCR text; omit zero-score matches."""
    tokenize = lambda value: re.findall(r'\w+', value.casefold())
    documents = {key: tokenize(value) for key, value in texts.items()}
    terms = tokenize(query)
    count = len(documents)
    average = sum(map(len, documents.values())) / max(count, 1)
    scores = {}
    for key, words in documents.items():
        frequencies = Counter(words)
        score = 0.0
        for term in terms:
            df = sum(term in doc for doc in documents.values())
            inverse = math.log(1 + (count - df + 0.5) / (df + 0.5))
            tf = frequencies[term]
            denominator = tf + 1.2 * (0.25 + 0.75 * len(words) / max(average, 1))
            score += inverse * tf * 2.2 / denominator if tf else 0
        if score > 0:
            scores[key] = score
    return sorted(scores, key=lambda key: (-scores[key], key))

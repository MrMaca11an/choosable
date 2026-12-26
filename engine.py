import math
from collections import Counter

FIELDS = ('mood','minutes')
def recommend(catalog, answers, profile=None):
    profile = profile or {}
    excluded = set(answers.get('exclude', []))
    pantry = set(answers.get('pantry', []))
    rows = []
    for dish in catalog:
        ingredients = set(dish['ingredients'])
        if ingredients & excluded: continue
        if answers.get('mode') == 'cook' and dish['minutes'] > answers.get('max_minutes', 120): continue
        score = 3 * (dish['mood'] == answers.get('mood')) + min(3, profile.get(str(dish['id']), 0)) + len(ingredients & pantry)
        rows.append(dict(dish, score=score, missing=sorted(ingredients-pantry)))
    return sorted(rows, key=lambda x: (-x['score'], x['id']))

def next_question(catalog, answers):
    rows = recommend(catalog, answers)
    if not rows: return None
    if 'mode' not in answers:
        return {'key':'mode','options':['cook','delivery','ready']}
    candidates = []
    for key in FIELDS:
        if key in answers or (key == 'minutes' and ('max_minutes' in answers or answers['mode'] != 'cook')): continue
        values = [r[key] if key != 'minutes' else (15 if r[key]<=15 else 30 if r[key]<=30 else 60 if r[key]<=60 else 120) for r in rows]
        counts = Counter(values)
        entropy = -sum(n/len(values)*math.log2(n/len(values)) for n in counts.values())
        if entropy > 0: candidates.append((entropy, key, sorted(counts)))
    if candidates and len(rows)>3:
        _, key, options = max(candidates)
        return {'key':'max_minutes' if key=='minutes' else key,'options':options}
    if answers['mode']=='cook' and 'pantry' not in answers:
        return {'key':'pantry','options':sorted({i for r in rows[:8] for i in r['ingredients']})}
    return None

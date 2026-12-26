"""Explainable, deterministic conversational ranking independent of model availability."""
from collections import Counter
from math import log2, exp
from datetime import datetime, timezone
QUESTIONS={
 "mood":("Что сейчас откликается?", "Можно выбирать по ощущениям.",["сытное","лёгкое","уютное","яркое"]),
 "mode":("Как хочется получить ужин?", "Давай учитывать твои силы и время.",["cook","delivery","ready"]),
 "max_minutes":("Сколько времени есть на кухню?", "Учитываем всё время приготовления.",[15,30,45,60]),
 "wait":("Сколько готов ждать?", "Это пожелание, а не обещание доставки.",[15,30,60]),
 "effort":("Сколько сил хочется потратить?", "Выбирай так, как удобно именно сегодня.",[1,2,3]),
 "protein":("Что звучит аппетитнее?", "Если ничего не откликается, пропусти.",["мясо","рыба","растительное","яйца","сыр"]),
 "texture":("Какую текстуру хочется?", "Представь первый кусочек.",["хрустящее","нежное","сочное","свежее"]),
 "cost":("Какой бюджет на ингредиенты?", "Относительная оценка, без обещания цен.",[1,2,3]),
 "pantry":("Что уже есть дома?", "Выбери продукты или напиши через запятую.",[]),
}
HARD={"max_minutes","cost","effort"}
SOFT={"mood","protein","texture"}
def normalized(s):
    return str(s).casefold().strip().replace("ё","е")
ALIASES={
 "помидоры":"томаты","помидор":"томаты","томат":"томаты","яйцо":"яйца","макароны":"паста","спагетти":"паста","картошка":"картофель","лук репчатый":"лук","грибы":"шампиньоны","куриная грудка":"курица","куриное филе":"курица","перец болгарский":"перец","болгарский перец":"перец","гриб":"шампиньоны","бобы":"фасоль","пармиджано":"пармезан","зелень":"зеленый лук","салатные листья":"салат","филе лосося":"лосось"
}
GROUPS={
 "рыба":{"лосось","треска"},"мясо":{"говядина","курица","бекон","пельмени"},"молочное":{"молоко","сыр","пармезан","фета","моцарелла","сливочное масло","творог","йогурт","сметана"},"молочные продукты":{"молоко","сыр","пармезан","фета","моцарелла","сливочное масло","творог","йогурт","сметана"},"сыр":{"сыр","пармезан","фета","моцарелла"},"глютен":{"паста","лапша","булочка","тортилья","пита","мука","хлеб","тесто для пиццы","пельмени","соевый соус"},"соя":{"тофу","соевый соус","мисо-паста"},"кунжут":{"тахини"},"бобовые":{"нут","фасоль","горошек","тофу","мисо-паста","соевый соус"}}
def canonical(s):
    v=normalized(s);return ALIASES.get(v,v)
def expand(items):
    out=set()
    for x in items:
        k=canonical(x)
        out.add(k);out.update(canonical(y) for y in GROUPS.get(k,set()))
    return out
def ingredient_set(items):return {canonical(x) for x in items}
def rank(catalog, answers, profile=None):
    profile=profile or {}
    excluded=expand(profile.get("exclude",[])+(answers.get("exclude") or []))
    pantry=ingredient_set(answers.get("pantry") or [])
    disliked=expand(profile.get("dislike",[]))
    liked=expand(profile.get("like",[]))
    cooking=answers.get("mode") in ("cook",None)
    results=[]
    for d in catalog:
        ing=ingredient_set(d["ingredients"])
        if excluded & ing:continue
        if cooking and any(answers.get(k) is not None and d[v]>answers[k] for k,v in [("max_minutes","minutes"),("effort","effort"),("cost","cost")]):continue
        if d["id"] in (answers.get("rejected") or []):continue
        reasons=[];score=0.
        for k,w in [("mood",4),("protein",3),("texture",2)]:
            if answers.get(k)==d.get(k):score+=w; reasons.append({"mood":"Подходит по настроению","protein":"Подходит по вкусу","texture":"Та самая текстура"}[k])
        for k in ("cuisine","protein","texture","mood"):
            score+=max(-1.5,min(1.5,profile.get("weights",{}).get(k+":"+d[k],0)))
        score+=min(2,len(ing & liked)*.65)-min(4,len(ing & disliked)*2)
        missing=[x for x in d["ingredients"] if canonical(x) not in pantry]
        if cooking and pantry:
            score+=5*(len(ing & pantry)/len(ing))-.35*len(missing)
            if not missing:reasons.append("Все основные продукты уже есть")
            else:reasons.append(f"Есть {len(ing & pantry)} из {len(ing)} продуктов")
        if cooking: score-=d["minutes"]*.006
        if profile.get("last_choice")==d["id"]:score-=.4
        if not reasons:reasons.append("Вариант для сравнения")
        results.append(dict(d,score=round(score,4),missing=missing if pantry else None,reasons=reasons))
    return sorted(results,key=lambda x:(-x["score"],x["id"]))
recommend=rank
def entropy(rows,key):
    if not rows:return 0
    best=rows[0]["score"]
    counts=Counter()
    for r in rows:counts[r[key]]+=exp(max(-12,(r["score"]-best)/3))
    total=sum(counts.values())
    return -sum((n/total)*log2(n/total) for n in counts.values())
def next_question(catalog,answers,profile=None):
    rows=rank(catalog,answers,profile)
    if not rows or answers.get("finish"):return None
    if "mood" not in answers:key="mood"
    elif "mode" not in answers:key="mode"
    elif answers.get("mode")=="cook" and "max_minutes" not in answers:key="max_minutes"
    elif answers.get("mode") in ("delivery","ready") and "wait" not in answers:key="wait"
    elif answers.get("mode")=="cook" and "effort" not in answers:key="effort"
    else:
        # Select the most informative unresolved sensory axis. Ask no more than two.
        choices=[(entropy(rows,k),k) for k in ("protein","texture") if k not in answers]
        if choices and len(rows)>3 and sum(k in answers for k in ("protein","texture"))<1 and max(choices)[0]>.35:key=max(choices)[1]
        elif answers.get("mode")=="cook" and "cost" not in answers:key="cost"
        elif answers.get("mode")=="cook" and "pantry" not in answers:key="pantry"
        else:return None
    title,hint,opts=QUESTIONS[key]
    if key=="pantry":
        opts=[x for x,_ in Counter(i for r in rows[:12] for i in r["ingredients"]).most_common(16)]
    if key in SOFT:
        opts=[o for o in opts if any(r[key]==o for r in rows)] or opts
    return dict(key=key,title=title,hint=hint,options=opts)
def learn(profile,dish,kind):
    profile=dict(profile)
    # A selection is a weak signal; explicit feedback is stronger. No allergy inference.
    weights=dict(profile.get("weights",{}))
    factor={"choose":.20,"liked":.65,"disliked":-.45}[kind]
    for k in ("cuisine","protein","texture","mood"):
        key=k+":"+dish[k];weights[key]=round(max(-2,min(2,weights.get(key,0)*.97+factor)),3)
    profile["weights"]=weights
    if kind=="choose":profile["last_choice"]=dish["id"]
    return profile
def decision(catalog,answers,profile):
    rows=rank(catalog,answers,profile)
    q=next_question(catalog,answers,profile)
    return {"question":q,"results":rows[:3],"count":len(rows),"progress":min(0.95,len([k for k in answers if k in QUESTIONS])/8)}

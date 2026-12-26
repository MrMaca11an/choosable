"""Optional OpenRouter structured extraction, always validated; deterministic fallback."""
import json,os,re
from urllib.request import Request,urlopen
def parse_intent(text,answers):
    from api import Inputs
    current=dict(answers); t=text.casefold()
    for k,patterns in {
      "mood":{"сытное":("сытн","жирн","плотн"),"лёгкое":("легк","лёгк","свеж"),"уютное":("домашн","уютн","тепл"),"яркое":("необыч","остр","ярк")},
      "mode":{"delivery":("достав","заказать"),"cook":("готовить","приготов"),"ready":("готовое","готовую")},
      "protein":{"мясо":("мясо","курицу","говядин"),"рыба":("рыб","лосос"),"растительное":("без мяса","овощ"),"яйца":("яйца","омлет"),"сыр":("сыр",)},
    }.items():
        for val,words in patterns.items():
            if any(w in t for w in words):current[k]=val
    m=re.search(r"(\d{1,3})\s*(?:мин|minutes)",t)
    if m and 5<=int(m[1])<=180:current["max_minutes"]=int(m[1]);current.setdefault("mode","cook")
    if "покажи" in t or "варианты" in t:current["finish"]=True
    key=os.getenv("OPENROUTER_API_KEY")
    if key and os.getenv("OPENROUTER_MODEL"):
        try:
            request_data={"model":os.environ["OPENROUTER_MODEL"],"temperature":0,"max_tokens":300,"response_format":{"type":"json_object"},"messages":[{"role":"system","content":"Extract only explicitly stated dinner preferences. Return a JSON object with fields from this schema. Omit unknowns. Never change exclusions, invent ingredients or interpret allergies. "+json.dumps(Inputs.model_json_schema(),ensure_ascii=False)},{"role":"user","content":text}]}
            req=Request("https://openrouter.ai/api/v1/chat/completions",data=json.dumps(request_data).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
            with urlopen(req,timeout=8) as r: model=json.load(r)
            patch=Inputs.model_validate_json(model["choices"][0]["message"]["content"]).model_dump(exclude_unset=True)
            allowed={"mood","mode","max_minutes","wait","effort","protein","texture","cost","finish"}
            current.update({k:v for k,v in patch.items() if k in allowed and v is not None})
        except Exception:pass
    return Inputs.model_validate(current).model_dump(exclude_unset=True)

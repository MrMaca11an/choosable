import json
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel, Field
from engine import recommend, next_question

app = FastAPI(title='Choosable')
catalog = json.loads(Path(__file__).with_name('catalog.json').read_text(encoding='utf-8'))
class Decision(BaseModel):
    answers: dict = Field(default_factory=dict)
    profile: dict[str, int] = Field(default_factory=dict)
@app.post('/api/decision')
def decision(body: Decision):
    return {'question':next_question(catalog,body.answers),'results':recommend(catalog,body.answers,body.profile)[:3]}
@app.get('/health')
def health(): return {'status':'ok'}

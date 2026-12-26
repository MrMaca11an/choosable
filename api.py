import json, os, re, time
from collections import defaultdict,deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from pydantic import BaseModel, Field
import storage
from auth import telegram_id
from engine import decision,learn,QUESTIONS
ROOT=Path(__file__).resolve().parent
CATALOG=json.loads((ROOT/"catalog.json").read_text(encoding="utf-8"))
INGREDIENTS=json.loads((ROOT/"ingredients.json").read_text(encoding="utf-8"))
DISHES={d["id"]:d for d in CATALOG}
@asynccontextmanager
async def lifespan(app):
    storage.init();yield
app=FastAPI(title="Choosable",version="1.0.0",lifespan=lifespan)
origins=[x.strip() for x in os.getenv("CORS_ORIGINS","capacitor://localhost,http://localhost,https://localhost").split(",") if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=["GET","POST","PUT","DELETE"],allow_headers=["Authorization","Content-Type"])
rate=defaultdict(deque)
@app.middleware("http")
async def headers(request:Request,call_next):
    from starlette.responses import JSONResponse
    path=request.url.path
    if path.startswith("/api/auth/"):
        key=request.client.host if request.client else "unknown"; now=time.monotonic()
        if len(rate)>10000:
            for k in list(rate):
                if not rate[k] or now-rate[k][-1]>60:rate.pop(k,None)
        q=rate[key]
        while q and q[0]<now-60:q.popleft()
        if len(q)>=30:return JSONResponse({"detail":"Too many requests"},429)
        q.append(now)
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"]="default-src 'self'; img-src 'self' data: https://upload.wikimedia.org; script-src 'self' https://telegram.org; style-src 'self'; connect-src 'self'; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org; base-uri 'none'; object-src 'none'"
    if path.startswith("/api/"):response.headers["Cache-Control"]="no-store"
    return response
auth=HTTPBearer(auto_error=False)
def uid(credentials:HTTPAuthorizationCredentials=Depends(auth)):
    user=storage.authenticate(credentials.credentials) if credentials else None
    if not user:raise HTTPException(401,"Session expired")
    return user
class Telegram(BaseModel):init_data:str=Field(max_length=8192)
class Link(BaseModel):code:str=Field(min_length=12,max_length=64)
class Inputs(BaseModel):
    mood:Literal["сытное","лёгкое","уютное","яркое"]|None=None
    mode:Literal["cook","delivery","ready"]|None=None
    max_minutes:int|None=Field(default=None,ge=5,le=180)
    wait:int|None=Field(default=None,ge=5,le=180)
    effort:int|None=Field(default=None,ge=1,le=3)
    cost:int|None=Field(default=None,ge=1,le=3)
    protein:Literal["мясо","рыба","растительное","яйца","сыр"]|None=None
    texture:Literal["хрустящее","нежное","сочное","свежее"]|None=None
    pantry:list[str]|None=Field(default=None,max_length=80)
    rejected:list[str]|None=Field(default=None,max_length=50)
    finish:bool=False
class Profile(BaseModel):
    like:list[str]=Field(default_factory=list,max_length=80)
    dislike:list[str]=Field(default_factory=list,max_length=80)
    exclude:list[str]=Field(default_factory=list,max_length=80)
class Feedback(BaseModel):
    event_id:str=Field(min_length=8,max_length=100,pattern=r"^[a-zA-Z0-9_-]+$")
    dish_id:str
    kind:Literal["choose","liked","disliked"]
    answers:Inputs=Field(default_factory=Inputs)
class Intent(BaseModel):text:str=Field(min_length=1,max_length=500);answers:Inputs=Field(default_factory=Inputs)
def inputs(body):return body.model_dump(exclude_unset=True)
@app.get("/health")
def health():return {"status":"ok","dishes":len(CATALOG)}
@app.post("/api/auth/guest")
def guest():return {"token":storage.issue(storage.create_user())}
@app.post("/api/auth/telegram")
def telegram(body:Telegram):
    identity=telegram_id(body.init_data,os.getenv("TELEGRAM_BOT_TOKEN"))
    if not identity:raise HTTPException(401,"Telegram data invalid or expired")
    return {"token":storage.issue(storage.create_user(identity))}
@app.post("/api/auth/link")
def connect(body:Link):
    u=storage.claim(body.code)
    if not u:raise HTTPException(400,"Code invalid or expired")
    return {"token":storage.issue(u)}
@app.post("/api/link")
def link(user=Depends(uid)):return {"code":storage.link_code(user),"expires_in":300}
@app.get("/api/catalog")
def catalog():return {"dishes":CATALOG,"ingredients":INGREDIENTS}
@app.get("/api/profile")
def profile(user=Depends(uid)):return storage.profile(user)
@app.put("/api/profile")
def update(body:Profile,user=Depends(uid)):
    cleaned={k:list(dict.fromkeys(s.strip().lower()[:100] for s in v if s.strip())) for k,v in body.model_dump().items()}
    return storage.write_profile(user,cleaned)
@app.get("/api/journey")
def get_journey(user=Depends(uid)):return storage.journey(user)
@app.post("/api/decision")
def decide(body:Inputs,user=Depends(uid)):
    a=inputs(body);storage.save_journey(user,a)
    return decision(CATALOG,a,storage.profile(user))
@app.post("/api/feedback")
def feedback(body:Feedback,user=Depends(uid)):
    d=DISHES.get(body.dish_id)
    if not d:raise HTTPException(404,"Dish not found")
    return storage.record(user,body.event_id,body.kind,d,inputs(body.answers),learn)
@app.get("/api/history")
def history(user=Depends(uid)):return storage.history(user)
@app.get("/api/export")
def export(user=Depends(uid)):return {"profile":storage.profile(user),"history":storage.history(user,10000),"journey":storage.journey(user)}
@app.delete("/api/profile")
def delete(user=Depends(uid)):storage.delete(user);return {"deleted":True}
@app.post("/api/intent")
def intent(body:Intent,user=Depends(uid)):
    from intent import parse_intent
    a=parse_intent(body.text,inputs(body.answers))
    storage.save_journey(user,a)
    return {"answers":a,**decision(CATALOG,a,storage.profile(user))}
app.mount("/",StaticFiles(directory=ROOT/"web",html=True),name="web")

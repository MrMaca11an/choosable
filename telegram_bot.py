"""Polling bot: same decision and profile service as the Web/Mini App."""
import asyncio, os, uuid
from pathlib import Path
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, FSInputFile
import storage
from engine import decision, learn
from api import CATALOG, DISHES, ROOT
from intent import parse_intent
dp=Dispatcher()
LABELS={"cook":"Готовить дома","delivery":"Доставка","ready":"Купить готовое",1:"Минимум",2:"Средне",3:"Любой"}
EXAMPLES={"сытное":"burger","лёгкое":"greek-salad","уютное":"tomato-pasta","яркое":"ramen","cook":"shakshuka","delivery":"pizza","ready":"caprese","мясо":"bolognese","рыба":"salmon","растительное":"ratatouille","яйца":"omelette","сыр":"grilled-cheese","хрустящее":"falafel","нежное":"syrniki","сочное":"shakshuka","свежее":"greek-salad"}
def kb(rows):return InlineKeyboardMarkup(inline_keyboard=rows)
def b(t,d):return InlineKeyboardButton(text=t,callback_data=d)
def user(m):return storage.create_user(str(m.from_user.id))
def mini():
    url=os.getenv("PUBLIC_APP_URL","")
    return [[InlineKeyboardButton(text="Открыть визуальное приложение",web_app=WebAppInfo(url=url))]] if url.startswith("https://") else []
def dish_photo(d):
    media=d.get("media",{})
    path=ROOT/"web"/media.get("path","").lstrip("/")
    return FSInputFile(path) if path.is_file() else None
async def show(message,uid,a):
    storage.save_journey(uid,a)
    r=decision(CATALOG,a,storage.profile(uid)); q=r["question"]
    if q:
        if q["key"]=="pantry":
            await message.answer(q["title"]+"\nНапиши продукты через запятую.",reply_markup=kb([[b("Пропустить","skip:pantry")],[b("Показать варианты","finish")]]+mini()));return
        opts=q["options"]; rows=[]
        for i,v in enumerate(opts):
            caption=(str(v)+" мин") if q["key"] in ("wait","max_minutes") else str(LABELS.get(v,v))
            if q["key"]=="effort":caption={1:"Минимум усилий",2:"Можно готовить",3:"Хочу готовить долго"}[v]
            if q["key"]=="cost":caption={1:"Экономно",2:"Средний",3:"Любой бюджет"}[v]
            if q["key"] in ("mood","mode","protein","texture") and v in EXAMPLES:
                d=DISHES[EXAMPLES[v]];photo=dish_photo(d)
                if photo:
                    media=d["media"]
                    await message.answer_photo(photo,caption=(caption+" · "+d["name"]+"\nФото: "+media["author"]+" · "+media["license"]+"\n"+media["source"])[:1024],reply_markup=kb([[b("Выбрать "+caption,"answer:"+q["key"]+":"+str(i))]]))
            rows.append([b(caption,"answer:"+q["key"]+":"+str(i))])
        rows += [[b("Не знаю / пропустить","skip:"+q["key"])],[b("Показать варианты","finish")]]+mini()
        await message.answer(q["title"]+"\n"+q["hint"],reply_markup=kb(rows))
    elif not r["results"]:
        await message.answer("Нет точных совпадений. Попробуй начать новый подбор; исключения останутся.",reply_markup=kb([[b("Заново","restart")]]+mini()))
    else:
        for d in r["results"]:
            caption=d["name"]+" · "+str(d["minutes"])+" мин дома\n"+" · ".join(d["reasons"])
            if a.get("mode") in ("delivery","ready"):caption+="\nНаличие и время заказа не проверены."
            if d["missing"] is not None:caption+="\nДокупить: "+(", ".join(d["missing"]) or "ничего")
            photo=dish_photo(d)
            buttons=kb([[b("Выбрать","choose:"+d["id"]),b("Рецепт","recipe:"+d["id"])]])
            if photo:
                m=d["media"];await message.answer_photo(photo,caption=(caption+"\nФото: "+m["author"]+" · "+m["license"]+"\n"+m["source"])[:1024],reply_markup=buttons)
            else:await message.answer(caption,reply_markup=buttons)
        await message.answer("Какой вариант откликается?",reply_markup=kb([[b("Другие идеи","more"),b("Заново","restart")]]+mini()))
@dp.message(CommandStart())
@dp.message(Command("dinner"))
async def start(message:Message):
    if message.chat.type!="private":return
    await show(message,user(message),{})
@dp.message(Command("link"))
async def link(message:Message):
    if message.chat.type!="private":return
    parts=(message.text or "").split(maxsplit=1)
    if len(parts)==2:
        ok=storage.bind_telegram(parts[1].strip(),str(message.from_user.id))
        await message.answer("Профиль подключён!" if ok else "Код недействителен или профиль уже связан с другим Telegram.")
    else:
        code=storage.link_code(user(message))
        await message.answer("Одноразовый код для входа в приложение (5 минут):\n"+code)
@dp.message(Command("profile"))
async def profile_cmd(message:Message):
    if message.chat.type!="private":return
    p=storage.profile(user(message))
    await message.answer("Люблю: "+(", ".join(p["like"]) or "—")+"\nНе люблю: "+(", ".join(p["dislike"]) or "—")+"\nИсключения: "+(", ".join(p["exclude"]) or "—"),reply_markup=kb(mini()) if mini() else None)
@dp.message(Command("exclude"))
async def exclude_cmd(message:Message):
    if message.chat.type!="private":return
    parts=(message.text or "").split(maxsplit=1)
    if len(parts)<2:return await message.answer("Напиши /exclude грибы, лук (или /exclude — для очистки)")
    p=[] if parts[1].strip()=="—" else [s.strip().lower()[:100] for s in parts[1].split(",") if s.strip()][:80]
    storage.write_profile(user(message),{"exclude":p});await message.answer("Исключения сохранены. Проверяй полный состав продуктов при аллергии.")
@dp.callback_query(F.data)
async def callback(c:CallbackQuery):
    if not isinstance(c.message,Message) or c.message.chat.type!="private":return await c.answer()
    uid=user(c);a=storage.journey(uid); data=c.data
    q=decision(CATALOG,a,storage.profile(uid))["question"];await c.answer()
    if data.startswith(("answer:","skip:")):
        parts=data.split(":");key=parts[1]
        if not q or q["key"]!=key:return await c.message.answer("Этот вопрос уже пройден. Используй последний вопрос или /dinner.")
        if parts[0]=="skip":a[key]=None
        else:
            i=int(parts[2])
            if not 0<=i<len(q["options"]):return
            a[key]=q["options"][i]
    elif data=="restart":a={}
    elif data=="finish":a["finish"]=True
    elif data=="more":
        a["rejected"]=list(dict.fromkeys((a.get("rejected") or [])+[d["id"] for d in decision(CATALOG,a,storage.profile(uid))["results"]]))[:50];a["finish"]=True
    elif data.startswith(("recipe:","choose:","liked:","disliked:")):
        kind,did=data.split(":",1); d=DISHES.get(did)
        if not d:return
        if kind=="recipe":
            return await c.message.answer(d["name"]+"\n\n"+"\n".join(i["name"]+" — "+i["amount"] for i in d["items"])+"\n\n"+"\n".join(f"{i+1}. {x}" for i,x in enumerate(d["steps"])))
        storage.record(uid,str(c.id),kind,d,a,learn)
        return await c.message.answer("Ужин выбран: "+d["name"] if kind=="choose" else "Спасибо, запомнили!",reply_markup=kb([[b("Понравилось","liked:"+did),b("Не моё","disliked:"+did)],[b("Рецепт","recipe:"+did)]]+mini()) if kind=="choose" else None)
    else:return
    await show(c.message,uid,a)
@dp.message(F.text)
async def text(message:Message):
    if message.chat.type!="private":return
    uid=user(message);a=storage.journey(uid)
    q=decision(CATALOG,a,storage.profile(uid))["question"]
    t=(message.text or "")[:500]
    if q and q["key"]=="pantry":a["pantry"]=[s.strip().lower() for s in t.split(",") if s.strip()][:80]
    else:a=await asyncio.to_thread(parse_intent,t,a)
    await show(message,uid,a)
async def main():
    storage.init()
    await dp.start_polling(Bot(os.environ["TELEGRAM_BOT_TOKEN"]))
if __name__=="__main__":asyncio.run(main())

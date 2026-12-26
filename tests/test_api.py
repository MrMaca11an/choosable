import hashlib,hmac,json,os,tempfile,time,unittest
from urllib.parse import urlencode
from fastapi.testclient import TestClient
import storage
from api import app,CATALOG,INGREDIENTS,ROOT
from auth import telegram_id
class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();storage.SQLITE=cls.tmp.name+"/test.db"; storage.PG=False
        cls.context=TestClient(app);cls.c=cls.context.__enter__()
    @classmethod
    def tearDownClass(cls):
        cls.context.__exit__(None,None,None);cls.tmp.cleanup()
    def guest(self):return {"Authorization":"Bearer "+self.c.post("/api/auth/guest").json()["token"]}
    def test_private(self):self.assertEqual(self.c.get("/api/profile").status_code,401)
    def test_flow_link_and_delete(self):
        h=self.guest();other=self.guest()
        self.assertEqual(self.c.put("/api/profile",headers=h,json={"exclude":["грибы"]}).status_code,200)
        r=self.c.post("/api/decision",headers=h,json={"mood":"уютное","mode":"cook","max_minutes":30,"finish":True})
        self.assertEqual(r.status_code,200);self.assertTrue(r.json()["results"])
        d=r.json()["results"][0]
        event={"event_id":"1234567890","dish_id":d["id"],"kind":"choose","answers":{"mood":"уютное"}}
        first=self.c.post("/api/feedback",headers=h,json=event).json()
        self.assertEqual(first,self.c.post("/api/feedback",headers=h,json=event).json())
        self.assertEqual(len(self.c.get("/api/history",headers=h).json()),1)
        self.assertEqual(self.c.get("/api/history",headers=other).json(),[])
        code=self.c.post("/api/link",headers=h).json()["code"]
        token=self.c.post("/api/auth/link",json={"code":code}).json()["token"]
        self.assertEqual(self.c.post("/api/auth/link",json={"code":code}).status_code,400)
        linked={"Authorization":"Bearer "+token}
        self.assertEqual(self.c.get("/api/profile",headers=linked).json()["exclude"],["грибы"])
        self.assertEqual(self.c.delete("/api/profile",headers=h).status_code,200)
        self.assertEqual(self.c.get("/api/profile",headers=linked).status_code,401)
    def test_invalid_input(self):
        h=self.guest();self.assertEqual(self.c.post("/api/decision",headers=h,json={"max_minutes":-5}).status_code,422)
    def test_intent(self):
        h=self.guest();r=self.c.post("/api/intent",headers=h,json={"text":"приготовить сытное за 20 минут"})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()["answers"]["max_minutes"],20);self.assertEqual(r.json()["answers"]["mood"],"сытное")
    def test_telegram(self):
        token="test"; now=int(time.time());data={"auth_date":str(now),"user":json.dumps({"id":1234})}
        secret=hmac.new(b"WebAppData",token.encode(),hashlib.sha256).digest()
        data["hash"]=hmac.new(secret,"\n".join(f"{k}={v}" for k,v in sorted(data.items())).encode(),hashlib.sha256).hexdigest()
        raw=urlencode(data)
        self.assertEqual(telegram_id(raw,token,now),"1234")
        self.assertIsNone(telegram_id(raw,token,now+301))
        self.assertIsNone(telegram_id(raw,token+"x",now))
    def test_catalog_integrity(self):
        known={i["id"] for i in INGREDIENTS}
        self.assertGreaterEqual(len(CATALOG),30);self.assertEqual(len({d["id"] for d in CATALOG}),len(CATALOG))
        for d in CATALOG:
            self.assertTrue(set(d["ingredients"])<=known)
            self.assertTrue(d["steps"])
        for d in CATALOG+INGREDIENTS:
            if "media" not in d:continue
            media=d["media"];p=ROOT/"web"/media["path"].lstrip("/")
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),media["sha256"])
            self.assertTrue(media["license"]);self.assertTrue(media["source"])
    def test_static(self):
        self.assertEqual(self.c.get("/").status_code,200)
        self.assertEqual(self.c.get("/app.js").status_code,200)
        self.assertEqual(self.c.get("/manifest.webmanifest").status_code,200)

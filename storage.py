"""SQLite by default; PostgreSQL when DATABASE_URL is configured."""
import contextlib, json, os, secrets, hashlib, time
from pathlib import Path
DATABASE=os.getenv("DATABASE_URL","")
SQLITE=os.getenv("CHOOSABLE_DB",str(Path(__file__).with_name("choosable.db")))
PG=DATABASE.startswith(("postgresql://","postgres://"))
def digest(v):return hashlib.sha256(v.encode()).hexdigest()
def blank():return {"like":[],"dislike":[],"exclude":[],"weights":{}}
@contextlib.contextmanager
def connection():
    if PG:
        import psycopg
        c=psycopg.connect(DATABASE)
    else:
        import sqlite3
        c=sqlite3.connect(SQLITE,timeout=15)
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA busy_timeout=15000")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback();raise
    finally:c.close()
def run(c,q,args=()):
    return c.execute(q.replace("?", "%s") if PG else q,args)
def init():
    with connection() as c:
        if not PG:run(c,"PRAGMA journal_mode=WAL")
        for sql in [
          "CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, telegram TEXT UNIQUE, profile TEXT NOT NULL, created BIGINT NOT NULL)",
          "CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, uid TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires BIGINT NOT NULL)",
          "CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, uid TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, kind TEXT NOT NULL, dish TEXT NOT NULL, context TEXT NOT NULL, created BIGINT NOT NULL)",
          "CREATE TABLE IF NOT EXISTS links (code TEXT PRIMARY KEY, uid TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires BIGINT NOT NULL)",
          "CREATE TABLE IF NOT EXISTS journeys (uid TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, state TEXT NOT NULL)",
          "CREATE INDEX IF NOT EXISTS events_user_created ON events(uid,created)",
        ]:run(c,sql)
def create_user(telegram=None):
    with connection() as c:
        uid=secrets.token_hex(16)
        run(c,"INSERT INTO users VALUES (?,?,?,?) ON CONFLICT(telegram) DO NOTHING",(uid,telegram,json.dumps(blank()),int(time.time())))
        if telegram: uid=run(c,"SELECT id FROM users WHERE telegram=?",(telegram,)).fetchone()[0]
        return uid
def issue(uid):
    token=secrets.token_urlsafe(32)
    with connection() as c:
        run(c,"DELETE FROM sessions WHERE expires<?",(int(time.time()),))
        run(c,"INSERT INTO sessions VALUES (?,?,?)",(digest(token),uid,int(time.time())+30*86400))
    return token
def authenticate(token):
    with connection() as c:
        row=run(c,"SELECT uid FROM sessions WHERE token=? AND expires>?",(digest(token),int(time.time()))).fetchone()
        return row[0] if row else None
def profile(uid):
    with connection() as c:
        row=run(c,"SELECT profile FROM users WHERE id=?",(uid,)).fetchone()
        return json.loads(row[0]) if row else blank()
def write_profile(uid,patch):
    with connection() as c:
        if not PG:run(c,"BEGIN IMMEDIATE")
        row=run(c,"SELECT profile FROM users WHERE id=?"+(" FOR UPDATE" if PG else ""),(uid,)).fetchone()
        p=json.loads(row[0]);p.update(patch)
        run(c,"UPDATE users SET profile=? WHERE id=?",(json.dumps(p,ensure_ascii=False),uid)); return p
def record(uid,eid,kind,dish,context,learn):
    with connection() as c:
        if not PG:run(c,"BEGIN IMMEDIATE")
        row=run(c,"SELECT profile FROM users WHERE id=?"+(" FOR UPDATE" if PG else ""),(uid,)).fetchone()
        p=json.loads(row[0])
        inserted=run(c,"INSERT INTO events VALUES (?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",(uid+":"+eid,uid,kind,dish["id"],json.dumps(context,ensure_ascii=False),int(time.time()))).rowcount
        if inserted:p=learn(p,dish,kind);run(c,"UPDATE users SET profile=? WHERE id=?",(json.dumps(p,ensure_ascii=False),uid))
        return p
def history(uid,limit=100):
    with connection() as c:
        return [dict(id=r[0],kind=r[1],dish=r[2],context=json.loads(r[3]),created=r[4]) for r in run(c,"SELECT id,kind,dish,context,created FROM events WHERE uid=? ORDER BY created DESC LIMIT ?",(uid,limit)).fetchall()]
def save_journey(uid,state):
    with connection() as c:run(c,"INSERT INTO journeys VALUES (?,?) ON CONFLICT(uid) DO UPDATE SET state=excluded.state",(uid,json.dumps(state,ensure_ascii=False)))
def journey(uid):
    with connection() as c:
        row=run(c,"SELECT state FROM journeys WHERE uid=?",(uid,)).fetchone();return json.loads(row[0]) if row else {}
def link_code(uid):
    code=secrets.token_urlsafe(12)
    with connection() as c:
        run(c,"DELETE FROM links WHERE expires<? OR uid=?",(int(time.time()),uid))
        run(c,"INSERT INTO links VALUES (?,?,?)",(digest(code),uid,int(time.time())+300))
    return code
def claim(code):
    with connection() as c:
        if not PG:run(c,"BEGIN IMMEDIATE")
        row=run(c,"SELECT uid FROM links WHERE code=? AND expires>?"+(" FOR UPDATE" if PG else ""),(digest(code),int(time.time()))).fetchone()
        if not row:return None
        run(c,"DELETE FROM links WHERE code=?",(digest(code),));return row[0]
def delete(uid):
    with connection() as c:run(c,"DELETE FROM users WHERE id=?",(uid,))
def bind_telegram(code, telegram):
    """Bind the verified Telegram sender to a profile via single-use code.
    Existing Telegram account association is replaced; other profiles are retained.
    """
    with connection() as c:
        if not PG:run(c,"BEGIN IMMEDIATE")
        row=run(c,"SELECT uid FROM links WHERE code=? AND expires>?"+(" FOR UPDATE" if PG else ""),(digest(code),int(time.time()))).fetchone()
        if not row:return False
        target=row[0]
        existing=run(c,"SELECT telegram FROM users WHERE id=?"+(" FOR UPDATE" if PG else ""),(target,)).fetchone()
        if not existing or existing[0] not in (None,telegram):return False
        run(c,"DELETE FROM links WHERE code=?",(digest(code),))
        run(c,"UPDATE users SET telegram=NULL WHERE telegram=? AND id<>?",(telegram,target))
        run(c,"UPDATE users SET telegram=? WHERE id=?",(telegram,target))
        return True

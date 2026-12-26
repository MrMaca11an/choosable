"""Telegram's first-party HMAC validation, with a strict freshness window."""
import hashlib,hmac,json,time
from urllib.parse import parse_qsl
def telegram_id(init_data, token, now=None):
    if not init_data or not token or len(init_data)>8192:return None
    try:
        pairs=parse_qsl(init_data,strict_parsing=True,keep_blank_values=True)
        data=dict(pairs)
        if len(data)!=len(pairs):return None
        provided=data.pop("hash")
        check="\n".join(f"{k}={v}" for k,v in sorted(data.items()))
        secret=hmac.new(b"WebAppData",token.encode(),hashlib.sha256).digest()
        expected=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected,provided):return None
        age=(time.time() if now is None else now)-int(data["auth_date"])
        if not -30<=age<=300:return None
        uid=json.loads(data["user"])["id"]
        return str(uid) if type(uid) is int and 0<uid<2**63 else None
    except (ValueError,KeyError,TypeError,AttributeError):return None

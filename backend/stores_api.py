import os, sqlite3, json, random, secrets, re
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
IS_PG = DATABASE_URL.startswith("postgres")
DB = Path(__file__).parent / "angaza.db"

def q(sql): return sql.replace("?", "%s") if IS_PG else sql
def get_conn():
    if IS_PG:
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(DATABASE_URL, row_factory=dict_row)
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

app = FastAPI(title="ANGAZA Full API", version="3.1.0")
# AUTH_V1: ufunguo mmoja wa wafanyakazi (suluhisho la muda)
def key_ok(key: str) -> bool:
    admin = os.getenv("ANGAZA_ADMIN_KEY", "").strip()
    return len(admin) >= 16 and secrets.compare_digest(key.encode(), admin.encode())

PUBLIC_GET = re.compile(r"/api/v1/(health|push/vapid-public-key|stores(/[^/]+)?)")
PUBLIC_POST = {"/api/v1/orders", "/api/v1/push/subscribe", "/api/v1/sms/webhook", "/api/v1/ai/translate"}

@app.middleware("http")
async def staff_guard(request: Request, call_next):
    m, p = request.method, request.url.path
    public = (m == "OPTIONS" or not p.startswith("/api/") or p.startswith(("/api/v1/owner/", "/api/v1/profile/"))
              or (m == "GET" and PUBLIC_GET.fullmatch(p))
              or (m == "POST" and p in PUBLIC_POST))
    if not public and not key_ok(request.headers.get("X-Admin-Key", "")):
        return JSONResponse({"detail": "staff_key_required"}, status_code=401)
    return await call_next(request)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def ensure_booking_col():
    c = get_conn()
    try:
        if IS_PG:
            c.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS booking_json TEXT")
        else:
            cols = [r[1] for r in c.execute("PRAGMA table_info(orders)").fetchall()]
            if "booking_json" not in cols:
                c.execute("ALTER TABLE orders ADD COLUMN booking_json TEXT")
        c.commit()
    except Exception:
        pass
    finally:
        c.close()

def init_db():
    c = get_conn()
    if IS_PG:
        c.execute("""CREATE TABLE IF NOT EXISTS stores (
          id TEXT PRIMARY KEY, market TEXT, ini TEXT, name TEXT, city TEXT,
          cat_sw TEXT, cat_en TEXT, cat_zh TEXT, rating REAL, viewers INTEGER,
          live INTEGER, wholesale INTEGER, phone TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS products (
          id SERIAL PRIMARY KEY, store_id TEXT, shelf_idx INTEGER,
          name_sw TEXT, name_en TEXT, name_zh TEXT, price INTEGER, cny INTEGER,
          stock INTEGER, img TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS orders (
          id TEXT PRIMARY KEY, store_id TEXT, items_json TEXT, total INTEGER,
          payment TEXT, phone TEXT, booking_json TEXT, status TEXT, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS push_subscriptions (
          endpoint TEXT PRIMARY KEY, store_id TEXT, phone TEXT, sub_json TEXT, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS devices (
          id TEXT PRIMARY KEY, store_id TEXT, name TEXT, slot INTEGER,
          stream_url TEXT, token TEXT, wifi_ssid TEXT, status TEXT, last_seen TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS live_state (
          store_id TEXT PRIMARY KEY, cam INTEGER, pinned_json TEXT, updated_at TEXT)""")
    else:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS stores (
          id TEXT PRIMARY KEY, market TEXT, ini TEXT, name TEXT, city TEXT,
          cat_sw TEXT, cat_en TEXT, cat_zh TEXT, rating REAL, viewers INTEGER,
          live INTEGER, wholesale INTEGER, phone TEXT);
        CREATE TABLE IF NOT EXISTS products (
          id INTEGER PRIMARY KEY AUTOINCREMENT, store_id TEXT, shelf_idx INTEGER,
          name_sw TEXT, name_en TEXT, name_zh TEXT, price INTEGER, cny INTEGER,
          stock INTEGER, img TEXT);
        CREATE TABLE IF NOT EXISTS orders (
          id TEXT PRIMARY KEY, store_id TEXT, items_json TEXT, total INTEGER,
          payment TEXT, phone TEXT, booking_json TEXT, status TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS push_subscriptions (
          endpoint TEXT PRIMARY KEY, store_id TEXT, phone TEXT, sub_json TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS devices (
          id TEXT PRIMARY KEY, store_id TEXT, name TEXT, slot INTEGER,
          stream_url TEXT, token TEXT, wifi_ssid TEXT, status TEXT, last_seen TEXT);
        CREATE TABLE IF NOT EXISTS live_state (
          store_id TEXT PRIMARY KEY, cam INTEGER, pinned_json TEXT, updated_at TEXT);
        """)
    cnt = c.execute("SELECT COUNT(*) AS n FROM stores").fetchone()
    n = cnt["n"] if isinstance(cnt, dict) else cnt[0]
    if n == 0:
        seeds = [
          ("mama-asha","tz","MA","Duka la Mama Asha","Kariakoo","Vyakula","Food","食品杂货",4.9,234,1,0,"255712345678"),
          ("duka-ujenzi","tz","DU","Duka la Ujenzi","Mwenge","Ujenzi","Construction","建材五金",4.7,156,1,0,"255712345679"),
          ("boutique-zara","tz","BZ","Boutique Zara","Kinondoni","Boutique","Fashion","时尚服饰",4.8,0,0,0,"255712345680"),
          ("jirani-market","tz","JM","Jirani Market","Kariakoo","Vyakula","Food","食品杂货",4.7,98,1,0,"255712345681"),
          ("pharmacy-plus","tz","PP","Pharmacy Plus","Kariakoo","Dawa","Medicine","医药健康",4.6,120,1,0,"255712345682"),
          ("guangzhou-textiles","cn","GZ","Guangzhou Textiles","Guangzhou","Boutique","Fashion","时尚服饰",4.8,512,1,1,"255712345683"),
          ("shenzhen-electronics","cn","SZ","Shenzhen Electronics","Shenzhen","Electronics","Electronics","电子产品",4.7,320,1,1,"255712345684"),
          ("yiwu-home","cn","YW","Yiwu Home","Yiwu","Nyumbani","Home","家居日用",4.6,189,1,1,"255712345685"),
          ("foshan-hardware","cn","FB","Foshan Build Co","Foshan","Ujenzi","Construction","建材五金",4.7,210,1,1,"255712345686"),
        ]
        c.cursor().executemany(q("INSERT INTO stores VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)"), seeds)
        prods = [
          ("mama-asha",0,"Mafuta ya Alizeti 3L","Sunflower Oil 3L","葵花籽油 3L",19500,0,22,""),
          ("mama-asha",1,"Sukari 1kg","Sugar 1kg","白糖 1kg",3200,0,60,""),
          ("duka-ujenzi",0,"Saruji ya Twiga 50kg","Twiga Cement 50kg","Twiga水泥 50kg",18500,0,120,""),
          ("boutique-zara",0,"Gauni la kitenge","Kitenge Dress","Kitenge连衣裙",45000,0,12,""),
          ("jirani-market",0,"Mchele wa Mbeya 25kg","Mbeya Rice 25kg","Mbeya大米 25kg",60000,0,20,""),
          ("pharmacy-plus",0,"Panadol 500mg (10)","Panadol 500mg (10)","Panadol 500mg (10片)",3000,0,80,""),
          ("guangzhou-textiles",0,"T-shirt za pamba (50)","Cotton T-Shirts (50)","纯棉T恤 (50件)",43200,120,50,""),
          ("shenzhen-electronics",0,"Power bank 20,000mAh (20)","Power Bank 20,000mAh (20)","20,000mAh充电宝 (20个)",32400,90,30,""),
          ("yiwu-home",0,"Seti ya sufuria (10)","Cookware Set (10)","厨具10件套",54000,150,20,""),
          ("foshan-hardware",0,"PVC pipes (100)","PVC Pipes (100)","PVC管 (100根)",46800,130,30,""),
        ]
        c.cursor().executemany(q("INSERT INTO products (store_id,shelf_idx,name_sw,name_en,name_zh,price,cny,stock,img) VALUES (?,?,?,?,?,?,?,?,?)"), prods)
    c.commit(); c.close()

init_db()
ensure_booking_col()


class DeviceIn(BaseModel):
    store_id: str
    name: str
    slot: int = 0
    stream_url: str = ""
    wifi_ssid: str = ""
    token: str = ""

class DevicePairIn(BaseModel):
    store_id: str
    device_id: str = ""
    token: str = ""
    wifi_ssid: str = ""
    wifi_pass: str = ""

class OrderItem(BaseModel):
    store_id: str
    items: list
    total: int
    payment: str
    phone: str = ""
    booking: dict | None = None

class ProductIn(BaseModel):
    store_id: str
    shelf_idx: int = 0
    name_sw: str
    name_en: str = ""
    name_zh: str = ""
    price: int
    cny: int = 0
    stock: int = 10
    img: str = ""

def rows_to_dicts(rows):
    return [dict(r) for r in rows]

@app.get("/api/v1/auth/check")
def auth_check():
    return {"ok": True}

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "db": "postgres" if IS_PG else "sqlite", "time": datetime.now(timezone.utc).isoformat()}

@app.get("/api/v1/stores")
def list_stores(market: str | None = None, live: bool | None = None, qstr: str | None = None):
    c = get_conn()
    sql = "SELECT * FROM stores WHERE 1=1"; args = []
    if market in ("tz","cn"): sql += " AND market=?"; args.append(market)
    if live is not None: sql += " AND live=?"; args.append(1 if live else 0)
    rows = rows_to_dicts(c.execute(q(sql), args).fetchall())
    c.close()
    ql = (qstr or "").strip().lower()
    if ql:
        rows = [s for s in rows if ql in (s["name"]+" "+s["city"]+" "+s["cat_sw"]+" "+s["cat_en"]).lower()]
    return {"count": len(rows), "items": rows}

@app.get("/api/v1/stores/{store_id}")
def get_store(store_id: str):
    c = get_conn()
    st = c.execute(q("SELECT * FROM stores WHERE id=?"), (store_id,)).fetchone()
    if not st: c.close(); raise HTTPException(404, "not_found")
    prods = rows_to_dicts(c.execute(q("SELECT * FROM products WHERE store_id=?"), (store_id,)).fetchall())
    c.close()
    return {"store": dict(st), "products": prods}

@app.post("/api/v1/products")
def add_product(p: ProductIn):
    c = get_conn()
    cur = c.execute(
      q("INSERT INTO products (store_id,shelf_idx,name_sw,name_en,name_zh,price,cny,stock,img) VALUES (?,?,?,?,?,?,?,?,?)"),
      (p.store_id, p.shelf_idx, p.name_sw, p.name_en or p.name_sw, p.name_zh or p.name_sw, p.price, p.cny, p.stock, p.img)
    )
    c.commit()
    pid = cur.lastrowid if not IS_PG else c.execute("SELECT LASTVAL() AS id").fetchone()["id"]
    c.close()
    return {"id": pid, "ok": True}

@app.patch("/api/v1/products/{pid}")
def update_product(pid: int, price: int | None = None, stock: int | None = None):
    c = get_conn()
    if price is not None: c.execute(q("UPDATE products SET price=? WHERE id=?"), (price, pid))
    if stock is not None: c.execute(q("UPDATE products SET stock=? WHERE id=?"), (stock, pid))
    c.commit(); c.close()
    return {"ok": True}

@app.patch("/api/v1/stores/{store_id}/live")
def toggle_live(store_id: str, live: int = 1):
    c = get_conn()
    c.execute(q("UPDATE stores SET live=? WHERE id=?"), (1 if live else 0, store_id))
    c.commit(); c.close()
    return {"store_id": store_id, "live": bool(live)}

@app.post("/api/v1/orders")
def create_order(o: OrderItem):
    total = 0
    for it in o.items:
        ok = isinstance(it, dict)
        qty = it.get("qty") if ok else None
        price = it.get("price") if ok else None
        if type(qty) is not int or not 1 <= qty <= 1000 or type(price) not in (int, float) or price < 0:
            raise HTTPException(400, "bad_item")
        total += qty * price
    if not o.items or total != o.total:
        raise HTTPException(400, "bad_total")
    c = get_conn()
    for it in o.items:
        name = it.get("name")
        if not it.get("pid") and name:
            row = c.execute(q("SELECT id, price FROM products WHERE store_id=? AND cny=0 AND (name_sw=? OR name_en=? OR name_zh=?)"), (o.store_id, name, name, name)).fetchone()
            if row:
                if it["price"] < row["price"]:
                    c.close(); raise HTTPException(409, "price_changed")
                it["pid"] = row["id"]
        if it.get("pid"):
            row = c.execute(q("SELECT stock FROM products WHERE id=?"), (it["pid"],)).fetchone()
            if row:
                cur_stock = row["stock"]
                if cur_stock < it.get("qty", 1):
                    c.close(); raise HTTPException(409, f"out_of_stock:{it.get('name','')}")
                c.execute(q("UPDATE products SET stock=? WHERE id=?"), (max(0, cur_stock - it.get("qty",1)), it["pid"]))
    oid = "ORD-" + secrets.token_hex(4).upper()
    now = datetime.now(timezone.utc).isoformat()
    c.execute(
      q("INSERT INTO orders (id,store_id,items_json,total,payment,phone,booking_json,status,created_at) VALUES (?,?,?,?,?,?,?,?,?)"),
      (oid, o.store_id, json.dumps(o.items), o.total, o.payment, o.phone, json.dumps(o.booking) if o.booking else None, "confirmed", now)
    )
    c.commit(); c.close()
    return {"id": oid, "status": "confirmed", "created_at": now}

@app.get("/api/v1/orders")
def list_orders(store_id: str | None = None, status: str | None = None):
    c = get_conn()
    sql = "SELECT * FROM orders WHERE 1=1"; args = []
    if store_id: sql += " AND store_id=?"; args.append(store_id)
    if status: sql += " AND status=?"; args.append(status)
    rows = rows_to_dicts(c.execute(q(sql + " ORDER BY created_at DESC"), args).fetchall())
    c.close()
    for r in rows:
        r["items"] = json.loads(r.pop("items_json"))
        bj = r.pop("booking_json", None)
        r["booking"] = json.loads(bj) if bj else None
    return {"count": len(rows), "items": rows}

@app.get("/api/v1/orders/{order_id}")
def get_order(order_id: str):
    c = get_conn()
    r = c.execute(q("SELECT * FROM orders WHERE id=?"), (order_id,)).fetchone()
    c.close()
    if not r: raise HTTPException(404, "not_found")
    d = dict(r); d["items"] = json.loads(d.pop("items_json")); bj = d.pop("booking_json", None); d["booking"] = json.loads(bj) if bj else None; return d

@app.patch("/api/v1/orders/{order_id}")
def update_order(order_id: str, status: str):
    allowed = {"confirmed","packing","ready","completed","cancelled"}
    if status not in allowed: raise HTTPException(400, "bad_status")
    c = get_conn()
    c.execute(q("UPDATE orders SET status=? WHERE id=?"), (status, order_id))
    c.commit(); c.close()
    return {"id": order_id, "status": status}


# DEVICES_API_V1
def _gen_dev_token():
    import secrets
    return "ANG-" + secrets.token_hex(3).upper() + "-" + str(random.randint(1000,9999))

@app.get("/api/v1/devices")
def list_devices(store_id: str | None = None):
    c = get_conn()
    if store_id:
        rows = rows_to_dicts(c.execute(q("SELECT * FROM devices WHERE store_id=? ORDER BY slot ASC"), (store_id,)).fetchall())
    else:
        rows = rows_to_dicts(c.execute(q("SELECT * FROM devices ORDER BY store_id, slot ASC")).fetchall())
    c.close()
    return {"count": len(rows), "items": rows}

@app.post("/api/v1/devices")
def add_device(d: DeviceIn):
    did = "DEV-" + str(random.randint(1000,9999))
    tok = (d.token or "").strip() or _gen_dev_token()
    now = datetime.now(timezone.utc).isoformat()
    c = get_conn()
    c.execute(
      q("INSERT INTO devices (id,store_id,name,slot,stream_url,token,wifi_ssid,status,last_seen) VALUES (?,?,?,?,?,?,?,?,?)"),
      (did, d.store_id, d.name, d.slot, d.stream_url, tok, d.wifi_ssid, "paired", now)
    )
    c.commit(); c.close()
    return {"id": did, "token": tok, "status": "paired", "ok": True}

@app.post("/api/v1/devices/pair")
def pair_device(pair: DevicePairIn):
    now = datetime.now(timezone.utc).isoformat()
    c = get_conn()
    row = None
    if pair.device_id:
        row = c.execute(q("SELECT * FROM devices WHERE id=?"), (pair.device_id,)).fetchone()
    elif pair.token:
        row = c.execute(q("SELECT * FROM devices WHERE token=?"), (pair.token,)).fetchone()
    if not row:
        c.close(); raise HTTPException(404, "device_not_found")
    dev_id = row["id"]
    ssid = pair.wifi_ssid or row["wifi_ssid"] or ""
    c.execute(q("UPDATE devices SET status=?, wifi_ssid=?, last_seen=? WHERE id=?"), ("online", ssid, now, dev_id))
    c.commit(); c.close()
    return {"id": dev_id, "status": "online", "wifi_ssid": ssid, "last_seen": now, "ok": True}

@app.patch("/api/v1/devices/{device_id}")
def update_device(device_id: str, stream_url: str | None = None, status: str | None = None, slot: int | None = None, name: str | None = None):
    now = datetime.now(timezone.utc).isoformat()
    c = get_conn()
    if name is not None: c.execute(q("UPDATE devices SET name=? WHERE id=?"), (name, device_id))
    if stream_url is not None: c.execute(q("UPDATE devices SET stream_url=? WHERE id=?"), (stream_url, device_id))
    if status is not None: c.execute(q("UPDATE devices SET status=?, last_seen=? WHERE id=?"), (status, now, device_id))
    if slot is not None: c.execute(q("UPDATE devices SET slot=? WHERE id=?"), (slot, device_id))
    c.commit(); c.close()
    return {"ok": True, "id": device_id}

@app.delete("/api/v1/devices/{device_id}")
def delete_device(device_id: str):
    c = get_conn()
    c.execute(q("DELETE FROM devices WHERE id=?"), (device_id,))
    c.commit(); c.close()
    return {"ok": True, "deleted": device_id}


# BATCH2B_API_V1: M-Pesa STK Push, WhatsApp Cloud, SMS Fallback
class StkPushIn(BaseModel):
    order_id: str = ""
    store_id: str
    phone: str
    amount: int
    account_ref: str = ""

class WhatsAppIn(BaseModel):
    to: str
    message: str
    order_id: str = ""

class SmsIn(BaseModel):
    from_phone: str
    text: str

@app.post("/api/v1/payments/stkpush")
def mpesa_stk_push(req: StkPushIn):
    # Sandbox/Mock structure: Daraja API integration point
    import secrets
    checkout_id = "ws_CO_" + secrets.token_hex(6).upper()
    phone = (req.phone or "").strip()
    if len(phone) < 9:
        raise HTTPException(400, "bad_phone")
    # Kama DARAJA_CONSUMER_KEY ipo kwenye env, hapa ndipo unapoitaji Daraja STK Push
    return {
        "ok": True,
        "mode": "sandbox_mock" if not os.getenv("DARAJA_CONSUMER_KEY") else "live",
        "checkout_request_id": checkout_id,
        "order_id": req.order_id,
        "amount": req.amount,
        "phone": phone,
        "status": "PENDING",
        "message": "STK Push imetumwa kwenye simu yako. Weka PIN ya M-Pesa kuthibitisha."
    }

@app.post("/api/v1/whatsapp/send")
def whatsapp_send(req: WhatsAppIn):
    token = os.getenv("WA_CLOUD_TOKEN", "").strip()
    phone_id = os.getenv("WA_PHONE_NUMBER_ID", "").strip()
    # Sandbox/Cloud API integration point
    if not token or not phone_id:
        return {
            "ok": True,
            "mode": "mock_copy_fallback",
            "to": req.to,
            "message": req.message,
            "note": "WA_CLOUD_TOKEN/WA_PHONE_NUMBER_ID hazipo — tumia copy/wa.me fallback."
        }
    try:
        import urllib.request
        url = f"https://graph.facebook.com/v20.0/{phone_id}/messages"
        payload = json.dumps({
            "messaging_product": "whatsapp",
            "to": req.to.replace("+", "").strip(),
            "type": "text",
            "text": {"body": req.message}
        }).encode("utf-8")
        r = urllib.request.Request(url, data=payload, headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        })
        with urllib.request.urlopen(r, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {"ok": True, "mode": "cloud_api", "response": data}
    except Exception as e:
        return {"ok": False, "mode": "cloud_api_error", "error": str(e)}

@app.post("/api/v1/sms/webhook")
def sms_webhook(req: SmsIn):
    txt = (req.text or "").strip().upper()
    parts = txt.split()
    if parts and parts[0] == "ANGAZA":
        store_code = parts[1] if len(parts) > 1 else "MA"
        action = " ".join(parts[2:]) if len(parts) > 2 else "STATUS"
        return {
            "ok": True,
            "reply": f"ANGAZA {store_code}: {action} imepokelewa. Tuma ORDER <Namba> au STATUS kuangalia oda yako.",
            "from": req.from_phone,
            "parsed": {"store_code": store_code, "action": action}
        }
    return {"ok": True, "reply": "Karibu ANGAZA. Tuma: ANGAZA <DUKA> ORDER (mfano: ANGAZA MA ORDER)", "from": req.from_phone}


# PUSH_API_V1: Web Push (VAPID)
class PushSubIn(BaseModel):
    endpoint: str
    keys: dict = {}
    store_id: str = ""
    phone: str = ""

class PushSendIn(BaseModel):
    store_id: str = ""
    title: str = "ANGAZA"
    body: str = ""
    url: str = "/angaza/"

@app.get("/api/v1/push/vapid-public-key")
def vapid_public_key():
    return {"publicKey": os.getenv("VAPID_PUBLIC_KEY", "")}

@app.post("/api/v1/push/subscribe")
def push_subscribe(sub: PushSubIn):
    c = get_conn()
    now = datetime.now(timezone.utc).isoformat()
    payload = json.dumps({"endpoint": sub.endpoint, "keys": sub.keys})
    c.execute(
      q("INSERT INTO push_subscriptions (endpoint,store_id,phone,sub_json,created_at) VALUES (?,?,?,?,?) ON CONFLICT(endpoint) DO UPDATE SET store_id=excluded.store_id, phone=excluded.phone, sub_json=excluded.sub_json"),
      (sub.endpoint, sub.store_id, sub.phone, payload, now)
    )
    c.commit(); c.close()
    return {"ok": True}

@app.post("/api/v1/push/send")
def push_send(body: PushSendIn):
    priv = os.getenv("VAPID_PRIVATE_KEY", "").strip()
    subj = os.getenv("VAPID_SUBJECT", "mailto:admin@angaza.co.tz").strip()
    c = get_conn()
    sql = "SELECT * FROM push_subscriptions"
    args = []
    if body.store_id:
        sql += " WHERE store_id=?"
        args.append(body.store_id)
    rows = rows_to_dicts(c.execute(q(sql), args).fetchall())
    c.close()
    if not rows:
        return {"ok": True, "sent": 0, "note": "no_subscribers"}
    if not priv:
        return {"ok": True, "sent": 0, "mode": "mock_no_vapid", "subscribers": len(rows)}
    sent = 0
    try:
        from pywebpush import webpush
        for r in rows:
            try:
                sub = json.loads(r["sub_json"])
                webpush(subscription_info=sub, data=json.dumps({"title": body.title, "body": body.body, "url": body.url}), vapid_private_key=priv, vapid_claims={"sub": subj})
                sent += 1
            except Exception:
                pass
    except Exception as e:
        return {"ok": False, "error": str(e), "subscribers": len(rows)}
    return {"ok": True, "sent": sent, "subscribers": len(rows)}

class Hub:
    def __init__(self): self.rooms = {}; self.last = {}  # WS_LAST_STATE_V1
    async def join(self, sid, ws): self.rooms.setdefault(sid, set()).add(ws)
    def leave(self, sid, ws):
        if sid in self.rooms: self.rooms[sid].discard(ws)
    async def broadcast(self, sid, msg):
        for ws in list(self.rooms.get(sid, [])):
            try: await ws.send_json(msg)
            except Exception: self.leave(sid, ws)

hub = Hub()

@app.websocket("/api/v1/ws/live/{store_id}")
async def ws_live(ws: WebSocket, store_id: str):
    await ws.accept(); await hub.join(store_id, ws)
    if store_id in hub.last:
        try: await ws.send_json({"store_id": store_id, **hub.last[store_id]})
        except Exception: pass
    try:
        while True:
            data = await ws.receive_json()
            if not key_ok(ws.query_params.get("key", "")):
                continue  # mtazamaji anapokea tu
            hub.last[store_id] = data
            c = get_conn()
            now = datetime.now(timezone.utc).isoformat()
            c.execute(
              q("INSERT INTO live_state (store_id,cam,pinned_json,updated_at) VALUES (?,?,?,?) "
                "ON CONFLICT(store_id) DO UPDATE SET cam=excluded.cam, pinned_json=excluded.pinned_json, updated_at=excluded.updated_at"),
              (store_id, data.get("cam",0), json.dumps(data.get("pinned",[])), now)
            )
            c.commit(); c.close()
            await hub.broadcast(store_id, {"store_id": store_id, **data})
    except WebSocketDisconnect:
        hub.leave(store_id, ws)


# AZ_OWNER_V1: akaunti ya mwenye duka
import hashlib
_c = get_conn()
_c.execute("CREATE TABLE IF NOT EXISTS store_accounts (store_id TEXT PRIMARY KEY, key_hash TEXT)")
_c.execute("CREATE TABLE IF NOT EXISTS store_profiles (store_id TEXT PRIMARY KEY, bio TEXT)")
_c.commit(); _c.close()

def _hash(k): return hashlib.sha256(k.encode()).hexdigest()

def _owner(request: Request) -> str:
    k = request.headers.get("X-Store-Key", "")
    c = get_conn()
    r = c.execute(q("SELECT store_id FROM store_accounts WHERE key_hash=?"), (_hash(k),)).fetchone()
    c.close()
    if not k or not r: raise HTTPException(401, "bad_store_key")
    return r["store_id"]

@app.post("/api/v1/store-keys/{store_id}")
def make_store_key(store_id: str):
    key = "DUKA-" + secrets.token_urlsafe(18)
    c = get_conn()
    c.execute(q("INSERT INTO store_accounts (store_id,key_hash) VALUES (?,?) ON CONFLICT(store_id) DO UPDATE SET key_hash=excluded.key_hash"), (store_id, _hash(key)))
    c.commit(); c.close()
    return {"store_id": store_id, "key": key}

def _bio(store_id):
    c = get_conn()
    r = c.execute(q("SELECT bio FROM store_profiles WHERE store_id=?"), (store_id,)).fetchone()
    c.close()
    return r["bio"] if r else ""

@app.get("/api/v1/profile/{store_id}")
def profile(store_id: str):
    return {"bio": _bio(store_id)}

@app.get("/api/v1/owner/me")
def owner_me(request: Request):
    sid = _owner(request)
    return {"store_id": sid, "bio": _bio(sid)}

class BioIn(BaseModel):
    bio: str

@app.put("/api/v1/owner/bio")
def owner_bio(x: BioIn, request: Request):
    sid = _owner(request)
    c = get_conn()
    c.execute(q("INSERT INTO store_profiles (store_id,bio) VALUES (?,?) ON CONFLICT(store_id) DO UPDATE SET bio=excluded.bio"), (sid, x.bio.strip()[:500]))
    c.commit(); c.close()
    return {"ok": True}

@app.get("/api/v1/owner/orders")
def owner_orders(request: Request):
    return list_orders(store_id=_owner(request), status=None)

@app.patch("/api/v1/owner/orders/{order_id}")
def owner_update(order_id: str, status: str, request: Request):
    sid = _owner(request)
    if get_order(order_id)["store_id"] != sid: raise HTTPException(404, "not_found")
    return update_order(order_id, status)


# AZ_AI_V1: bei na tafsiri (SW/EN/ZH)
import json as _json, math as _math, os as _os, time as _time, urllib.request as _url
from typing import Literal as _Lit
from fastapi import HTTPException as _Err
from pydantic import BaseModel as _Model, Field as _F

_calls = []

def _ai(system, text):
    key, url, model = (_os.getenv(k) for k in ("AI_API_KEY", "AI_API_URL", "AI_MODEL"))
    if not (key and url and model):
        raise _Err(503, "AI haijawashwa bado")
    now = _time.time()
    _calls[:] = [t for t in _calls if now - t < 60]
    if len(_calls) >= 20:
        raise _Err(429, "Maombi mengi, subiri kidogo")
    _calls.append(now)
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}]}
    req = _url.Request(url, _json.dumps(body).encode(), {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with _url.urlopen(req, timeout=30) as r:
            return _json.load(r)["choices"][0]["message"]["content"].strip()
    except Exception:
        raise _Err(502, "Huduma ya AI imeshindwa")

class _Price(_Model):
    cost: float = _F(gt=0)
    currency: _Lit["TSH", "CNY"] = "TSH"
    shipping_tsh: float = _F(0, ge=0)
    margin_pct: float = _F(20, ge=0, le=500)

@app.post("/api/v1/ai/price")
def ai_price(p: _Price):
    rate = float(_os.getenv("CNY_TSH", "360")) if p.currency == "CNY" else 1
    total = p.cost * rate + p.shipping_tsh
    price = _math.ceil(total * (1 + p.margin_pct / 100) / 500) * 500
    return {"ok": True, "cost_tsh": round(total), "price_tsh": price, "profit_tsh": round(price - total), "rate": rate}

class _Tr(_Model):
    text: str = _F(min_length=1, max_length=500)
    to: _Lit["sw", "en", "zh"]

@app.post("/api/v1/ai/translate")
def ai_translate(p: _Tr):
    lang = {"sw": "Swahili", "en": "English", "zh": "Simplified Chinese"}[p.to]
    return {"ok": True, "text": _ai("Translate the user's message into " + lang + ". Reply with the translation only.", p.text)}

import sqlite3, json, random, asyncio
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

DB = Path(__file__).parent / "angaza.db"

app = FastAPI(title="ANGAZA Full API", version="2.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS stores (
      id TEXT PRIMARY KEY, market TEXT, ini TEXT, name TEXT, city TEXT,
      cat_sw TEXT, cat_en TEXT, cat_zh TEXT, rating REAL, viewers INTEGER,
      live INTEGER, wholesale INTEGER, phone TEXT
    );
    CREATE TABLE IF NOT EXISTS products (
      id INTEGER PRIMARY KEY AUTOINCREMENT, store_id TEXT, shelf_idx INTEGER,
      name_sw TEXT, name_en TEXT, name_zh TEXT, price INTEGER, cny INTEGER,
      stock INTEGER, img TEXT
    );
    CREATE TABLE IF NOT EXISTS orders (
      id TEXT PRIMARY KEY, store_id TEXT, items_json TEXT, total INTEGER,
      payment TEXT, phone TEXT, status TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS live_state (
      store_id TEXT PRIMARY KEY, cam INTEGER, pinned_json TEXT, updated_at TEXT
    );
    """)
    if c.execute("SELECT COUNT(*) FROM stores").fetchone()[0] == 0:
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
        c.executemany("INSERT INTO stores VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", seeds)
        sample_prods = [
          ("mama-asha",0,"Mafuta ya Alizeti 3L","Sunflower Oil 3L","葵花籽油 3L",19500,0,22,""),
          ("mama-asha",0,"Mafuta ya Kupikia 1L","Cooking Oil 1L","食用油 1L",6500,0,40,""),
          ("mama-asha",1,"Sukari 1kg","Sugar 1kg","白糖 1kg",3200,0,60,""),
          ("guangzhou-textiles",0,"T-shirt za pamba (50)","Cotton T-Shirts (50)","纯棉T恤 (50件)",43200,120,50,""),
          ("shenzhen-electronics",0,"Power bank 20,000mAh (20)","Power Bank 20,000mAh (20)","20,000mAh充电宝 (20个)",32400,90,30,""),
        ]
        c.executemany(
          "INSERT INTO products (store_id,shelf_idx,name_sw,name_en,name_zh,price,cny,stock,img) VALUES (?,?,?,?,?,?,?,?,?)",
          sample_prods
        )
    c.commit(); c.close()

init_db()

class OrderIn(BaseModel):
    store_id: str
    items: list
    total: int
    payment: str
    phone: str = ""

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "db": str(DB)}

@app.get("/api/v1/stores")
def list_stores(market: str | None = None, live: bool | None = None, q: str | None = None):
    c = conn()
    sql = "SELECT * FROM stores WHERE 1=1"; args = []
    if market in ("tz","cn"): sql += " AND market=?"; args.append(market)
    if live is not None: sql += " AND live=?"; args.append(1 if live else 0)
    rows = [dict(r) for r in c.execute(sql, args).fetchall()]
    c.close()
    if q:
        ql = q.lower()
        rows = [s for s in rows if ql in (s["name"]+" "+s["city"]+" "+s["cat_sw"]+" "+s["cat_en"]).lower()]
    return {"count": len(rows), "items": rows}

@app.get("/api/v1/stores/{store_id}")
def get_store(store_id: str):
    c = conn()
    st = c.execute("SELECT * FROM stores WHERE id=?", (store_id,)).fetchone()
    if not st: c.close(); raise HTTPException(404, "not_found")
    prods = [dict(r) for r in c.execute("SELECT * FROM products WHERE store_id=?", (store_id,)).fetchall()]
    c.close()
    return {"store": dict(st), "products": prods}

@app.get("/api/v1/orders")
def list_orders(store_id: str | None = None, status: str | None = None):
    c = conn()
    sql = "SELECT * FROM orders WHERE 1=1"; args = []
    if store_id: sql += " AND store_id=?"; args.append(store_id)
    if status: sql += " AND status=?"; args.append(status)
    rows = [dict(r) for r in c.execute(sql + " ORDER BY created_at DESC", args).fetchall()]
    c.close()
    for r in rows: r["items"] = json.loads(r.pop("items_json"))
    return {"count": len(rows), "items": rows}

@app.post("/api/v1/orders")
def create_order(o: OrderIn):
    oid = "ORD-" + str(random.randint(1000, 9999))
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    c = conn()
    c.execute(
      "INSERT INTO orders (id,store_id,items_json,total,payment,phone,status,created_at) VALUES (?,?,?,?,?,?,?,?)",
      (oid, o.store_id, json.dumps(o.items), o.total, o.payment, o.phone, "confirmed", now)
    )
    c.commit(); c.close()
    return {"id": oid, "status": "confirmed", "created_at": now}

@app.patch("/api/v1/orders/{order_id}")
def update_order(order_id: str, status: str):
    allowed = {"confirmed","packing","ready","completed","cancelled"}
    if status not in allowed: raise HTTPException(400, "bad_status")
    c = conn()
    c.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    c.commit(); c.close()
    return {"id": order_id, "status": status}

@app.get("/api/v1/products/{store_id}")
def store_products(store_id: str):
    c = conn()
    rows = [dict(r) for r in c.execute("SELECT * FROM products WHERE store_id=?", (store_id,)).fetchall()]
    c.close()
    return {"items": rows}

@app.patch("/api/v1/products/{pid}")
def update_product(pid: int, price: int | None = None, stock: int | None = None):
    c = conn()
    if price is not None: c.execute("UPDATE products SET price=? WHERE id=?", (price, pid))
    if stock is not None: c.execute("UPDATE products SET stock=? WHERE id=?", (stock, pid))
    c.commit(); c.close()
    return {"ok": True}

# WebSocket live sync
class Hub:
    def __init__(self): self.rooms = {}
    async def join(self, sid, ws):
        self.rooms.setdefault(sid, set()).add(ws)
    def leave(self, sid, ws):
        if sid in self.rooms: self.rooms[sid].discard(ws)
    async def broadcast(self, sid, msg):
        for ws in list(self.rooms.get(sid, [])):
            try: await ws.send_json(msg)
            except Exception: self.leave(sid, ws)

hub = Hub()

@app.websocket("/api/v1/ws/live/{store_id}")
async def ws_live(ws: WebSocket, store_id: str):
    await ws.accept()
    await hub.join(store_id, ws)
    try:
        while True:
            data = await ws.receive_json()
            c = conn()
            c.execute(
              "INSERT INTO live_state (store_id,cam,pinned_json,updated_at) VALUES (?,?,?,datetime('now')) "
              "ON CONFLICT(store_id) DO UPDATE SET cam=excluded.cam, pinned_json=excluded.pinned_json, updated_at=excluded.updated_at",
              (store_id, data.get("cam",0), json.dumps(data.get("pinned",[])))
            )
            c.commit(); c.close()
            await hub.broadcast(store_id, {"store_id": store_id, **data})
    except WebSocketDisconnect:
        hub.leave(store_id, ws)

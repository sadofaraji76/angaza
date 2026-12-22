from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="ANGAZA Stores API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STORES = [
    {"id": "mama-asha", "market": "tz", "ini": "MA", "name": "Duka la Mama Asha", "city": "Kariakoo", "cat": {"sw": "Vyakula", "en": "Food", "zh": "食品杂货"}, "rating": 4.9, "viewers": 234, "live": True, "wholesale": False},
    {"id": "duka-ujenzi", "market": "tz", "ini": "DU", "name": "Duka la Ujenzi", "city": "Mwenge", "cat": {"sw": "Ujenzi", "en": "Construction", "zh": "建材五金"}, "rating": 4.7, "viewers": 156, "live": True, "wholesale": False},
    {"id": "boutique-zara", "market": "tz", "ini": "BZ", "name": "Boutique Zara", "city": "Kinondoni", "cat": {"sw": "Boutique", "en": "Fashion", "zh": "时尚服饰"}, "rating": 4.8, "viewers": 0, "live": False, "wholesale": False},
    {"id": "jirani-market", "market": "tz", "ini": "JM", "name": "Jirani Market", "city": "Kariakoo", "cat": {"sw": "Vyakula", "en": "Food", "zh": "食品杂货"}, "rating": 4.7, "viewers": 98, "live": True, "wholesale": False},
    {"id": "pharmacy-plus", "market": "tz", "ini": "PP", "name": "Pharmacy Plus", "city": "Kariakoo", "cat": {"sw": "Dawa", "en": "Medicine", "zh": "医药健康"}, "rating": 4.6, "viewers": 120, "live": True, "wholesale": False},
    {"id": "guangzhou-textiles", "market": "cn", "ini": "GZ", "name": "Guangzhou Textiles", "city": "Guangzhou", "cat": {"sw": "Boutique", "en": "Fashion", "zh": "时尚服饰"}, "rating": 4.8, "viewers": 512, "live": True, "wholesale": True},
    {"id": "shenzhen-electronics", "market": "cn", "ini": "SZ", "name": "Shenzhen Electronics", "city": "Shenzhen", "cat": {"sw": "Electronics", "en": "Electronics", "zh": "电子产品"}, "rating": 4.7, "viewers": 320, "live": True, "wholesale": True},
    {"id": "yiwu-home", "market": "cn", "ini": "YW", "name": "Yiwu Home", "city": "Yiwu", "cat": {"sw": "Nyumbani", "en": "Home", "zh": "家居日用"}, "rating": 4.6, "viewers": 189, "live": True, "wholesale": True},
    {"id": "foshan-hardware", "market": "cn", "ini": "FB", "name": "Foshan Build Co", "city": "Foshan", "cat": {"sw": "Ujenzi", "en": "Construction", "zh": "建材五金"}, "rating": 4.7, "viewers": 210, "live": True, "wholesale": True},
]

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "stores": len(STORES)}

@app.get("/api/v1/stores")
def list_stores(market: str | None = None, live: bool | None = None, q: str | None = None):
    items = STORES
    if market in ("tz", "cn"):
        items = [s for s in items if s["market"] == market]
    if live is not None:
        items = [s for s in items if s["live"] == live]
    if q:
        ql = q.lower()
        items = [s for s in items if ql in (s["name"] + " " + s["city"] + " " + s["cat"]["sw"] + " " + s["cat"]["en"]).lower()]
    return {"count": len(items), "items": items}

@app.get("/api/v1/stores/{store_id}")
def get_store(store_id: str):
    for s in STORES:
        if s["id"] == store_id:
            return s
    return {"error": "not_found"}, 404

"""
Milvus 向量数据库客户端
"""
from pymilvus import MilvusClient, DataType
from config import get_settings

settings = get_settings()

_client = None


def get_client() -> MilvusClient:
    global _client
    if _client is None:
        _client = MilvusClient(host=settings.milvus_host, port=settings.milvus_port)
    return _client


# ---- 集合管理 ----
COLLECTIONS = {
    "articles":  {"desc": "舆情文章向量", "dim": settings.milvus_dim},
    "knowledge": {"desc": "知识库文档向量", "dim": settings.milvus_dim},
}


def init_collections():
    """初始化所有集合"""
    client = get_client()
    for name, cfg in COLLECTIONS.items():
        if not client.has_collection(name):
            client.create_collection(name, dimension=cfg["dim"])
            print(f"[Milvus] 创建集合: {name} (dim={cfg['dim']})")


def drop_collections():
    """重置所有集合 (开发用)"""
    client = get_client()
    for name in COLLECTIONS:
        if client.has_collection(name):
            client.drop_collection(name)


# ---- CRUD ----
def insert_vectors(collection: str, vectors: list[list[float]], ids: list[int] = None, metadata: list[dict] = None):
    client = get_client()
    data = [{"id": ids[i] if ids else i, "vector": v} for i, v in enumerate(vectors)]
    if metadata:
        for i, m in enumerate(metadata):
            data[i].update(m)
    return client.insert(collection, data)


def search_similar(collection: str, query_vector: list[float], top_k: int = 10) -> list[dict]:
    """检索最相似的 top_k 条 — 返回 [{id, distance, entity}]"""
    client = get_client()
    results = client.search(
        collection, data=[query_vector], limit=top_k,
        output_fields=["*"]
    )[0]
    return [{"id": r["id"], "distance": r["distance"], "text": r.get("text", "")} for r in results]


def delete_by_id(collection: str, ids: list[int]):
    client = get_client()
    client.delete(collection, ids)


def count(collection: str) -> int:
    client = get_client()
    return client.query(collection, filter="id >= 0", output_fields=["count(*)"])[0]["count(*)"]

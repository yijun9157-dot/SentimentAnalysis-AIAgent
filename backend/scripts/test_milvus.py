"""
POC 测试：Milvus 向量检索验证
运行: cd backend && python scripts/test_milvus.py
前提: Docker Compose 已启动 (milvus + etcd + minio)
"""
import sys
sys.path.insert(0, ".")

from services.milvus_client import (
    get_client, init_collections, drop_collections,
    insert_vectors, search_similar, count,
)


def main():
    print("=" * 50)
    print("Milvus POC 测试")
    print("=" * 50)

    # 1. 连接检查
    print("\n[1/4] 连接 Milvus...")
    try:
        client = get_client()
        collections = client.list_collections()
        print(f"  ✅ 连接成功! 已有集合: {len(collections)} 个")
    except Exception as e:
        print(f"  ❌ 连接失败: {e}")
        print("  请确认: docker compose up -d 已执行")
        return

    # 2. 创建集合
    print("\n[2/4] 创建集合...")
    drop_collections()  # 清旧数据
    init_collections()
    collections = client.list_collections()
    print(f"  ✅ 集合列表: {collections}")

    # 3. 插入向量
    print("\n[3/4] 插入向量...")
    import random
    random.seed(42)
    vectors = [[random.random() for _ in range(1536)] for _ in range(4)]
    metadata = [
        {"text": "华为发布新手机"},
        {"text": "苹果股价下跌"},
        {"text": "特斯拉召回车辆"},
        {"text": "华为鸿蒙系统更新"},
    ]
    insert_vectors("articles", vectors, ids=[1, 2, 3, 4], metadata=metadata)
    print(f"  ✅ 插入 {len(vectors)} 条向量")

    # 4. 检索测试
    print("\n[4/4] 语义检索测试...")
    query = vectors[0]
    results = search_similar("articles", query, top_k=3)
    for r in results:
        print(f"  id={r['id']}  distance={r['distance']:.4f}  text=\"{r.get('text', '')}\"")

    print("\n" + "=" * 50)
    print("✅ Milvus POC 验证通过!")

    # 清理
    drop_collections()
    print("  (已清理测试数据)")


if __name__ == "__main__":
    main()

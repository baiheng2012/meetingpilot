"""
本地 embedding：把文本变成向量。
模型只在第一次使用时加载（约几秒），之后常驻内存。
"""
from functools import lru_cache

from django.conf import settings


@lru_cache(maxsize=1)
def _get_model():
    """懒加载并缓存模型。放在函数里 import，是为了不用 embedding 的命令（如 migrate）启动更快。"""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.EMBEDDING_MODEL_NAME)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    批量把文本转成向量。
    normalize_embeddings=True 让向量长度为 1，此时余弦距离与点积等价，检索更稳定。
    """
    if not texts:
        return []
    vectors = _get_model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return [vector.tolist() for vector in vectors]


def embed_query(text: str) -> list[float]:
    """把单个问题转成向量。"""
    return embed_texts([text])[0]

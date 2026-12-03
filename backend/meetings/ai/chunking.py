"""
文本切块：把长转写切成大小适中、略有重叠的片段。
为什么要切块：embedding 模型对输入长度有限制，而且整篇转写变成一个向量会"稀释"语义，
检索时无法精确定位到某一段。
"""


def split_into_chunks(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """
    按字符数切块，优先在换行或句号处断开，避免把一句话切成两半。

    参数:
        text: 原始转写
        chunk_size: 每块目标最大字符数
        overlap: 相邻块重叠的字符数
    返回:
        非空片段列表
    """
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            # 在窗口后半段里找最靠后的自然断点（换行优先，其次句号类标点）
            window = text[start:end]
            cut = max(window.rfind("\n"), window.rfind(". "), window.rfind("。"), window.rfind("? "), window.rfind("! "))
            if cut > chunk_size // 2:       # 断点太靠前会让块过短，忽略
                end = start + cut + 1

        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= len(text):
            break
        # 下一块从 end - overlap 开始；max 保证 start 一定前进，避免死循环
        start = max(end - overlap, start + 1)

    return chunks

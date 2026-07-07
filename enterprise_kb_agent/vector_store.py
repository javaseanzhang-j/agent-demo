from __future__ import annotations

from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from enterprise_kb_agent.config import Settings, load_settings
from enterprise_kb_agent.loaders import RawDocument, load_documents


def build_index(settings: Settings | None = None) -> int:
    settings = settings or load_settings()
    raw_documents = load_documents(settings.raw_dir)
    if not raw_documents:
        raise ValueError(f"未在 {settings.raw_dir} 找到可入库文档")

    chunks = split_documents(raw_documents, settings)
    embeddings = OpenAIEmbeddings(model=settings.embedding_model)
    vector_store = FAISS.from_documents(chunks, embeddings)

    settings.index_dir.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(settings.index_dir))
    return len(chunks)


def load_index(settings: Settings | None = None) -> FAISS:
    settings = settings or load_settings()
    if not _index_exists(settings.index_dir):
        raise FileNotFoundError(
            f"向量索引不存在: {settings.index_dir}。请先运行 `python -m enterprise_kb_agent.cli ingest`。"
        )

    embeddings = OpenAIEmbeddings(model=settings.embedding_model)
    return FAISS.load_local(
        str(settings.index_dir),
        embeddings,
        allow_dangerous_deserialization=True,
    )


def split_documents(raw_documents: list[RawDocument], settings: Settings) -> list[Document]:
    documents = [
        Document(page_content=doc.page_content, metadata=dict(doc.metadata)) for doc in raw_documents
    ]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        add_start_index=True,
    )
    return splitter.split_documents(documents)


def _index_exists(index_dir: Path) -> bool:
    return (index_dir / "index.faiss").exists() and (index_dir / "index.pkl").exists()


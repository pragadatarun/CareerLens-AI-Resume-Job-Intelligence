"""Singleton CPU Sentence-BERT embedding engine with SHA-256 content-hash caching."""

from __future__ import annotations

import threading
from collections import OrderedDict
from typing import Sequence

import numpy as np

from core.config import (
    DEFAULT_TORCH_THREADS,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_MODEL_NAME,
    LOCAL_MODEL_DIR,
)
from core.parser import compute_text_hash

_MODEL_LOCK = threading.Lock()
_CACHED_MODEL = None
_CACHED_MODEL_NAME: str | None = None

# Bounded in-memory LRU embedding cache (content_hash -> 1D float32 L2-normalized vector)
_MAX_VECTOR_CACHE = 2048
_VECTOR_CACHE: OrderedDict[str, np.ndarray] = OrderedDict()


def configure_cpu_threads(num_threads: int = DEFAULT_TORCH_THREADS) -> int:
    """Explicitly configure PyTorch CPU threads for optimal laptop responsiveness."""
    import torch

    threads = max(1, int(num_threads))
    torch.set_num_threads(threads)
    return int(torch.get_num_threads())


def _resolve_model_source(model_name: str) -> str:
    """Prefer the verified local model folder when available so CPU inference runs offline."""
    if model_name == EMBEDDING_MODEL_NAME and (LOCAL_MODEL_DIR / "model.safetensors").is_file():
        return str(LOCAL_MODEL_DIR)
    return model_name


def get_embedding_model(
    model_name: str = EMBEDDING_MODEL_NAME,
    num_threads: int = DEFAULT_TORCH_THREADS,
):
    """Load and reuse the SentenceTransformer model on CPU exactly once per process."""
    global _CACHED_MODEL, _CACHED_MODEL_NAME
    if _CACHED_MODEL is not None and _CACHED_MODEL_NAME == model_name:
        return _CACHED_MODEL

    with _MODEL_LOCK:
        if _CACHED_MODEL is not None and _CACHED_MODEL_NAME == model_name:
            return _CACHED_MODEL

        configure_cpu_threads(num_threads)
        from sentence_transformers import SentenceTransformer

        source = _resolve_model_source(model_name)
        model = SentenceTransformer(source, device="cpu")
        model.eval()
        _CACHED_MODEL = model
        _CACHED_MODEL_NAME = model_name
        return _CACHED_MODEL


def encode_texts(
    texts: Sequence[str],
    *,
    model=None,
    batch_size: int = EMBEDDING_BATCH_SIZE,
    use_cache: bool = True,
) -> tuple[np.ndarray, int, int]:
    """Encode texts into L2-normalized float32 embeddings using content-hash caching.

    Returns:
        (embeddings_matrix, cache_hits, cache_misses)
    """
    if not texts:
        return np.zeros((0, 384), dtype=np.float32), 0, 0

    clean_texts = [t.strip() if t and t.strip() else " " for t in texts]
    hashes = [compute_text_hash(t) for t in clean_texts]

    results: list[np.ndarray | None] = [None] * len(clean_texts)
    missing_indices: list[int] = []
    missing_texts: list[str] = []
    cache_hits = 0

    if use_cache:
        for idx, h in enumerate(hashes):
            if h in _VECTOR_CACHE:
                _VECTOR_CACHE.move_to_end(h)
                results[idx] = _VECTOR_CACHE[h]
                cache_hits += 1
            else:
                missing_indices.append(idx)
                missing_texts.append(clean_texts[idx])
    else:
        missing_indices = list(range(len(clean_texts)))
        missing_texts = clean_texts

    cache_misses = len(missing_indices)
    if missing_texts:
        active_model = model if model is not None else get_embedding_model()
        encoded = active_model.encode(
            missing_texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        encoded = np.asarray(encoded, dtype=np.float32)
        if encoded.ndim == 1:
            encoded = encoded.reshape(1, -1)

        for local_i, orig_i in enumerate(missing_indices):
            vec = encoded[local_i]
            results[orig_i] = vec
            if use_cache:
                h = hashes[orig_i]
                _VECTOR_CACHE[h] = vec
                _VECTOR_CACHE.move_to_end(h)
                while len(_VECTOR_CACHE) > _MAX_VECTOR_CACHE:
                    _VECTOR_CACHE.popitem(last=False)

    matrix = np.vstack([r for r in results if r is not None]).astype(np.float32)
    return matrix, cache_hits, cache_misses


def cosine_similarity_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Compute pairwise cosine similarity between two L2-normalized embedding matrices."""
    if a.size == 0 or b.size == 0:
        return np.zeros((a.shape[0], b.shape[0]), dtype=np.float32)
    sim = np.matmul(a, b.T)
    return np.clip(sim, -1.0, 1.0)


def clear_embedding_cache() -> None:
    """Clear the in-memory vector cache (used for privacy reset or tests)."""
    _VECTOR_CACHE.clear()

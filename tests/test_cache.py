
from app.cache import ResponseCache


def test_cache_store_and_retrieve(tmp_path):

    db = tmp_path / "test_cache.db"

    cache = ResponseCache(
        db_path=db,
        ttl_seconds=3600
    )

    cache.set(
        prompt="What is Python?",
        provider="groq",
        model="qwen-model",
        response="Python is a programming language."
    )

    result = cache.get(
        prompt="What is Python?",
        provider="groq",
        model="qwen-model"
    )

    assert result is not None

    assert result["response"] == (
        "Python is a programming language."
    )

    assert result["cache_hit"] is True


def test_cache_miss(tmp_path):

    db = tmp_path / "test_cache.db"

    cache = ResponseCache(db_path=db)

    result = cache.get(
        prompt="Unknown question",
        provider="groq",
        model="qwen-model"
    )

    assert result is None


def test_different_models_have_different_cache_keys(tmp_path):

    db = tmp_path / "test_cache.db"

    cache = ResponseCache(db_path=db)

    key1 = cache.generate_key(
        "What is Python?",
        "groq",
        "model-a"
    )

    key2 = cache.generate_key(
        "What is Python?",
        "groq",
        "model-b"
    )

    assert key1 != key2


def test_expired_cache(tmp_path):

    db = tmp_path / "test_cache.db"

    cache = ResponseCache(
        db_path=db,
        ttl_seconds=0
    )

    cache.set(
        "What is Python?",
        "groq",
        "qwen-model",
        "Python is a language."
    )

    result = cache.get(
        "What is Python?",
        "groq",
        "qwen-model"
    )

    assert result is None

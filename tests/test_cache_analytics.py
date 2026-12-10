
from app.cache import ResponseCache


def test_cache_analytics(tmp_path):

    db = tmp_path / "analytics.db"

    cache = ResponseCache(db_path=db)

    # First lookup: MISS
    result1 = cache.get(
        "What is Python?",
        "Groq",
        "test-model"
    )

    assert result1 is None

    # Store response
    cache.set(
        "What is Python?",
        "Groq",
        "test-model",
        "Python is a programming language."
    )

    # Second lookup: HIT
    result2 = cache.get(
        "What is Python?",
        "Groq",
        "test-model"
    )

    assert result2 is not None

    # Retrieve analytics
    stats = cache.get_stats()

    assert stats["total_requests"] == 2
    assert stats["cache_hits"] == 1
    assert stats["cache_misses"] == 1
    assert stats["hit_rate"] == 50.0
    assert stats["miss_rate"] == 50.0
    assert stats["total_writes"] == 1
    assert stats["active_entries"] == 1

    print("\nCACHE ANALYTICS TEST PASSED")
    print(stats)

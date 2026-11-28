from app.services.rate_limiter import RateLimiter


def test_allows_calls_up_to_the_limit():
    limiter = RateLimiter(max_per_minute=3)

    assert limiter.try_acquire() is True
    assert limiter.try_acquire() is True
    assert limiter.try_acquire() is True
    assert limiter.try_acquire() is False


def test_available_reflects_remaining_budget_without_consuming_it():
    limiter = RateLimiter(max_per_minute=1)

    assert limiter.available() is True
    assert limiter.available() is True

    assert limiter.try_acquire() is True
    assert limiter.available() is False


def test_old_calls_age_out_of_the_window():
    import app.services.rate_limiter as module

    limiter = RateLimiter(max_per_minute=1)
    assert limiter.try_acquire() is True
    assert limiter.try_acquire() is False

    limiter._calls[0] -= module.WINDOW_SECONDS + 1

    assert limiter.try_acquire() is True

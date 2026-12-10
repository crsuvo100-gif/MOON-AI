"""Configuration validation: bad settings must fail at boot, not mid-request."""

from types import SimpleNamespace

import pytest

from app.config.validate import validate_startup_config


def _settings(**overrides):
    base = dict(
        environment="development",
        log_level="INFO",
        model_base_url="http://127.0.0.1:11434/v1",
        model_max_tokens=4096,
        model_temperature=0.7,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_defaults_are_valid_in_development():
    assert validate_startup_config(_settings()) == []


def test_production_with_strong_token_is_valid():
    problems = validate_startup_config(
        _settings(environment="production"),
        terminal_token="x" * 32,
    )
    assert problems == []


def test_production_without_token_is_rejected():
    problems = validate_startup_config(_settings(environment="production"))
    assert len(problems) == 1
    assert "MOON_TERMINAL_TOKEN is not set" in problems[0]
    assert "no authentication" in problems[0]


def test_production_with_placeholder_token_is_rejected():
    problems = validate_startup_config(
        _settings(environment="production"), terminal_token="dev"
    )
    assert len(problems) == 1
    assert "only 3 characters" in problems[0]


def test_non_http_model_base_url_is_rejected():
    problems = validate_startup_config(_settings(model_base_url="ftp://host/v1"))
    assert len(problems) == 1
    assert "http:// or https://" in problems[0]


def test_zero_max_tokens_is_rejected():
    problems = validate_startup_config(_settings(model_max_tokens=0))
    assert any("model_max_tokens" in p for p in problems)


def test_out_of_range_temperature_is_rejected():
    problems = validate_startup_config(_settings(model_temperature=3.0))
    assert any("model_temperature" in p for p in problems)


def test_unknown_log_level_is_rejected():
    problems = validate_startup_config(_settings(log_level="VERBOSE"))
    assert any("log_level" in p for p in problems)


def test_unknown_environment_is_rejected():
    problems = validate_startup_config(_settings(environment="prod"))
    assert any("environment" in p for p in problems)


def test_multiple_problems_are_all_reported():
    problems = validate_startup_config(
        _settings(
            environment="production",
            model_base_url="ftp://host",
            model_max_tokens=0,
        )
    )
    assert len(problems) >= 3
    assert any("MOON_TERMINAL_TOKEN" in p for p in problems)


def test_startup_handler_refuses_to_boot_in_production(monkeypatch):
    import app.terminal_interface as ti

    monkeypatch.setattr(ti, "TERMINAL_TOKEN", "")
    monkeypatch.setattr(
        ti, "_get_settings", lambda: _settings(environment="production")
    )
    with pytest.raises(RuntimeError) as exc:
        import asyncio

        asyncio.run(ti._fail_fast_on_bad_config())
    assert "MOON_TERMINAL_TOKEN is not set" in str(exc.value)


def test_startup_handler_boots_with_valid_development_config(monkeypatch):
    import asyncio

    import app.terminal_interface as ti

    monkeypatch.setattr(ti, "TERMINAL_TOKEN", "")
    monkeypatch.setattr(ti, "_get_settings", lambda: _settings())
    asyncio.run(ti._fail_fast_on_bad_config())  # must not raise


def test_real_settings_object_is_accepted():
    """The validator works with the real pydantic settings, not just stubs."""
    from app.config.settings import Settings

    settings = Settings(
        environment="production",
        log_level="INFO",
        model_base_url="http://127.0.0.1:11434/v1",
        model_max_tokens=4096,
        model_temperature=0.7,
    )
    assert validate_startup_config(settings, terminal_token="y" * 32) == []
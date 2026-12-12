import pytest

from app import appconfig


def test_the_repositorys_app_toml_is_valid():
    config = appconfig.load()
    assert config.port >= 1024
    assert config.health.startswith("/")


def test_labels():
    config = appconfig.parse(
        {"name": "hello", "port": 8000, "health": "/healthz", "needs": ["model", "database"]}
    )
    assert config.labels() == {
        "ai.nexpatch.app.name": "hello",
        "ai.nexpatch.app.port": "8000",
        "ai.nexpatch.app.health": "/healthz",
        "ai.nexpatch.app.needs": "database,model",
    }
    assert config.build_args()["APP_NEEDS"] == "database,model"


def test_no_needs_is_an_empty_label():
    config = appconfig.parse({"name": "hello", "needs": []})
    assert config.labels()["ai.nexpatch.app.needs"] == ""
    assert (config.port, config.health) == (8000, "/healthz")


@pytest.mark.parametrize(
    "data, message",
    [
        ({"name": "Hello"}, "lowercase"),
        ({"name": "h"}, "lowercase"),
        ({"name": "1abc"}, "lowercase"),
        ({"name": "a" * 31}, "lowercase"),
        ({"name": "admin"}, "reserved"),
        ({"name": "hello", "port": 80}, "1024"),
        ({"name": "hello", "port": "8000"}, "1024"),
        ({"name": "hello", "health": "healthz"}, "path"),
        ({"name": "hello", "needs": ["redis"]}, "only"),
        ({"name": "hello", "needs": "database"}, "list"),
        ({"name": "hello", "needs": ["model", "model"]}, "once"),
        ({"name": "hello", "public": ["/i/"]}, "unknown"),
    ],
)
def test_rules(data, message):
    with pytest.raises(appconfig.AppTomlError, match=message):
        appconfig.parse(data)


def test_check_build_args():
    config = appconfig.parse({"name": "hello", "needs": ["database"]})
    good = {
        "APP_NAME": "hello",
        "APP_PORT": "8000",
        "APP_HEALTH": "/healthz",
        "APP_NEEDS": "database",
    }
    assert appconfig.check_build_args(config, good) == []
    assert appconfig.check_build_args(config, {}) != []
    assert appconfig.check_build_args(config, {**good, "APP_NAME": "other"}) == [
        "APP_NAME='other', app.toml says 'hello'"
    ]


def test_command_line(capsys):
    assert appconfig.main(["--docker-args"]) == 0
    out = capsys.readouterr().out
    assert "--build-arg APP_NAME=" in out
    assert appconfig.main(["--nonsense"]) == 2

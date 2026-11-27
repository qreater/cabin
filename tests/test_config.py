from pathlib import Path

from cabin.config import Config, config_path, default_data_dir, load_config


def test_defaults_when_file_missing(tmp_path):
    cfg = load_config(tmp_path / "does-not-exist.toml")
    assert cfg.data_dir == default_data_dir()
    assert cfg.model == default_data_dir() / "models" / "kokoro-v1.0.int8.onnx"
    assert cfg.voices == default_data_dir() / "models" / "voices-v1.0.bin"
    assert cfg.voice == "af_heart"
    assert cfg.speed == 1.05
    assert cfg.threads == 2
    assert cfg.volume == 1.0
    assert cfg.user_name == ""
    assert cfg.name_phonemes == ""
    assert cfg.pronunciations == {}
    assert cfg.chime_done == "majestic"
    assert cfg.chime_permission == "majestic_rise"
    assert cfg.chime_idle == "nightdrive"
    assert cfg.media_apps == ("spotify.exe",)
    assert cfg.require_process == ""
    assert cfg.max_chars == 240


def test_overrides_from_toml(tmp_path):
    data = tmp_path / "data"
    toml = tmp_path / "config.toml"
    toml.write_text(
        f'''
[paths]
data_dir = "{data.as_posix()}"

[voice]
name = "af_bella"
speed = 1.2
threads = 4

[user]
name = "Alex"
name_phonemes = "ˈælɛks"

[pronunciations]
"nˈɪjəz" = "nɪjˈɑːs"

[chimes]
done = "glass"

[behavior]
media_apps = ["Spotify.exe", "Whale.exe"]
require_process = "Warp.exe"
max_chars = 120
unknown_key = 1
''',
        encoding="utf-8",
    )
    cfg = load_config(toml)
    assert cfg.data_dir == data
    assert cfg.model == data / "models" / "kokoro-v1.0.int8.onnx"
    assert cfg.voices == data / "models" / "voices-v1.0.bin"
    assert cfg.voice == "af_bella"
    assert cfg.speed == 1.2
    assert cfg.threads == 4
    assert cfg.user_name == "Alex"
    assert cfg.name_phonemes == "ˈælɛks"
    assert cfg.pronunciations == {"nˈɪjəz": "nɪjˈɑːs"}
    assert cfg.chime_done == "glass"
    assert cfg.media_apps == ("spotify.exe", "whale.exe")
    assert cfg.require_process == "Warp.exe"
    assert cfg.max_chars == 120


def test_explicit_model_path_overrides_data_dir(tmp_path):
    toml = tmp_path / "config.toml"
    toml.write_text('[voice]\nmodel = "C:/models/m.onnx"\n', encoding="utf-8")
    cfg = load_config(toml)
    assert cfg.model == Path("C:/models/m.onnx")


def test_bad_toml_gives_defaults(tmp_path):
    toml = tmp_path / "config.toml"
    toml.write_text("this is = = not toml [[[", encoding="utf-8")
    cfg = load_config(toml)
    assert cfg == Config()


def test_wrong_types_fall_back_per_key(tmp_path):
    toml = tmp_path / "config.toml"
    toml.write_text(
        '[voice]\nspeed = "fast"\nthreads = 3\n[behavior]\nmax_chars = "many"\n',
        encoding="utf-8",
    )
    cfg = load_config(toml)
    assert cfg.speed == 1.05
    assert cfg.threads == 3
    assert cfg.max_chars == 240


def test_config_path_respects_env(tmp_path, monkeypatch):
    target = tmp_path / "custom.toml"
    monkeypatch.setenv("CABIN_CONFIG", str(target))
    assert config_path() == target


def test_derived_properties(tmp_path):
    cfg = Config(data_dir=tmp_path)
    assert cfg.state_file == tmp_path / "last.json"
    assert cfg.last_voice == tmp_path / "last.wav"
    assert cfg.chime_cache == tmp_path / "cache"
    assert cfg.log_file == tmp_path / "cabin.log"


def test_chime_for_kinds(tmp_path):
    cfg = Config(data_dir=tmp_path)
    assert cfg.chime_for("done") == "majestic"
    assert cfg.chime_for("permission") == "majestic_rise"
    assert cfg.chime_for("idle") == "nightdrive"

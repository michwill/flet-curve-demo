"""`tools/prepare.py`: when the icons are rebuilt, and where LFS is pulled."""

import json

import pytest

from tools import prepare

KEY = {"curve-assets": "abc", "tools/build_assets.py": "1", "src/ui/assets.py": "2"}


@pytest.fixture
def built(tmp_path):
    icons = tmp_path / "curve"
    icons.mkdir()
    stamp = tmp_path / "stamp.json"
    stamp.write_text(json.dumps(KEY))
    return icons, stamp


def test_icons_built_from_the_same_inputs_are_current(built):
    icons, stamp = built
    assert prepare.icons_are_current(dict(KEY), stamp, icons)


@pytest.mark.parametrize("moved", ["curve-assets", "tools/build_assets.py"])
def test_a_moved_input_rebuilds_the_icons(built, moved):
    icons, stamp = built
    assert not prepare.icons_are_current({**KEY, moved: "new"}, stamp, icons)


def test_icons_never_built_here_are_rebuilt(built):
    icons, stamp = built
    stamp.unlink()
    assert not prepare.icons_are_current(dict(KEY), stamp, icons)


def test_deleted_icons_are_rebuilt_whatever_the_stamp_says(built):
    icons, stamp = built
    icons.rmdir()
    assert not prepare.icons_are_current(dict(KEY), stamp, icons)


def test_a_damaged_stamp_rebuilds_the_icons(built):
    icons, stamp = built
    stamp.write_text("{")
    assert not prepare.icons_are_current(dict(KEY), stamp, icons)


def test_the_key_follows_the_submodule_commit(monkeypatch):
    commit = iter(["abc", "def"])
    monkeypatch.setattr(prepare, "output", lambda *command, cwd=None: next(commit))
    assert prepare.icon_key() != prepare.icon_key()


def test_only_a_submodule_holding_pointers_is_pulled(monkeypatch, tmp_path):
    whole, pointers, plain = tmp_path / "whole", tmp_path / "pointers", tmp_path / "plain"
    listing = {
        whole: "110a0d2dc6 * data/evm-state/arbitrum.msgpack",
        pointers: "110a0d2dc6 * data/a.msgpack\n20f29f1eef - data/b.msgpack",
        plain: "",
    }
    pulled = []
    monkeypatch.setattr(prepare, "submodules", lambda: [whole, pointers, plain])
    monkeypatch.setattr(prepare, "output", lambda *command, cwd: listing[cwd])
    monkeypatch.setattr(prepare, "run", lambda *command, cwd: pulled.append(cwd))
    prepare.pull_lfs_pointers()
    assert pulled == [pointers]


def test_the_submodules_are_the_ones_gitmodules_declares():
    names = {path.name for path in prepare.submodules()}
    assert names == {"curve-assets", "electric-router"}

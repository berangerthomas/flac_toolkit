"""
Tests for flac_toolkit.core.

Priority test: _cap_workers rejects 0, find_flac_files case-insensitive.
"""

import pytest
from pathlib import Path
from flac_toolkit.core import _cap_workers, find_flac_files


def test_cap_workers_rejects_zero():
    """BUG-1: --workers 0 must raise ValueError."""
    with pytest.raises(ValueError, match="workers must be >= 1"):
        _cap_workers(0)


def test_cap_workers_accepts_one():
    """_cap_workers should accept valid values >= 1."""
    assert _cap_workers(1) == 1
    assert _cap_workers(2) == 2


def test_cap_workers_none():
    """_cap_workers should pass through None."""
    assert _cap_workers(None) is None


def test_find_flac_files_case_insensitive(tmp_path):
    """BUG-3: .FLAC and .flac must both be found."""
    (tmp_path / "track1.FLAC").touch()
    (tmp_path / "track2.flac").touch()
    (tmp_path / "not_audio.txt").touch()
    found = list(find_flac_files([tmp_path]))
    assert len(found) == 2


def test_find_flac_files_single_file(tmp_path):
    """A single .flac file path should be yielded."""
    f = tmp_path / "test.flac"
    f.touch()
    found = list(find_flac_files([f]))
    assert len(found) == 1


def test_find_flac_files_nonexistent(tmp_path, caplog):
    """A nonexistent path should warn and continue."""
    found = list(find_flac_files([tmp_path / "nonexistent"]))
    assert len(found) == 0
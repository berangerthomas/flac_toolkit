# FLAC Toolkit

Command-line tool for FLAC audio file analysis, repair, ReplayGain tagging, and duplicate detection.

Validates files against **RFC 9639** (FLAC specification, IETF, December 2024), generates interactive HTML reports, re-encodes corrupted files, calculates EBU R 128 ReplayGain, and groups audio duplicates by MD5 signature.

---

## Features

- **RFC 9639 validation** — binary-level parsing: STREAMINFO, metadata blocks, first-frame CRC-8, audio MD5 checksum.
- **Interactive HTML report** — sortable, filterable table with per-file RFC 9639 popup; copy-to-clipboard (text, JSON, Markdown).
- **Machine-readable JSON export** — every `validate` run produces a `.json` data file. Regenerate the HTML at any time via `report` (no re-scan). Usable by external scripts.
- **Automated repair** — identifies structurally corrupted files, re-encodes them with `flac` or `ffmpeg`, preserves metadata, quarantines originals.
- **ReplayGain** — per‑track and per‑album loudness normalisation (EBU R 128, −18 LUFS).
- **Duplicate detection** — groups files by audio MD5, distinguishes strict (byte‑identical) from audio‑only duplicates. Adds a **Duplicates** tab to the HTML report.
- **Parallel processing** — `--workers N` for concurrent validation / repair.

---

## Requirements

- Python ≥ 3.12
- Dependencies: `mutagen`, `unidecode`, `pyloudnorm`, `soundfile`, `numpy`, `pandas`, `rich`, `pathvalidate`
- **Repair only**: `flac` and/or `ffmpeg` on `PATH`

---

## Installation

```bash
git clone https://github.com/berangerthomas/flac_toolkit.git
cd flac_toolkit

# Using uv (recommended) or pip
uv sync
# or: pip install -e .
```

Install `flac` or `ffmpeg` if you plan to use the `repair` command:

| OS      | Command                          |
|---------|----------------------------------|
| macOS   | `brew install flac ffmpeg`       |
| Debian  | `apt install flac ffmpeg`        |
| Windows | Download from rarewares.org / ffmpeg.org and add to `PATH` |

---

## Usage

```bash
python -m flac_toolkit <command> [options] <target_paths...>
```

![Running the tool](docs/running.png)

### Commands

| Command        | Purpose                                                      |
|----------------|--------------------------------------------------------------|
| `validate`     | Analyse FLAC files against RFC 9639; produce HTML + JSON report. |
| `repair`       | Re-encode files that fail validation (or all, with `--force`).   |
| `replaygain`   | Calculate and write track + album ReplayGain tags.               |
| `report`       | Regenerate HTML from a saved `.json` file (no re‑scan).          |

### Options

| Option                  | Applies to       | Effect                                              |
|-------------------------|------------------|-----------------------------------------------------|
| `-o`, `--output`        | validate, report | Output path for the HTML report (auto‑derived if omitted). |
| `-w`, `--workers N`     | validate, repair | Number of parallel workers (≥ 1).                   |
| `--check-duplicates`    | validate         | Enable the Duplicates tab (uses MD5 recalculated from decoded audio). |
| `--fill-md5`            | repair           | Re-encode only files with an unset STREAMINFO MD5. |
| `--force`               | repair           | Re‑encode all files, even if valid.                 |
| `--no-backup`           | repair           | Delete original files instead of quarantining.      |
| `--assume-album`        | replaygain       | Treat all input files as a single album.            |
| `-v`, `--verbose`       | all              | Debug-level output.                                 |
| `-q`, `--quiet`         | all              | Errors only.                                        |

---

## Examples

### Validate a single file

```bash
python -m flac_toolkit validate song.flac
```

### Validate an entire library recursively

```bash
python -m flac_toolkit validate ~/Music/
```

Output: `flac_validation_report_Music.html` + `.json`.

### Validate and detect duplicates in one pass

```bash
python -m flac_toolkit validate --check-duplicates ~/Music/
```

The HTML report gains a **Duplicates** tab showing groups of files that share the same audio content. Validation recalculates the audio MD5 from decoded samples, so a missing STREAMINFO MD5 does not prevent comparison when recalculation succeeds. The console reports files that could not be hashed and marks an incomplete comparison.

### Repair only invalid files

```bash
python -m flac_toolkit repair ~/Music/
```

Originals are moved to `_flac_toolkit_quarantine/`. Repaired files replace the originals.

### Fill missing STREAMINFO audio MD5 values

```bash
python -m flac_toolkit repair --fill-md5 ~/Music/
```

Only files whose STREAMINFO MD5 is unset are re-encoded; files with a stored value are skipped. The new FLAC is checked for a populated STREAMINFO MD5, and the original is quarantined unless `--no-backup` is specified. This operation calculates a checksum for the audio currently in the file; it cannot establish whether that audio matches an earlier intended version.

### Force re-encode specific files

```bash
python -m flac_toolkit repair --force broken1.flac broken2.flac
```

Quarantine `--no-backup` deletes originals instead.

### Apply ReplayGain tags

```bash
python -m flac_toolkit replaygain ~/Music/AnAlbum/
```

Adds `REPLAYGAIN_TRACK_GAIN`, `REPLAYGAIN_TRACK_PEAK`, `REPLAYGAIN_ALBUM_GAIN`, `REPLAYGAIN_ALBUM_PEAK` and `REPLAYGAIN_REFERENCE_LOUDNESS` to each file.

If the directory contains multiple albums, use `--assume-album` to treat everything as one:

```bash
python -m flac_toolkit replaygain --assume-album *.flac
```

### Regenerate an HTML report from saved JSON

```bash
python -m flac_toolkit report flac_validation_report_Music.json
```

Useful after a template update or to produce an HTML from a JSON that was archived / shared.

---

## HTML Report

The report is a self‑contained HTML file using [Tabulator](https://tabulator.info/) for the table. No server or internet connection is required once loaded (CDN resources are fetched on first open).

### Validation tab

![Report overview](docs/report.png)

Each file is represented as a row with clickable **Report** button that opens a modal with:

- **File & Audio** — status, quality label, duration, bit depth, channels, bit rate, block size strategy, audio offset, audio size.
- **MD5 Verification** — header MD5 vs. calculated MD5 (green/red indicator).
- **Tags** — Vorbis comment fields (artist, album, title, etc.).
- **Metadata Blocks** — table of type, size, offset.
- **Errors, Warnings, Infos** — per‑check list with RFC 9639 section references; copy‑able as text, JSON, or Markdown.

![Individual file modal](docs/individual_file_modal.png)

Controls:
- **Search box** — filters all columns (case‑insensitive).
- **Status buttons** — All / Invalid / Warnings / Valid.
- **Copy‑path buttons** — copy file or folder path to clipboard.

### Duplicates tab

When `--check-duplicates` is used, a second tab lists all duplicate groups with audio MD5, file paths, and type (Strict / Audio‑Only).

---

## Project Structure

```
flac_toolkit/
├── __init__.py / __main__.py
├── cli.py           # argparse dispatcher
├── core.py          # logging, parallel execution, file discovery
├── validator.py     # RFC 9639 validator
├── analyzer.py      # comprehensive file analysis
├── repair.py        # re-encoding, filename repair
├── replaygain.py    # loudness measurement, tag writing
├── dataframe.py     # DataFrame builder, HTML report generator
├── dedupe.py        # duplicate group builder
├── constants.py     # shared constants
└── templates/
    └── report.html  # HTML report template (loaded via importlib.resources)
```

---

## What is Checked During Validation

### General structure
- File starts with `fLaC` marker.
- STREAMINFO is the first metadata block and is present exactly once.
- Exactly one metadata block has the `is_last` flag.
- Block types 0–126 are valid; 127 is forbidden.

### STREAMINFO
- Block/padding sizes in valid ranges.
- Sample rate ≤ 1 048 575 Hz; channels 1–8; bits per sample 4–32.
- MD5 signature presence (all‑zero is a warning).
- Frame size consistency indicators.

### Metadata blocks
- **PADDING**: multiple blocks allowed; all bytes must be zero (RFC §8.3).
- **SEEKTABLE**: correct size (multiple of 18), sorted, no duplicate sample numbers, placeholders at end.
- **VORBIS COMMENT**: valid vendor string, UTF‑8 comments, `NAME=VALUE` format, field names printable ASCII.
- **CUESHEET**: CD‑DA lead‑in ≥ 2 seconds, track number constraints, ISRC validation, index ordering.
- **PICTURE**: valid picture type 0–20, type‑1 must be `image/png`, correct structure.

### Audio frames
- First frame header is parsed and CRC‑8 verified.
- Sync code, reserved bits, block size / sample rate / channel / bit‑depth fields are checked.
- Multi‑frame scanning is intentionally omitted (false positives in compressed data); audio integrity is verified via MD5.

### Streamable subset
Basic checks for bit depth (4–24 bits as info), sample rate, block size limits.

---

## Related Documents

- [RFC 9639](https://datatracker.ietf.org/doc/rfc9639/) — Free Lossless Audio Codec (FLAC), IETF, December 2024.
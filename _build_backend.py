"""Minimal stdlib-only PEP 517 build backend for editable and wheel installs."""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import os
import zipfile
from pathlib import Path

_PKG_NAME = "o_openrouter_bot"
_DIST_NAME = "o_openrouter_bot"
_VERSION = "1.0.0"


def _dist_info_dir() -> str:
    return f"{_DIST_NAME}-{_VERSION}.dist-info"


def _metadata_text() -> str:
    return (
        "Metadata-Version: 2.1\n"
        f"Name: o-openrouter-bot\n"
        f"Version: {_VERSION}\n"
        "Summary: Strictly $0 general-information OpenMausBot powered by OpenRouter free models (octl)\n"
        "Requires-Python: >=3.11\n"
    )


def _entry_points_text() -> str:
    return "[console_scripts]\noctl = octl.cli:main\n"


def _record_row(path: str, data: bytes) -> list[str]:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
    return [path, f"sha256={digest}", str(len(data))]


def build_wheel(wheel_directory: str, config_settings=None, metadata_directory=None) -> str:
    whl_name = f"{_DIST_NAME}-{_VERSION}-py3-none-any.whl"
    whl_path = Path(wheel_directory) / whl_name
    dist_info = _dist_info_dir()
    records: list[list[str]] = []

    with zipfile.ZipFile(whl_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        pkg_dir = Path("octl")
        for file_path in sorted(pkg_dir.rglob("*.py")):
            if "__pycache__" in file_path.parts:
                continue
            arcname = file_path.as_posix()
            data = file_path.read_bytes()
            zf.writestr(arcname, data)
            records.append(_record_row(arcname, data))

        meta = _metadata_text().encode("utf-8")
        zf.writestr(f"{dist_info}/METADATA", meta)
        records.append(_record_row(f"{dist_info}/METADATA", meta))

        wheel_meta = b"Wheel-Version: 1.0\nGenerator: _build_backend\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
        zf.writestr(f"{dist_info}/WHEEL", wheel_meta)
        records.append(_record_row(f"{dist_info}/WHEEL", wheel_meta))

        ep = _entry_points_text().encode("utf-8")
        zf.writestr(f"{dist_info}/entry_points.txt", ep)
        records.append(_record_row(f"{dist_info}/entry_points.txt", ep))

        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerows(records)
        writer.writerow([f"{dist_info}/RECORD", "", ""])
        zf.writestr(f"{dist_info}/RECORD", buf.getvalue().encode("utf-8"))

    return whl_name


def build_editable(wheel_directory: str, config_settings=None, metadata_directory=None) -> str:
    whl_name = f"{_DIST_NAME}-{_VERSION}-py3-none-any.whl"
    whl_path = Path(wheel_directory) / whl_name
    dist_info = _dist_info_dir()
    records: list[list[str]] = []

    with zipfile.ZipFile(whl_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        pth_data = (os.path.abspath(".") + "\n").encode("utf-8")
        pth_name = f"{_PKG_NAME}.pth"
        zf.writestr(pth_name, pth_data)
        records.append(_record_row(pth_name, pth_data))

        meta = _metadata_text().encode("utf-8")
        zf.writestr(f"{dist_info}/METADATA", meta)
        records.append(_record_row(f"{dist_info}/METADATA", meta))

        wheel_meta = b"Wheel-Version: 1.0\nGenerator: _build_backend\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
        zf.writestr(f"{dist_info}/WHEEL", wheel_meta)
        records.append(_record_row(f"{dist_info}/WHEEL", wheel_meta))

        ep = _entry_points_text().encode("utf-8")
        zf.writestr(f"{dist_info}/entry_points.txt", ep)
        records.append(_record_row(f"{dist_info}/entry_points.txt", ep))

        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerows(records)
        writer.writerow([f"{dist_info}/RECORD", "", ""])
        zf.writestr(f"{dist_info}/RECORD", buf.getvalue().encode("utf-8"))

    return whl_name


def get_requires_for_build_wheel(config_settings=None) -> list[str]:
    return []


def get_requires_for_build_editable(config_settings=None) -> list[str]:
    return []

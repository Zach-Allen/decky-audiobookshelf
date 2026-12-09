"""Create a Decky-compatible release zip from the verified build output."""

from __future__ import annotations

import json
import os
import stat
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_NAME = "decky-audiobookshelf"
# ELF e_machine values for the players a release can bundle. x86_64 keeps the
# historical unsuffixed ZIP name used by existing Steam Deck download links.
ZIP_SUFFIX_BY_ELF_MACHINE = {0x3E: "", 0xB7: "-arm64"}


def zip_suffix(player: Path) -> str:
    header = player.read_bytes()[:20]
    if header[:4] != b"\x7fELF" or header[5] != 1:
        raise SystemExit(f"{player.name} is not a little-endian ELF executable")
    machine = int.from_bytes(header[18:20], "little")
    if machine not in ZIP_SUFFIX_BY_ELF_MACHINE:
        raise SystemExit(f"{player.name} targets unsupported ELF machine {machine:#x}")
    return ZIP_SUFFIX_BY_ELF_MACHINE[machine]


def iter_payload_files():
    required = [
        ROOT / "dist" / "index.js",
        ROOT / "main.py",
        ROOT / "package.json",
        ROOT / "plugin.json",
        ROOT / "LICENSE",
        ROOT / "THIRD_PARTY_NOTICES.md",
        ROOT / "README.md",
    ]
    for path in required:
        if not path.is_file():
            raise SystemExit(f"Required release file is missing: {path.relative_to(ROOT)}")
        yield path

    yield from sorted((ROOT / "py_modules" / "abs_player_core").glob("*.py"))

    bundled_player = ROOT / "bin" / "mpv"
    if bundled_player.is_file():
        if not os.access(bundled_player, os.X_OK):
            raise SystemExit("bin/mpv exists but is not executable")
        yield bundled_player
    else:
        print("Warning: bin/mpv is not bundled; the Deck must provide mpv on PATH.")


def main():
    metadata = json.loads((ROOT / "package.json").read_text())
    version = metadata["version"]
    output_dir = ROOT / "out"
    output_dir.mkdir(exist_ok=True)
    bundled_player = ROOT / "bin" / "mpv"
    suffix = zip_suffix(bundled_player) if bundled_player.is_file() else ""
    output_path = output_dir / f"{PACKAGE_NAME}-{version}{suffix}.zip"

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source in iter_payload_files():
            relative = source.relative_to(ROOT)
            destination = Path(PACKAGE_NAME) / relative
            info = zipfile.ZipInfo.from_file(source, str(destination))
            if relative == Path("bin/mpv"):
                info.external_attr = (stat.S_IFREG | 0o755) << 16
            with source.open("rb") as handle:
                archive.writestr(info, handle.read(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    print(output_path)


if __name__ == "__main__":
    main()

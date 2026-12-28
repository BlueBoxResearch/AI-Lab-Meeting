"""Build the stand-alone lab-meeting skill from a small, explicit file list."""

import argparse
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "lab-meeting"
FILES = ("SKILL.md", "agents/openai.yaml", "scripts/meeting.py", "scripts/providers.py",
         "scripts/antigravity.py", "assets/light-or-heat.html")


def build(destination: Path) -> Path:
    sources = {name: SKILL / name for name in FILES}
    sources["LICENSE"] = ROOT / "LICENSE"
    payload = {}
    for name, source in sources.items():
        if source.is_symlink() or source.resolve() != source or not source.is_file():
            raise ValueError(f"Expected a regular file: {name}")
        payload["lab-meeting/" + name] = source.read_bytes()
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / "lab-meeting.zip"
    with zipfile.ZipFile(archive, "x") as z:
        for name, data in payload.items():
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(archive) as z:
        if z.namelist() != list(payload) or any(z.read(k) != v for k, v in payload.items()):
            raise ValueError("Archive verification failed.")
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="Use an empty output directory.")
    archive = build(parser.parse_args().destination)
    print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name)

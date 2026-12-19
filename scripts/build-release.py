"""Build the marketplace payload and the standalone MoviePilot local repository."""
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

PLUGIN_ID = "MTeamBonusFlow"
SOURCE = "plugins.v3/mteambonusflow"
root = Path(__file__).resolve().parents[1]
index = json.loads((root / "package.v3.json").read_text(encoding="utf-8"))
version = index[PLUGIN_ID]["version"]
expected_tag = f"{PLUGIN_ID}_v{version}"
if len(sys.argv) != 3 or sys.argv[1] != expected_tag:
    sys.exit(f"Usage: python scripts/build-release.py {expected_tag} OUTPUT_DIR")

destination = Path(sys.argv[2])
destination.mkdir(parents=True, exist_ok=True)
tracked = subprocess.check_output(
    ["git", "ls-files", "-z", SOURCE], cwd=root
).decode().strip("\0").split("\0")
assert f"{SOURCE}/dist/assets/remoteEntry.js" in tracked

with ZipFile(destination / f"{PLUGIN_ID}-{version}.zip", "w", ZIP_DEFLATED) as manual, ZipFile(
    destination / f"{PLUGIN_ID.lower()}_v{version}.zip", "w", ZIP_DEFLATED
) as market:
    for filename in tracked:
        manual.write(root / filename, f"mteam-bonus/{filename}")
        relative = PurePosixPath(filename).relative_to(SOURCE)
        market.write(root / filename, f"{PLUGIN_ID.lower()}/{relative}")
    for filename in ["LICENSE", "package.v3.json", "icons/gold.png"]:
        manual.write(root / filename, f"mteam-bonus/{filename}")
    market.write(root / "LICENSE", f"{PLUGIN_ID.lower()}/LICENSE")

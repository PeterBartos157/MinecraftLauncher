import os
import re
from pathlib import Path

sha = os.environ["GITHUB_SHA"]
if not re.fullmatch(r"[0-9a-f]{40}", sha):
    raise ValueError("Invalid commit SHA")
Path("launcher/build_info.py").write_text(f'BUILD_COMMIT = "{sha}"\n', encoding="utf-8")

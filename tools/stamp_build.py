"""Embed the current commit in a release build."""

import os
import re
from pathlib import Path

sha = os.environ["GITHUB_SHA"]
if not re.fullmatch(r"[0-9a-f]{40}", sha):
    raise ValueError("Invalid commit SHA")
content = f'"""Identify the release build commit."""\nBUILD_COMMIT = "{sha}"\n'
Path("launcher/build_info.py").write_text(content, encoding="utf-8")

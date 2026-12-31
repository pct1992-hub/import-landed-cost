"""Remove icon styles that the HTML reports don't use. Quarto runs this after rendering. Author: Peter Thompson"""
import re
from pathlib import Path

for path in Path(__file__).resolve().parent.glob("*.html"):
    text = path.read_text(encoding="utf-8")
    used = set(re.findall(r"bi-[a-z0-9-]+", re.sub(r"\.bi-[a-z0-9-]+::before", "", text)))
    path.write_text(re.sub(r"\.(bi-[a-z0-9-]+)::before\s*\{[^}]*\}\s*", lambda m: m.group(0) if m.group(1) in used else "", text), encoding="utf-8", newline="\n")

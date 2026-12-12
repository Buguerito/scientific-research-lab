"""Ejecutar desde el directorio raíz para generar la nota de ejemplo."""
import subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
tex = ["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
for command in [tex, ["bibtex", "main"], tex, tex]:
    subprocess.run(command, cwd=here, check=True, timeout=90)

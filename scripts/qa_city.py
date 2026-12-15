"""Uso: python scripts/qa_city.py [carpeta] -> escribe <carpeta>/qa-report.md y sale con 1 si hay problemas."""
import pathlib
import sys

from city import cityops

out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("out/city")
report, problems = cityops.qa_report(out)
(out / "qa-report.md").write_text(report, encoding="utf-8")
print(report.split("\n\n")[0], "|", f"problemas: {problems}")
sys.exit(1 if problems else 0)

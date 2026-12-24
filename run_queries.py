"""Run every query in queries.sql against bluestock_mf.db and save results."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

conn = sqlite3.connect("bluestock_mf.db")
sql = Path("queries.sql").read_text(encoding="utf-8")
blocks = [b.strip() for b in re.split(r"(?m)^-- (?=Q\d+:)", sql) if b.strip().startswith("Q")]
out_lines = []
for block in blocks:
    title, _, query = block.partition("\n")
    df = pd.read_sql_query(query.strip().rstrip(";"), conn)
    print(f"\n=== {title} ({len(df)} rows) ===")
    print(df.head(12).to_string(index=False))
    out_lines += [f"## {title}", "", df.head(20).to_markdown(index=False)
                  if hasattr(df, "to_markdown") else df.head(20).to_string(index=False), ""]
Path("reports").mkdir(exist_ok=True)
Path("reports/query_results.md").write_text("\n".join(out_lines), encoding="utf-8")
print("\nSaved reports/query_results.md")

#!/usr/bin/env python3
"""
Extract  (filename *.jpg)   timestamp   prompt   style
from   prompts.log  ➜  SQLite table  images(filename PRIMARY KEY, ts, prompt, style)
"""
import re, sqlite3, sys, pathlib, csv

log_path, db_path = map(pathlib.Path, sys.argv[1:3])

rx = re.compile(
    r'(?P<name>\d{4}_\d{2}_\d{2}_\d{2}_\d{2}_\d{2}_[0-9a-f]+)\.jpgDate'
    r'.*?Time:\s*(?P<ts>\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2})'
    r'.*?Prompt:\s*(?P<prompt>.*?)(?:;|$)'
)

# New regex to extract style name
style_rx = re.compile(r'Style Name\s+([\w\s]+?)(?:;|$)')

with sqlite3.connect(db_path) as db, log_path.open(encoding="utf‑8") as fh:
    db.execute("""CREATE TABLE IF NOT EXISTS images(
                     filename TEXT PRIMARY KEY,
                     ts       TEXT,
                     prompt   TEXT,
                     style    TEXT)""")  # Added style column
    db.execute("CREATE INDEX IF NOT EXISTS ts_idx ON images(ts)")
    
    rows = []
    for line in fh:
        if m := rx.search(line):
            # Extract style name separately
            style_match = style_rx.search(line)
            style = style_match.group(1).strip() if style_match else ""
            rows.append((m["name"] + ".jpg", m["ts"], m["prompt"].strip(), style))
    
    db.executemany("INSERT OR IGNORE INTO images VALUES (?,?,?,?)", rows)
    db.commit()

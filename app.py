from flask import Flask, render_template, request, send_from_directory, url_for
import math, sqlite3, pathlib, os

BASE_DIR   = pathlib.Path(__file__).parent          # directory containing app.py
IMAGE_DIR  = BASE_DIR / "logo-image"               # logo-image sub‑folder
DB_PATH    = BASE_DIR / "images.db"

PER_PAGE    = 5                                            # tweak freely

app = Flask(__name__)

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    page   = max(int(request.args.get("p", 1)), 1)
    offset = (page - 1) * PER_PAGE
    
    # Get style filter if provided
    style_filter = request.args.get("style", "")
    
    conn   = db()
    
    # Apply style filter if provided
    if style_filter:
        rows = conn.execute(
                "SELECT * FROM images WHERE style = ? ORDER BY ts LIMIT ? OFFSET ?",
                (style_filter, PER_PAGE, offset)
             ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM images WHERE style = ?", 
                            (style_filter,)).fetchone()[0]
    else:
        rows = conn.execute(
                "SELECT * FROM images ORDER BY ts LIMIT ? OFFSET ?",
                (PER_PAGE, offset)
             ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM images").fetchone()[0]
    
    # Get all available styles for filter dropdown
    styles = conn.execute("SELECT DISTINCT style FROM images ORDER BY style").fetchall()
    
    pages  = math.ceil(total / PER_PAGE)
    return render_template("index.html",
                           rows=rows, page=page, pages=pages,
                           styles=styles, current_style=style_filter)

@app.route("/img/<path:fname>")
def img(fname):
    return send_from_directory(IMAGE_DIR, fname, conditional=True)

if __name__ == "__main__":
    app.run(port=8000, threaded=True)
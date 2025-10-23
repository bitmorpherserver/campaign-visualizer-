#!/usr/bin/env python3
"""
OOP-based tool to extract specific fields from a JSON Lines log file
and persist the data into an SQLite database using the Repository Pattern.

The database stores: filename (PK), timestamp, prompt, store_id, and color_id.

Usage:
    python log_processor_jsonl.py <path_to_jsonl_log> <path_to_sqlite_db>
"""
import json
import sqlite3
import sys
import pathlib
from typing import List, Dict, Any, Tuple

# --- Data Repository Class ---

class ImageRepository:
    """
    Handles persistence logic, managing the SQLite database connection,
    schema creation, and data insertion.
    """
    def __init__(self, db_path: pathlib.Path):
        """Initializes the repository and establishes a connection."""
        self.db_path = db_path
        self.conn = None

    def connect(self):
        """Establishes the SQLite connection."""
        parent_dir = self.db_path.parent

        try:
            self.conn = sqlite3.connect(self.db_path)
        except sqlite3.Error as e:
            print(f"Database connection error: {e}", file=sys.stderr)
            raise

    def initialize_schema(self):
        """Creates the 'images' table with the required columns."""
        if not self.conn:
            raise ConnectionError("Database connection not established.")

        cursor = self.conn.cursor()
        
        # New schema based on user request: prompt, store_id (request_id), color_id, time (ts)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS images(
                filename    TEXT PRIMARY KEY,
                ts          TEXT,
                prompt      TEXT,
                style_id    INTEGER,
                color_id    INTEGER
            )
        """)
        
        # Create an index on the timestamp for efficient time-based queries
        cursor.execute("CREATE INDEX IF NOT EXISTS ts_idx ON images(ts)")
        self.conn.commit()

    def insert_images(self, data_rows: List[Tuple[str, str, str, int, int]]):
        """
        Inserts extracted data into the images table.
        Uses INSERT OR IGNORE based on the filename PRIMARY KEY.
        """
        if not self.conn:
            raise ConnectionError("Database connection not established.")

        # The structure of data_rows should match (filename, ts, prompt, store_id, color_id)
        insert_query = "INSERT OR IGNORE INTO images VALUES (?, ?, ?, ?, ?)"

        cursor = self.conn.cursor()
        cursor.executemany(insert_query, data_rows)
        self.conn.commit()
        return cursor.rowcount

    def close(self):
        """Closes the database connection."""
        if self.conn:
            self.conn.close()

# --- Log Processing Class ---

class LogProcessor:
    """
    Handles reading the JSON Lines log file and extracting the required fields
    for persistence.
    """
    def __init__(self, log_path: pathlib.Path):
        """Initializes with the log file path."""
        self.log_path = log_path

    def extract_data(self) -> List[Tuple[str, str, str, int, int]]:
        """
        Reads the JSONL file, extracts metadata, and returns a list of tuples
        ready for database insertion.
        """
        if not self.log_path.exists():
            print(f"Error: Log file not found at {self.log_path} {sys.stderr}", file=sys.stderr)
            return []

        rows: List[Tuple[str, str, str, str, int]] = []
        # print(rows)
        with self.log_path.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    data: Dict[str, Any] = json.loads(line)
                    request = data.get('request', {})
                    response = data.get('response', {})
                    
                    # 1. Filename (Primary Key) - extracts the base name from the URL
                    image_urls = response.get('output_image_urls', [])
                    # if not image_urls:
                    #     continue
                    full_path = image_urls[0]
                    filename = pathlib.Path(full_path).name
                    # print(filename)

                    # 2. Timestamp (time)
                    ts = data.get('timestamp')

                    # 3. Prompt
                    prompt = request.get('prompt')

                    # 4. Store ID (Using request_id as the most suitable unique session identifier)
                    style_id = request.get('style_id', 1)

                    # 5. Color ID
                    # We cast to int for better storage, handling missing/None by defaulting to -1 or skipping.
                    color_id_raw = request.get('color_id')
                    color_id = int(color_id_raw) if color_id_raw is not None else -1

                    # Ensure essential fields are present before appending
                    if ts and prompt and filename:
                        rows.append((
                            filename,
                            ts,
                            prompt.strip(),
                            style_id,
                            color_id
                        ))
                    
                except json.JSONDecodeError as e:
                    print(f"Warning: Skipping malformed JSON line: {e}", file=sys.stderr)
                except Exception as e:
                    print(f"Warning: Skipping line due to unexpected error: {e}", file=sys.stderr)

        return rows

# --- Main Execution Block ---

def main():
    """Coordinates the data extraction and persistence processes."""
    # if len(sys.argv) < 3:
    #     print(f"Usage: {sys.argv[0]} <path_to_jsonl_log> <path_to_sqlite_db>", file=sys.stderr)
    #     sys.exit(1)
        
    # log_path, db_path = map(pathlib.Path, sys.argv[1:3])
    log_path = pathlib.Path("/home/gambler/Documents/poster_visualizer/updated-code/log/ai_logo_flux/txt2poster.jsonl")
    db_path =pathlib.Path("/home/gambler/Documents/poster_visualizer/updated-code/db/image_visualizer.db")
    # 1. Data Extraction
    processor = LogProcessor(log_path)
    data_to_insert = processor.extract_data()

    if not data_to_insert:
        print("No valid data found to process. Exiting.")
        return

    # 2. Database Persistence (using the Repository)
    repository = ImageRepository(db_path)
    try:
        repository.connect()
        repository.initialize_schema()
        
        inserted_count = repository.insert_images(data_to_insert)
        
        print(f"Processed {len(data_to_insert)} total entries.")
        print(f"Inserted/Updated {inserted_count} new records into {db_path}.")

    except Exception as e:
        print(f"A critical error occurred during database operation: {e}", file=sys.stderr)
    finally:
        repository.close()


if __name__ == "__main__":
    main()

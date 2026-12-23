# config.py = project settings in ONE file.
# Other files will do: from config import DB_PATH
# so we never hard-code the database path in 10 different places.

from pathlib import Path
import os

from dotenv import load_dotenv

# If a file named ".env" exists in this folder, load values from it
# (later: OPENAI_API_KEY). If there is no .env yet, this does nothing bad.
load_dotenv()

# Folder that contains THIS file, e.g. D:\Mine\PYTHON\smart_inventory
BASE_DIR = Path(__file__).resolve().parent

# SQLite database will be this file. It is created later, not now.
# SQLite is just a file on disk — you do not install a separate database server.
DB_PATH = BASE_DIR / "business.db"

# Optional AI settings. Empty string if you have not created .env yet.
# The inventory app will still work without a key.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
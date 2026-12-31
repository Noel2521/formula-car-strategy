import os

from dotenv import load_dotenv

load_dotenv()
STEP = float(os.getenv("STEP_M", "2"))
SECTOR = float(os.getenv("SECTOR_M", "150"))

import os

import requests
from dotenv import load_dotenv

load_dotenv()
URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


def analyse(csv: bytes | None, ref=None, cmp=None) -> dict:
    files = {"file": ("session.csv", csv)} if csv else None
    data = {k: v for k, v in {"ref": ref, "cmp": cmp}.items() if v is not None}
    reply = requests.post(f"{URL}/analyse", files=files, data=data, timeout=30)
    if reply.status_code == 422:
        raise ValueError(reply.json()["detail"])
    reply.raise_for_status()
    return reply.json()

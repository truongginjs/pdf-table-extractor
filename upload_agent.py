import requests
import sys
from pathlib import Path

SERVER = "http://localhost:8000"
ENDPOINT = f"{SERVER}/extract"


def upload(pdf_path: str):
    p = Path(pdf_path)
    if not p.exists():
        print(f"File not found: {pdf_path}")
        return 1
    with p.open("rb") as f:
        files = {"file": (p.name, f, "application/pdf")}
        resp = requests.post(ENDPOINT, files=files)
    try:
        print(resp.status_code)
        print(resp.json())
    except Exception:
        print(resp.text)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python upload_agent.py <pdf-path>")
        sys.exit(1)
    sys.exit(upload(sys.argv[1]))

import subprocess
import time
import requests
from datetime import datetime

API_URL = "http://localhost:8000/watchlists/1/snapshot"
INTERVAL_SECONDS = 900  # 15 min
TOTAL_DURATION = 4 * 60 * 60  # 4 hours

def start_backend():
    return subprocess.Popen(
        ["python3", "-m", "uvicorn", "app.main:app", "--reload"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
def collect_snapshots():
    start_time = time.time()

    while time.time() - start_time < TOTAL_DURATION:
        try:
            res = requests.post(API_URL, timeout=30)
            print(f"[{datetime.now()}] Status:", res.status_code)
        except Exception as e:
            print(f"[{datetime.now()}] ERROR:", str(e))

        time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    print("Starting backend...")
    backend_process = start_backend()

    time.sleep(5)  # give backend time to boot

    print("Starting snapshot collection...")
    collect_snapshots()

    print("Stopping backend...")
    backend_process.terminate()

import os
import time
import json
import requests

PI_WEBAPI_BASE = os.getenv("PI_WEBAPI_BASE", "https://pivision.plnindonesiapower.co.id/piwebapi")
WEB_IDS = [w.strip() for w in os.getenv("PI_WEB_IDS", "").split(",") if w.strip()]
POLL_SECONDS = int(os.getenv("PI_POLL_SECONDS", "10"))
OUT_FILE = os.getenv("PI_SNAPSHOT_FILE", "latest_gt21.json")

def fetch_batch(session: requests.Session) -> dict:
    results = {}
    for wid in WEB_IDS:
        url = f"{PI_WEBAPI_BASE}/streams/{wid}/value"
        resp = session.get(url, timeout=10)
        resp.raise_for_status()
        payload = resp.json()
        results[wid] = {
            "timestamp": payload.get("Timestamp"),
            "value": payload.get("Value"),
            "good": payload.get("Good", True),
        }
    return {"fetched_at": time.strftime("%Y-%m-%d %H:%M:%S WIB"), "tags": results}

def main():
    session = requests.Session()
    token = os.getenv("PI_BEARER_TOKEN", "")
    if token:
        session.headers["Authorization"] = f"Bearer {token}"

    # Jika di Windows domain internal dan memang butuh Kerberos/NTLM, aktifkan secara lokal saja:
    if os.name == "nt" and os.getenv("PI_USE_KERBEROS", "0") == "1":
        from requests_kerberos import HTTPKerberosAuth  # atau auth internal yang disetujui IT
        session.auth = HTTPKerberosAuth()

    while True:
        try:
            snap = fetch_batch(session)
            with open(OUT_FILE, "w", encoding="utf-8") as f:
                json.dump(snap, f, ensure_ascii=False, indent=2)
            print(snap["fetched_at"], "OK -", len(snap["tags"]), "tags")
        except Exception as exc:
            print(time.strftime("%H:%M:%S"), "ERROR:", exc)
        time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    main()

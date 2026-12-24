import os
import platform
import requests

def fetch_pi_snapshot(url: str) -> dict:
    headers = {}
    token = os.getenv("PI_API_TOKEN", "")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    auth = None
    if platform.system() == "Windows" and os.getenv("PI_USE_SSPI", "0") == "1":
        from requests_negotiate_sspi import HttpNegotiateAuth  # hanya di Windows lokal
        auth = HttpNegotiateAuth()

    resp = requests.get(url, headers=headers, auth=auth, timeout=10)
    resp.raise_for_status()
    return resp.json()

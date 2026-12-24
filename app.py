import os
import platform
import requests

def fetch_pi_snapshot(url: str) -> dict:
    headers = {}
    api_key = os.getenv("PI_API_KEY", "")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    auth = None
    if platform.system() == "Windows" and os.getenv("PI_USE_SSPI", "0") == "1":
        try:
            from requests_negotiate_sspi import HttpNegotiateAuth
            auth = HttpNegotiateAuth()
        except ImportError:
            auth = None

    resp = requests.get(url, headers=headers, auth=auth, timeout=10)
    resp.raise_for_status()
    return resp.json()

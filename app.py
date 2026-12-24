import json
import os
from datetime import datetime, timezone, timedelta
import pandas as pd
import requests
import streamlit as st

WIB = timezone(timedelta(hours=7))

st.set_page_config(
    page_title="PGT2-GT-2-1 Generator — Real-Time Monitor",
    layout="wide",
)

# Konfigurasi lewat Environment Variables / Streamlit Secrets (jangan hardcode kredensial)
FEED_URL = os.getenv("PI_FEED_URL", "").strip()
FEED_TOKEN = os.getenv("PI_FEED_TOKEN", "").strip()
POLL_SECONDS = max(3, int(os.getenv("PI_POLL_SECONDS", "10")))
VERIFY_SSL = os.getenv("PI_VERIFY_SSL", "true").lower() == "true"


def now_wib() -> str:
    return datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S WIB")


def fetch_feed(url: str, token: str, verify_ssl: bool) -> tuple[dict | None, str | None]:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        resp = requests.get(url, headers=headers, timeout=5, verify=verify_ssl)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            return None, "Format JSON tidak sesuai (diharapkan object)."
        return data, None
    except requests.Timeout:
        return None, "Timeout (5s) saat menghubungi feed PI. Pastikan URL dapat diakses dari Cloud."
    except requests.RequestException as exc:
        return None, f"Gagal mengambil feed: {exc}"
    except json.JSONDecodeError:
        return None, "Respons bukan JSON yang valid."


def demo_payload() -> dict:
    t = datetime.now(WIB)
    base = 148.0 + (t.second % 10) * 0.35
    return {
        "fetched_at": now_wib(),
        "source": "DEMO (tanpa koneksi langsung ke PI Vision internal)",
        "tags": {
            "MW_ACTIVE": round(base, 2),
            "MVAR_REACTIVE": round(42.0 + (t.second % 6) * 0.4, 2),
            "VOLTAGE_KV": round(15.7 + (t.second % 4) * 0.02, 2),
            "STATOR_TEMP_C": round(68.0 + (t.second % 5) * 0.3, 1),
        },
    }


st.title("PGT2-GT-2-1 Generator — Real-Time Monitor")
st.caption("Sumber display rujukan: PI Vision PGT2-GT-2-1-GENERATOR (via feed/snapshot, bukan scraping langsung dari Cloud)")

with st.sidebar:
    st.header("Pengaturan")
    mode = st.radio(
        "Sumber Data",
        options=["Feed JSON / API", "Demo / Simulasi"],
        index=0 if FEED_URL else 1,
    )
    interval = st.slider("Interval Refresh (detik)", min_value=3, max_value=60, value=POLL_SECONDS)
    feed_url_input = st.text_input("PI_FEED_URL", value=FEED_URL, placeholder="https://.../latest_gt21.json")
    st.text("Status Auth: Token via env/secrets")


@st.fragment(run_every=interval)
def live_section(selected_mode: str, url: str) -> None:
    err = None
    if selected_mode == "Demo / Simulasi" or not url:
        payload = demo_payload()
        if selected_mode == "Feed JSON / API" and not url:
            err = "PI_FEED_URL belum diisi. Menampilkan data simulasi sementara."
    else:
        payload, err = fetch_feed(url, FEED_TOKEN, VERIFY_SSL)
        if payload is None:
            payload = demo_payload()

    col_s1, col_s2 = st.columns([2, 1])
    col_s1.write(f"**Sumber:** {payload.get('source', url)}")
    col_s2.write(f"**Update:** {payload.get('fetched_at', now_wib())}")

    if err:
        st.warning(err)

    tags = payload.get("tags", {})
    if isinstance(tags, dict) and tags:
        items = list(tags.items())
        cols = st.columns(min(4, len(items)))
        for idx, (k, v) in enumerate(items):
            cols[idx % len(cols)].metric(label=str(k), value=str(v))

        df = pd.DataFrame([{"Tag": k, "Value": v} for k, v in items])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada data tag pada payload.")


live_section(mode, feed_url_input.strip())

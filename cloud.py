"""Puts the finished card into Cloudflare Workers KV (and reads what's there now).

Needs the CLOUDFLARE_API_TOKEN secret (a token with Workers KV Storage: Edit).
"""
import json
import os

import requests

import settings as S

API = (f"https://api.cloudflare.com/client/v4/accounts/{S.CLOUDFLARE_ACCOUNT_ID}"
       f"/storage/kv/namespaces/{S.KV_NAMESPACE_ID}/values/")


def _headers():
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not token:
        return None
    return {"Authorization": f"Bearer {token}"}


def available():
    return _headers() is not None


def current_status():
    """The status.json that's in KV right now, or None."""
    response = requests.get(API + "status.json", headers=_headers(), timeout=30)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()


def upload(folder):
    """Uploads the card files. status.json goes last, so the Feather never sees a
    status for a card that isn't there yet."""
    headers = _headers()
    for name in ("card.pwg", "card.png", "status.json"):
        data = (folder / name).read_bytes()
        response = requests.put(API + name, headers=headers, data=data, timeout=60)
        result = response.json() if response.content else {}
        if not response.ok or not result.get("success", False):
            raise RuntimeError(f"Upload of {name} failed: {response.status_code} {result}")
        print(f"Uploaded {name} ({len(data):,} bytes)")
    return json.loads((folder / "status.json").read_text())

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
    status for a card that isn't there yet. Each file is read back and compared,
    so a scrambled upload fails the build instead of reaching the printer."""
    headers = _headers()
    for name in ("card.pwg", "card.png", "status.json"):
        data = (folder / name).read_bytes()
        # Sent as a file (multipart form) so binary data arrives byte-for-byte.
        response = requests.put(API + name, headers=headers, timeout=60, files={
            "value": (name, data, "application/octet-stream"),
            "metadata": (None, "{}", "application/json"),
        })
        result = response.json() if response.content else {}
        if not response.ok or not result.get("success", False):
            raise RuntimeError(f"Upload of {name} failed: {response.status_code} {result}")
        check = requests.get(API + name, headers=headers, timeout=60)
        if check.content != data:
            raise RuntimeError(f"{name} came back different ({len(check.content):,} bytes "
                               f"instead of {len(data):,})")
        print(f"Uploaded and checked {name} ({len(data):,} bytes)")
    return json.loads((folder / "status.json").read_text())

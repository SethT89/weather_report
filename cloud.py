"""Puts the finished card into Cloudflare Workers KV (and reads what's there now).

Needs the CLOUDFLARE_API_TOKEN secret (a token with Workers KV Storage: Edit).
"""
import json
import os
import time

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


def _put(name, data, headers):
    # Sent as a file (multipart form) so binary data arrives byte-for-byte.
    response = requests.put(API + name, headers=headers, timeout=60, files={
        "value": (name, data, "application/octet-stream"),
        "metadata": (None, "{}", "application/json"),
    })
    result = response.json() if response.content else {}
    if not response.ok or not result.get("success", False):
        raise RuntimeError(f"Upload of {name} failed: {response.status_code} {result}")


def _wait_until_live(name, data, headers, timeout=150):
    """KV can keep serving the old copy for up to about a minute after a write.
    Keep reading until the new copy comes back, byte for byte."""
    give_up = time.monotonic() + timeout
    while True:
        check = requests.get(API + name, headers=headers, timeout=60)
        if check.ok and check.content == data:
            return
        if time.monotonic() > give_up:
            raise RuntimeError(f"{name} still isn't the new copy after {timeout} s "
                               f"({len(check.content):,} bytes instead of {len(data):,})")
        time.sleep(10)


def upload(folder):
    """Uploads the card and its picture, waits until both are live everywhere, then
    uploads status.json. So the Feather never sees a status for a card that isn't
    there yet, and a scrambled upload fails the build instead of reaching the printer."""
    headers = _headers()
    files = {name: (folder / name).read_bytes() for name in ("card.pwg", "card.png", "status.json")}
    for name in ("card.pwg", "card.png"):
        _put(name, files[name], headers)
        print(f"Uploaded {name} ({len(files[name]):,} bytes)")
    for name in ("card.pwg", "card.png"):
        _wait_until_live(name, files[name], headers)
        print(f"Checked {name}: live")
    _put("status.json", files["status.json"], headers)
    _wait_until_live("status.json", files["status.json"], headers)
    print("Uploaded and checked status.json")
    return json.loads(files["status.json"])

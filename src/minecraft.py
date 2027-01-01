import json
from urllib.request import urlopen

VERSION_LIST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"


def latest_release() -> dict:
    listed = json.loads(download(VERSION_LIST))
    latest = listed["latest"]["release"]
    details = next(
        version["url"] for version in listed["versions"] if version["id"] == latest
    )
    return json.loads(download(details))


def download(url: str) -> bytes:
    with urlopen(url) as response:
        return response.read()

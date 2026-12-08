"""Import ABI-matched JNI libraries from digest-pinned upstream releases."""
import hashlib
import os
from pathlib import Path
import shutil
import urllib.request
import zipfile

root = Path(__file__).resolve().parent
cache = Path(os.environ.get("MOON_APK_CACHE", root / ".gradle" / "audio-inputs"))
cache.mkdir(parents=True, exist_ok=True)
inputs = [
    ("moonlight-stream/moonlight-android", "v12.2", "app-nonRoot-release.apk",
     "a871f6190365386ef3ac5722a016d4da015ee1555631ec257f6e5dc3f4a45fe0",
     ["armeabi-v7a", "arm64-v8a"], "libmoonlight-core.so"),
    ("kefrens/ariane-android", "v1.1.0", "Ariane-1.1.0-armeabi-v7a.apk",
     "b7f59420600151856641c8947550d083ce30632c6fbcf759657b3776eaf604fd",
     ["armeabi-v7a"], "libmoonlight-ptenc.so"),
    ("kefrens/ariane-android", "v1.1.0", "Ariane-1.1.0-arm64-v8a.apk",
     "e7f107443339a9a430a56a9d891e03c75b13986d687c622cb8655a98152685e3",
     ["arm64-v8a"], "libmoonlight-ptenc.so"),
]
for repo, tag, filename, digest, abis, lib in inputs:
    apk = cache / filename
    if not apk.exists():
        url = f"https://github.com/{repo}/releases/download/{tag}/{filename}"
        with urllib.request.urlopen(url) as response, apk.open("wb") as target:
            shutil.copyfileobj(response, target)
    if hashlib.sha256(apk.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"Digest mismatch: {apk}. Remove the cached file and retry.")
    with zipfile.ZipFile(apk) as archive:
        for abi in abis:
            target = root / "app/src/main/jniLibs" / abi / lib
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(f"lib/{abi}/{lib}"))

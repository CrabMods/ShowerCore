"""Check public Forge downloads against the SHA-256 of the tested release JAR."""
import argparse
import hashlib
import json
import re
from urllib.parse import quote
from urllib.request import Request, urlopen


def download(url):
    request = Request(url, headers={"User-Agent": "CrabMods/ShowerCore release verification"})
    return urlopen(request, timeout=45)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha256", help="hash recorded by the packaged-client test")
    parser.add_argument("filename", help="tested JAR filename")
    parser.add_argument("modrinth_version_id")
    parser.add_argument("curseforge_file_id", type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", args.sha256):
        parser.error("Expected a SHA-256 digest")
    if not re.fullmatch(r"showercore-1\.20\.1-[\w.-]+\.jar", args.filename):
        parser.error("Expected a Shower Core Forge 1.20.1 JAR")
    with download("https://api.modrinth.com/v2/version/" + quote(args.modrinth_version_id, safe="")) as stream:
        version = json.load(stream)
    if version["project_id"] != "x4DvxFlV" or "forge" not in version["loaders"] or "1.20.1" not in version["game_versions"]:
        raise SystemExit("Incorrect Modrinth project, loader or game version")
    files = [f for f in version["files"] if f["filename"] == args.filename and f["primary"]]
    if len(files) != 1:
        raise SystemExit("Modrinth primary file does not match the tested filename")
    group, index = divmod(args.curseforge_file_id, 1000)
    urls = {
        "Modrinth": files[0]["url"],
        "CurseForge": f"https://edge.forgecdn.net/files/{group}/{index}/{quote(args.filename)}",
    }
    for platform, url in urls.items():
        digest = hashlib.sha256()
        with download(url) as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != args.sha256.lower():
            raise SystemExit(f"{platform} digest mismatch: {digest.hexdigest()}")
        print(f"{platform} SHA-256 {digest.hexdigest()}")


if __name__ == "__main__":
    main()

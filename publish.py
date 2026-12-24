"""Выпуск обновления. Только для автора: в архив для пользователей не попадает."""
import json, os, re, urllib.request, zipfile, io

BASE = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {".venv", "dist", "build", "__pycache__", ".git"}
SKIP = {"config.json", "publish.py", "publish.bat"}


def pack():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(BASE):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in files:
                if name not in SKIP and not name.endswith((".log", ".zip")):
                    path = os.path.join(folder, name)
                    z.write(path, os.path.relpath(path, BASE))
    return buf.getvalue()


def call(method, url, token, data, kind="application/json"):
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "User-Agent": "SnowGlass",
        "Content-Type": kind, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def main():
    cfg_path = os.path.join(BASE, "update.json")
    with open(cfg_path, encoding="utf-8") as f:
        repo = json.load(f)["repo"] or input("Репозиторий (логин/название): ").strip()
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({"repo": repo}, f)
    # токен хранится вне папки программы, чтобы не уехать пользователям
    key = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "snowglass_token.txt")
    if os.path.exists(key):
        with open(key) as f:
            token = f.read().strip()
    else:
        token = input("Токен GitHub: ").strip()

    ver_path = os.path.join(BASE, "version.py")
    with open(ver_path, encoding="utf-8") as f:
        old = f.read()
    a, b, c = map(int, re.search(r'"(\d+)\.(\d+)\.(\d+)"', old).groups())
    version = f"{a}.{b}.{c + 1}"
    notes = input(f"Что нового в {version}: ")
    with open(ver_path, "w", encoding="utf-8") as f:
        f.write(f'VERSION = "{version}"\n')
    try:
        api = f"https://api.github.com/repos/{repo}/releases"
        rel = call("POST", api, token, json.dumps(
            {"tag_name": "v" + version, "name": version, "body": notes, "draft": True}).encode())
        call("POST", rel["upload_url"].split("{")[0] + "?name=SnowGlass.zip", token, pack(), "application/zip")
        call("PATCH", rel["url"], token, b'{"draft": false}')
    except Exception:
        with open(ver_path, "w", encoding="utf-8") as f:
            f.write(old)
        raise
    with open(key, "w") as f:
        f.write(token)
    print(f"Готово: версия {version} опубликована.")


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print("Ошибка:", ex)

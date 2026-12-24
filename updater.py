"""Обновления из GitHub Releases."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, threading, urllib.request, zipfile

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from version import VERSION

BASE = os.path.dirname(os.path.abspath(__file__))


def number(v):
    return tuple(int(x) for x in v.lstrip("v").split("."))


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "SnowGlass"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def apply(data, target):
    """Ставит архив поверх программы; настройки не трогает, при сбое откатывает."""
    with tempfile.TemporaryDirectory() as tmp:
        new, old = os.path.join(tmp, "new"), os.path.join(tmp, "old")
        archive = os.path.join(tmp, "u.zip")
        with open(archive, "wb") as f:
            f.write(data)
        with zipfile.ZipFile(archive) as z:
            z.extractall(new)
        if not os.path.isfile(os.path.join(new, "main.py")):
            raise ValueError("в архиве нет main.py")
        done = []
        try:
            for folder, _, files in os.walk(new):
                for name in files:
                    rel = os.path.relpath(os.path.join(folder, name), new)
                    if rel == "config.json":
                        continue
                    dst, bak = os.path.join(target, rel), os.path.join(old, rel)
                    existed = os.path.exists(dst)
                    if existed:
                        os.makedirs(os.path.dirname(bak), exist_ok=True)
                        shutil.copy2(dst, bak)
                    done.append((dst, bak if existed else None))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(os.path.join(folder, name), dst)
        except OSError:
            for dst, bak in done:
                shutil.copy2(bak, dst) if bak else os.path.exists(dst) and os.remove(dst)
            raise


class Updater(QObject):
    found = Signal(object, bool)

    def __init__(self, quit_app):
        super().__init__()
        self.quit_app = quit_app
        self.found.connect(self.ask)

    def check(self, manual=False):
        threading.Thread(target=self._check, args=(manual,), daemon=True).start()

    def _check(self, manual):
        try:
            with open(os.path.join(BASE, "update.json"), encoding="utf-8") as f:
                repo = json.load(f)["repo"]
            rel = json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest"))
            if number(rel["tag_name"]) > number(VERSION):
                self.found.emit(rel, manual)
            elif manual:
                self.found.emit("У вас последняя версия.", manual)
        except Exception as ex:  # нет сети или репозиторий не настроен
            if manual:
                self.found.emit(f"Не удалось проверить обновления: {ex}", manual)

    def ask(self, rel, manual):
        if isinstance(rel, str):
            QMessageBox.information(None, "SnowGlass", rel)
            return
        text = f"Доступна версия {rel['tag_name']}.\n\n{rel.get('body') or ''}\n\nОбновить сейчас?"
        if QMessageBox.question(None, "SnowGlass", text) != QMessageBox.Yes:
            return
        try:
            asset = next(a for a in rel["assets"] if a["name"] == "SnowGlass.zip")
            data = get(asset["browser_download_url"])
            digest = asset.get("digest")
            if digest and digest != "sha256:" + hashlib.sha256(data).hexdigest():
                raise ValueError("файл повреждён")
            apply(data, BASE)
        except Exception as ex:
            QMessageBox.warning(None, "SnowGlass", f"Обновить не получилось: {ex}")
            return
        marker = os.path.join(BASE, ".venv", ".deps2")
        if os.path.exists(marker):
            os.remove(marker)  # run.bat доустановит новые библиотеки
        if sys.platform == "win32":
            subprocess.Popen('cmd /c "timeout /t 4 /nobreak >nul & call run.bat"', cwd=BASE,
                             creationflags=subprocess.CREATE_NEW_CONSOLE)
        self.quit_app()

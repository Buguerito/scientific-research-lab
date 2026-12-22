"""Explicit local installation of selected Git blobs. Never runs upstream setup."""
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

LOCK = json.loads(Path(__file__).with_name("cops.lock.json").read_text(encoding="utf8"))
SHA = LOCK["commit"]
HOME = Path(".lab/cops") / SHA


def verify(folder=HOME):
    if not folder.exists() or folder.resolve() != Path.cwd() / folder:
        return False
    files = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    if files != set(LOCK["blobs"]):
        return False
    for name, oid in LOCK["blobs"].items():
        path = folder / name
        if path.resolve() != folder.resolve() / name:
            return False
        raw = path.read_bytes()
        if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != oid:
            return False
    return True


def install():
    if HOME.exists():
        if not verify():
            raise ValueError("instalación alterada, revisar manualmente")
        return
    if HOME.resolve() != Path.cwd() / HOME:
        raise ValueError("directorio redirigido")
    url = f"https://codeload.github.com/1337isnot1337/cops/zip/{SHA}"
    with urlopen(url, timeout=45) as response:
        archive = io.BytesIO(response.read(32 * 1024**2))
    HOME.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=HOME.parent) as tmp, ZipFile(archive) as src:
        folder = Path(tmp) / "install"
        for name in LOCK["blobs"]:
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with src.open(f"cops-{SHA}/{name}") as stream:
                target.write_bytes(stream.read(2**20))
        if not verify(folder):
            raise ValueError("contenido distinto de la revisión fijada")
        folder.rename(HOME)


if __name__ == "__main__":
    install()
    print(HOME)

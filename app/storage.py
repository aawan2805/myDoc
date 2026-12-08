import shutil
from pathlib import Path
from typing import BinaryIO


class LocalStorage:
    """Guarda los archivos originales en una carpeta del disco.

    El resto del código solo usa `save` y `open`. Si algún día pasamos a S3,
    basta con escribir una clase `S3Storage` con los mismos métodos.
    """

    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        # `key` lo generamos nosotros (hash + extensión), nunca el usuario,
        # así que no puede contener "../" ni rutas absolutas.
        return self.base_dir / key

    def save(self, key: str, source: BinaryIO) -> None:
        with self._path(key).open("wb") as destination:
            shutil.copyfileobj(source, destination)

    def open(self, key: str) -> BinaryIO:
        return self._path(key).open("rb")

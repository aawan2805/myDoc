from pathlib import Path


class LocalStorage:
    """Guarda los archivos originales en una carpeta del disco.

    El resto del código solo usa `save`, `read` y `delete`. Si algún día pasamos
    a S3, basta con escribir una clase `S3Storage` con los mismos métodos.
    """

    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        # `key` lo generamos nosotros (hash + extensión), nunca el usuario,
        # así que no puede contener "../" ni rutas absolutas.
        return self.base_dir / key

    def save(self, key: str, content: bytes) -> None:
        self._path(key).write_bytes(content)

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

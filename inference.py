"""Verified model weights and the Windows CPU generator used by Core."""
import ctypes as ct
import hashlib
import os
import tempfile
import urllib.request
from pathlib import Path


SHA = '4221b252fdd5fd25e15847adfeb5ee88886506ba50b8a34548374492884c2162'
SIZE = 1187801280
URL = 'https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases/download/weights-v1/weights.dat'
MODEL = 'microsoft/bitnet-b1.58-2B-4T-gguf/i2_s@' + SHA


def weights(folder, progress):
    path = folder / 'weights.dat'
    if path.exists():
        progress('Verifying weights.dat')
        with path.open('rb') as f:
            if path.stat().st_size != SIZE or hashlib.file_digest(f,'sha256').hexdigest() != SHA:
                raise ValueError('Wrong weights.dat. Replace it with the verified weights-v1 file.')
        return path
    progress('Downloading weights.dat')
    digest = hashlib.sha256()
    count = 0
    with tempfile.NamedTemporaryFile(dir=folder, suffix='.part', delete=False) as tmp:
        part = Path(tmp.name)
    try:
        with urllib.request.urlopen(URL, timeout=60) as src, part.open('wb') as dest:
            while chunk := src.read(1024*1024):
                count += len(chunk)
                if count > SIZE:
                    raise ValueError('Oversized download')
                digest.update(chunk)
                dest.write(chunk)
                progress(f'Downloading weights.dat · {100*count//SIZE}%')
        if count != SIZE or digest.hexdigest() != SHA:
            raise ValueError('Downloaded weights failed verification')
        part.rename(path)
    finally:
        part.unlink(missing_ok=True)
    return path


class Native:
    def __init__(self, path):
        dll = Path(__file__).with_name('opponent.dll')
        if not dll.exists():
            dll = dll.parent / '.build/out/runtime/opponent.dll'
        self.lib = ct.CDLL(str(dll))
        if self.lib.start_model(bytes(path.as_posix(), 'utf8'), min(6, os.cpu_count() or 2)):
            raise RuntimeError('bitnet.cpp could not load weights.dat')

    def __call__(self, prompt, count):
        buf = ct.create_string_buffer(8192)
        text = 'User: ' + prompt.strip()
        code = self.lib.generate(text.encode(), count, buf, len(buf))
        if code:
            raise RuntimeError(f'bitnet.cpp decode error {code}')
        return buf.value.decode(errors='replace').strip()

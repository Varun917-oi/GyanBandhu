"""Protect saved API credentials with Windows DPAPI for the current user."""
import base64
import ctypes
from ctypes import wintypes
import sys


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_byte))]


def _crypt(value: bytes, protect: bool) -> bytes:
    source_buffer = ctypes.create_string_buffer(value)
    source = Blob(len(value), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_byte)))
    output = Blob()
    function = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    function.restype = wintypes.BOOL
    if protect:
        function.argtypes = [ctypes.POINTER(Blob), wintypes.LPCWSTR, ctypes.c_void_p,
                             ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        ok = function(ctypes.byref(source), "GYANBANDHU API key", None, None, None, 1, ctypes.byref(output))
    else:
        description = wintypes.LPWSTR()
        function.argtypes = [ctypes.POINTER(Blob), ctypes.POINTER(wintypes.LPWSTR), ctypes.c_void_p,
                             ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        ok = function(ctypes.byref(source), ctypes.byref(description), None, None, None, 1, ctypes.byref(output))
        if description:
            ctypes.windll.kernel32.LocalFree(description)
    if not ok:
        raise OSError("Windows could not protect the saved credential.")
    try:
        return ctypes.string_at(output.data, output.size)
    finally:
        ctypes.windll.kernel32.LocalFree(output.data)


def protect_secret(value: str) -> str:
    raw = value.encode("utf-8")
    if sys.platform == "win32":
        raw = _crypt(raw, True)
        return "dpapi:" + base64.b64encode(raw).decode("ascii")
    return "plain:" + value


def reveal_secret(value: str) -> str:
    if value.startswith("dpapi:"):
        raw = _crypt(base64.b64decode(value[6:]), False)
        return raw.decode("utf-8")
    if value.startswith("plain:"):
        return value[6:]
    # Upgrade compatibility with keys saved by the first Stage 2 build.
    return value

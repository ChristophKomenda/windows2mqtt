"""Windows named mutex, scoped to a device identity."""
import ctypes
from ctypes import wintypes
from contextlib import contextmanager

@contextmanager
def single_instance(identity):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    handle = create(None, False, "Global\\Windows2MQTT-" + identity)
    error = ctypes.get_last_error()
    if not handle:
        raise OSError(error, "Cannot acquire Windows2MQTT mutex")
    try:
        if error == 183:
            raise SystemExit("Windows2MQTT already running for this device ID")
        yield
    finally:
        close(handle)

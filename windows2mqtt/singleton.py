"""Windows named mutex, scoped to a device identity."""
import ctypes
from ctypes import wintypes
from contextlib import contextmanager

class InstanceUnavailable(RuntimeError):
    pass

@contextmanager
def single_instance(identity):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    ctypes.set_last_error(0)
    handle = create(None, False, "Global\\Windows2MQTT-" + identity)
    error = ctypes.get_last_error()
    if not handle:
        if error == 5:
            raise InstanceUnavailable("Instance lock access denied; another Windows2MQTT instance may be running with different privileges.")
        raise InstanceUnavailable(f"Cannot acquire Windows2MQTT mutex (Windows error {error})")
    try:
        if error == 183:
            raise InstanceUnavailable("Windows2MQTT already running for this device ID")
        yield
    finally:
        close(handle)

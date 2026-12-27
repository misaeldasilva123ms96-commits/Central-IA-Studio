"""One generic, per-user credential on this Windows machine. No fallback."""
import ctypes as ct
import sys
from ctypes import wintypes as wt

_GENERIC = 1
_LOCAL_MACHINE = 2
_NOT_FOUND = 1168
_MAX_BLOB = 2560


class _Credential(ct.Structure):
    _fields_ = [
        ("Flags", wt.DWORD), ("Type", wt.DWORD), ("TargetName", wt.LPWSTR),
        ("Comment", wt.LPWSTR), ("LastWritten", wt.FILETIME),
        ("CredentialBlobSize", wt.DWORD), ("CredentialBlob", ct.c_void_p),
        ("Persist", wt.DWORD), ("AttributeCount", wt.DWORD),
        ("Attributes", ct.c_void_p), ("TargetAlias", wt.LPWSTR), ("UserName", wt.LPWSTR),
    ]


class WindowsVault:
    target = "CentralIAStudio/API/v1"

    def __init__(self):
        if sys.platform != "win32":
            raise OSError("Windows Credential Manager")
        # Restrict resolution to System32, not PATH or the working directory.
        dll = ct.WinDLL("Advapi32.dll", winmode=0x800, use_last_error=True)
        pointer = ct.POINTER(_Credential)
        self._read = dll.CredReadW
        self._read.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.POINTER(pointer)]
        self._write = dll.CredWriteW
        self._write.argtypes = [pointer, wt.DWORD]
        self._delete = dll.CredDeleteW
        self._delete.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD]
        self._free = dll.CredFree
        self._free.argtypes = [ct.c_void_p]
        self._free.restype = None
        self._read.restype = self._write.restype = self._delete.restype = wt.BOOL

    def read(self):
        ptr = ct.POINTER(_Credential)()
        if not self._read(self.target, _GENERIC, 0, ct.byref(ptr)):
            if ct.get_last_error() == _NOT_FOUND:
                return None
            raise OSError("CredReadW")
        try:
            item = ptr.contents
            if (item.Type != _GENERIC or item.TargetName != self.target
                    or item.Persist != _LOCAL_MACHINE or not item.CredentialBlob
                    or not 0 < item.CredentialBlobSize <= _MAX_BLOB):
                raise OSError("Credential format")
            return ct.string_at(item.CredentialBlob, item.CredentialBlobSize)
        finally:
            self._free(ptr)

    def write(self, data):
        if not 0 < len(data) <= _MAX_BLOB:
            raise ValueError("Credential size")
        buf = ct.create_string_buffer(data)
        try:
            item = _Credential(Type=_GENERIC, TargetName=self.target, UserName="CentralIAStudio",
                               Persist=_LOCAL_MACHINE, CredentialBlobSize=len(data),
                               CredentialBlob=ct.addressof(buf))
            if not self._write(ct.byref(item), 0):
                raise OSError("CredWriteW")
        finally:
            ct.memset(ct.addressof(buf), 0, ct.sizeof(buf))

    def delete(self):
        if not self._delete(self.target, _GENERIC, 0) and ct.get_last_error() != _NOT_FOUND:
            raise OSError("CredDeleteW")

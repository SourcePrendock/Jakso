"""
JAKSO - Windows Recycle Bin API Wrapper
Uses native Shell32 API (SHQueryRecycleBinW, SHEmptyRecycleBinW) to query and empty the recycle bin.
Handles empty recycle bin cleanly without shell errors.
"""

import ctypes
from ctypes import wintypes
from app.utils.helpers import format_bytes


class SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("i64Size", ctypes.c_int64),
        ("i64NumItems", ctypes.c_int64)
    ]


class RecycleBinManager:
    """Manages Recycle Bin status and emptying using Windows Shell32 API."""

    SHERB_NOCONFIRMATION = 0x00000001
    SHERB_NOPROGRESSUI = 0x00000002
    SHERB_NOSOUND = 0x00000004

    @classmethod
    def get_info(cls) -> dict:
        """Queries the current size and number of items in the Recycle Bin."""
        try:
            info = SHQUERYRBINFO()
            info.cbSize = ctypes.sizeof(SHQUERYRBINFO)

            res = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
            if res == 0:
                return {
                    "item_count": int(info.i64NumItems),
                    "size_bytes": int(info.i64Size),
                    "size_str": format_bytes(int(info.i64Size))
                }
        except Exception:
            pass
        return {"item_count": 0, "size_bytes": 0, "size_str": "0 B"}

    @classmethod
    def empty_bin(cls) -> tuple[bool, str]:
        """
        Empties the recycle bin for all drives using native Windows Shell32 API.
        Validates whether items exist first to avoid Shell32 error -0x7fff0001.
        """
        try:
            info = cls.get_info()
            if info.get("item_count", 0) == 0:
                return True, "La papelera de reciclaje ya se encuentra vacía."

            flags = cls.SHERB_NOCONFIRMATION | cls.SHERB_NOPROGRESSUI | cls.SHERB_NOSOUND
            hr = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
            
            # S_OK = 0, S_FALSE = 1, or Shell32 already empty error code -2147467259 / -0x7fff0001 / 0x80004005
            if hr in (0, 1) or hr in (-2147467259, -0x7fff0001, 0x80004005):
                return True, "Papelera de reciclaje vaciada exitosamente."
            
            hex_err = hex(hr if hr >= 0 else (hr + (1 << 32)))
            return False, f"Código de error Shell32: {hex_err}"
        except Exception as e:
            return False, str(e)

"""One RAMMIT per folder. Two on the same Config folder would each keep their own list of accounts, and whichever saved
last would drop what the other had added. Copies in different folders have their own Config and can run side by side.
"""
import hashlib
import os

import win32api
import win32event

from App.Log import Logger

ErrorAlreadyExists = 183  # winerror.ERROR_ALREADY_EXISTS
_Handles = []             # kept open for as long as RAMMIT runs


def Claim(BaseDir):
    """False when a RAMMIT from this folder is already running. If Windows can't tell, RAMMIT starts as usual."""
    Folder = os.path.normcase(os.path.realpath(BaseDir))
    Name = "RAMMIT-SingleInstance-" + hashlib.sha256(Folder.encode("utf-8", "replace")).hexdigest()[:16]
    try:
        _Handles.append(win32event.CreateMutex(None, False, Name))
        return win32api.GetLastError() != ErrorAlreadyExists
    except Exception as Error:
        Logger.warning("Could not check for another RAMMIT: %s", type(Error).__name__)
        return True

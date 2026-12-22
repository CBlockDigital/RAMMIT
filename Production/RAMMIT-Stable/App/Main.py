"""Starts RAMMIT: logging -> install registry check -> multi-instance lock -> local UI server -> main window."""
import ctypes
import os
import sys

import webview

from App import Install, MultiInstance, Paths, SingleInstance, Themes
from App.Splash import SplashScreen
from App.Api import Api, GuardNavigation
from App.LocalServer import LocalServer
from App.Log import Logger, Setup as SetupLog
from App.Version import AppCodeName, VersionLabel

WindowWidth, WindowScale = 900, 0.85


def StartHeight(Bridge):
    """Opening height from this theme's HeightMap.json for the saved launch option, so the window opens at
    the right size. The page still resizes on boot (it alone can measure a theme note)."""
    Map = Themes.LoadHeightMap(Bridge._ActiveThemeId())[0]["MainWindow"]
    Settings = Bridge._Settings
    Height = Map.get(Settings.get("LaunchOption"), Map["Home"])
    if (Settings.get("LaunchParams") or {}).get("PlayerMode") in ("min_only", "max_only", "range"):
        Height += Map["PlayerFilterExtra"]
    return max(400, min(Height, 1400))  # same limits as Api.ResizeWindow


def Run():
    SetupLog()
    Logger.info("RAMMIT %s starting from %s", VersionLabel() + (f" ({AppCodeName})" if AppCodeName else ""), Paths.BaseDir)
    if not SingleInstance.Claim(Paths.BaseDir):
        Logger.info("RAMMIT is already open from this folder; closing this one")
        ctypes.windll.user32.MessageBoxW(None, "RAMMIT is already open.", "RAMMIT", 0x40)
        return
    if getattr(sys, "frozen", False):  # only the installed exe: running from source never touches the registry
        try:
            Done = Install.Sync(Paths.BaseDir)
            if Done == "Moved":
                Logger.info("RAMMIT was moved here: the registry and the RAMMIT: shortcuts now point at this folder")
            elif Done:
                Logger.info("RAMMIT: shortcuts re-pointed at this folder")
        except OSError as Error:
            Logger.warning("Could not update the install's registry entries: %s", type(Error).__name__)
    os.chdir(Paths.BaseDir)
    Paths.EnsureConfigDir()
    MultiInstance.Enable()

    Bridge = None
    Server = LocalServer(lambda: Bridge._ActiveThemeId() if Bridge else "Dark").Start()
    Bridge = Api(Server)

    Window = webview.create_window(
        "Roblox Account Manager and Multi Instance Tool",
        url=Server.Url("Index.html"),
        js_api=Bridge,
        width=int(WindowWidth * WindowScale),
        height=int(StartHeight(Bridge) * WindowScale),
        resizable=False,
        background_color=Themes.BackgroundColor(Bridge._ActiveThemeId()),
    )
    Bridge._AttachMainWindow(Window)
    # "RAMMIT is starting" spinner over the window until the page reports it has booted (Api.BootFinished).
    Theme = Bridge._ActiveThemeId()
    Bridge._Splash = SplashScreen(Foreground=Themes.AccentColor(Theme), Background=Themes.BackgroundColor(Theme))
    Bridge._Splash.Attach(Window)
    GuardNavigation(Window, Server, "Index.html")

    def OnMainClosed():
        # Closing the main window closes the login / config windows too, so nothing lingers.
        for Other in list(webview.windows):
            if Other is not Window:
                Bridge._DestroyQuietly(Other)
    Window.events.closed += OnMainClosed

    Bridge._StartLoginChecks()  # expired saved logins turn red (first check now, then every few minutes)
    webview.start()
    Server.Stop()
    Logger.info("RAMMIT closed")

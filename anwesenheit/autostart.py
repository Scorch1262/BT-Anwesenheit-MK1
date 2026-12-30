"""Autostart unter Windows (Registry, nur für den angemeldeten Benutzer)."""

import sys

from . import ALTER_NAME, APP_NAME

SCHLUESSEL = r"Software\Microsoft\Windows\CurrentVersion\Run"
MOEGLICH = sys.platform == "win32" and getattr(sys, "frozen", False)


def aktiv():
    if not MOEGLICH:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SCHLUESSEL) as k:
            winreg.QueryValueEx(k, APP_NAME)
        return True
    except OSError:
        return False


def setzen(an):
    if not MOEGLICH:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SCHLUESSEL, 0, winreg.KEY_SET_VALUE) as k:
        if an:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, f'"{sys.executable}" --kein-browser')
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass


def umbenennen():
    """Ersetzt den Autostart-Eintrag aus der Zeit vor der Umbenennung."""
    if not MOEGLICH:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SCHLUESSEL, 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as k:
        try:
            winreg.QueryValueEx(k, ALTER_NAME)
        except OSError:
            return
        winreg.DeleteValue(k, ALTER_NAME)
    setzen(True)

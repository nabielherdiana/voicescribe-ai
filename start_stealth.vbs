Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "pythonw """ & Replace(WScript.ScriptFullName, "start_stealth.vbs", "stealth_recorder.py") & """", 0, False

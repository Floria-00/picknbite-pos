Set WshShell = CreateObject("WScript.Shell")

folder = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)

WshShell.Run """" & folder & "\PicknBitePOS.exe" & """", 0, False

WScript.Sleep 3000

WshShell.Run "http://127.0.0.1:5000", 1, False
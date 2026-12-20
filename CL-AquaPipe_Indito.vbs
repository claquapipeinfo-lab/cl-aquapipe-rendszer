Set fso = CreateObject("Scripting.FileSystemObject")
mappa = fso.GetParentFolderName(WScript.ScriptFullName)
pyw = mappa + "\\python_portable\\pythonw.exe"
If Not fso.FileExists(pyw) Then pyw = "pyw.exe"
CreateObject("WScript.Shell").Run """" + pyw + """ """ + mappa + "\\asztali_ablak.py""", 0, False

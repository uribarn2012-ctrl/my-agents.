# Stops the background dictation app (it has no icon, so this is how to close it).
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
  Where-Object { $_.CommandLine -like '*dictation.py*' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
"dictation stopped"

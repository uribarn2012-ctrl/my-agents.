# Runs the dictation app invisibly in the background at every Windows login.
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pyw = Join-Path $dir ".venv\Scripts\pythonw.exe"
$lnk = Join-Path ([Environment]::GetFolderPath("Startup")) "Dictation.lnk"
$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = $pyw
$s.Arguments = "dictation.py"
$s.WorkingDirectory = $dir
$s.WindowStyle = 7
$s.Save()
"autostart installed: $lnk"

# start it now too (only if it isn't already running)
$running = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
  Where-Object { $_.CommandLine -like '*dictation.py*' }
if (-not $running) {
  Start-Process -FilePath $pyw -ArgumentList "dictation.py" -WorkingDirectory $dir
  "dictation started (press Alt+S)"
} else {
  "dictation already running"
}

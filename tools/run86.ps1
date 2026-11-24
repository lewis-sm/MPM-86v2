# Restart 86Box on the built image, wait for the prompt, type a command, take screenshots.
# run86.ps1 -Cmd "ctest@" -Shots 3,12      (screenshots land in build/86box/run-<n>.png)
param([string]$Cmd = "", [string]$Shots = "5", [int]$BootWait = 90)
$exe = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\86Box.86Box_Microsoft.Winget.Source_8wekyb3d8bbwe\86Box.exe"
Stop-Process -Name 86Box -Force -ErrorAction SilentlyContinue; Start-Sleep 2
Start-Process $exe -ArgumentList '-P','build/86box','-R','vendor/86box-roms'
Start-Sleep $BootWait
if ($Cmd) { & powershell -File tools/emukey.ps1 $Cmd; if ($LASTEXITCODE -ne 0) { Write-Error "keys not sent"; exit 1 } }
$t = 0; $i = 0
foreach ($s in ($Shots -split ",") | ForEach-Object { [int]$_ }) { Start-Sleep ($s - $t); $t = $s; $i++; & powershell -File tools/screenshot.ps1 -Out "build/86box/run-$i.png" }

# Type text into the running 86Box window using hardware scancodes.
# emukey.ps1 "dir@"   ('~2' = Alt+F2: switch to console 1, '~0' = Alt+F10, '^1' = Alt-1; '@' is sent as Enter; PowerShell/bash quoting makes CR awkward)
param([string]$Text, [int]$DelayMs = 60)
Add-Type @"
using System; using System.Runtime.InteropServices;
public class K {
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern short VkKeyScan(char c);
 [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint vk, uint t);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
}
"@
$p = Get-Process 86Box -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Error "emukey: no 86Box window; nothing typed"; exit 2 }
$h = $p.MainWindowHandle
[K]::keybd_event(0x12, 0, 0, [IntPtr]::Zero); [K]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)  # Alt tap lets SetForegroundWindow succeed
[K]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 400
# Safety: never type unless 86Box really is the foreground window (checked again before every key).
function Test-Focus { return ([K]::GetForegroundWindow() -eq $h) }
if (-not (Test-Focus)) { Write-Error "emukey: 86Box is not the foreground window; nothing typed"; exit 3 }
function Press([byte]$vk, [int]$ms) {
  if (-not (Test-Focus)) { Write-Error "emukey: lost focus, aborting"; exit 4 }
  $sc = [byte][K]::MapVirtualKey($vk, 0)
  [K]::keybd_event($vk, $sc, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds $ms
  [K]::keybd_event($vk, $sc, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds $ms
}
$chars = $Text.ToCharArray()
for ($i = 0; $i -lt $chars.Length; $i++) {
  $ch = $chars[$i]
  if ($ch -eq "^" -and $i + 1 -lt $chars.Length) {   # ^n = Alt+digit n (consoles 10 to 15 are Alt-1 to Alt-6)
    $i++; $f = [byte](0x30 + [int][string]$chars[$i])
    [K]::keybd_event(0x12, 0x38, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds $DelayMs
    Press $f $DelayMs
    [K]::keybd_event(0x12, 0x38, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds $DelayMs
    continue
  }
  if ($ch -eq "~" -and $i + 1 -lt $chars.Length) {   # ~n = Alt+Fn (switch console); ~0 = Alt+F10
    $i++; $n = [int][string]$chars[$i]; if ($n -eq 0) { $n = 10 }; $f = [byte](0x6F + $n)
    [K]::keybd_event(0x12, 0x38, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds $DelayMs
    Press $f $DelayMs
    [K]::keybd_event(0x12, 0x38, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds $DelayMs
    continue
  }
  if ($ch -eq '@') { Press 0x0D $DelayMs; continue }
  $v = [K]::VkKeyScan($ch); $vk = [byte]($v -band 0xFF); $shift = (($v -shr 8) -band 1) -ne 0
  if ($shift) { [K]::keybd_event(0x10, 0x2A, 0, [IntPtr]::Zero) }
  Press $vk $DelayMs
  if ($shift) { [K]::keybd_event(0x10, 0x2A, 2, [IntPtr]::Zero) }
}

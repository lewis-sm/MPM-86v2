# Type text into the running 86Box window using hardware scancodes.
# emukey.ps1 "dir@"   ('@' is sent as Enter; PowerShell/bash quoting makes CR awkward)
param([string]$Text, [int]$DelayMs = 60)
Add-Type @"
using System; using System.Runtime.InteropServices;
public class K {
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern short VkKeyScan(char c);
 [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint vk, uint t);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
}
"@
$p = Get-Process 86Box | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
[K]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 400
function Press([byte]$vk, [int]$ms) {
  $sc = [byte][K]::MapVirtualKey($vk, 0)
  [K]::keybd_event($vk, $sc, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds $ms
  [K]::keybd_event($vk, $sc, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds $ms
}
foreach ($ch in $Text.ToCharArray()) {
  if ($ch -eq '@') { Press 0x0D $DelayMs; continue }
  $v = [K]::VkKeyScan($ch); $vk = [byte]($v -band 0xFF); $shift = (($v -shr 8) -band 1) -ne 0
  if ($shift) { [K]::keybd_event(0x10, 0x2A, 0, [IntPtr]::Zero) }
  Press $vk $DelayMs
  if ($shift) { [K]::keybd_event(0x10, 0x2A, 2, [IntPtr]::Zero) }
}

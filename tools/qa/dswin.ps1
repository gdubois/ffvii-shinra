# dswin.ps1 - capture/inspect the DuckStation window for autonomous QA.
#   powershell -File dswin.ps1 -Mode shot -Out path.png        capture the window client area
#   powershell -File dswin.ps1 -Mode fg                        bring the window to the foreground
param([Parameter(Mandatory=$true)][string]$Mode, [string]$Out = "work/ds_shot.png")

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win {
  [DllImport("user32.dll")] public static extern IntPtr FindWindow(string cls, string title);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
}
"@

$h = [IntPtr]::Zero
$p = Get-Process | Where-Object { $_.Name -like "duckstation*" -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if ($p) { $h = $p.MainWindowHandle }
if ($h -eq [IntPtr]::Zero -and $env:DS_TITLE) { $h = [Win]::FindWindow($null, $env:DS_TITLE) }
if ($h -eq [IntPtr]::Zero) { Write-Error "window not found"; exit 1 }

switch ($Mode) {
  "fg" { [Win]::SetForegroundWindow($h) | Out-Null; exit 0 }
  "shot2" {
    [Win]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 700
    $r = New-Object Win+RECT
    [Win]::GetWindowRect($h, [ref]$r) | Out-Null
    $w = $r.R - $r.L; $ht = $r.B - $r.T
    $bmp = New-Object System.Drawing.Bitmap $w, $ht
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.L, $r.T, 0, 0, [System.Drawing.Size]::new($w, $ht))
    $g.Dispose()
    $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    Write-Output "saved $Out ${w}x${ht}"
  }
  "shot" {
    $r = New-Object Win+RECT
    [Win]::GetWindowRect($h, [ref]$r) | Out-Null
    $w = $r.R - $r.L; $ht = $r.B - $r.T
    $bmp = New-Object System.Drawing.Bitmap $w, $ht
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    $ok = [Win]::PrintWindow($h, $hdc, 1)   # PW_RENDERFULLCONTENT
    $g.ReleaseHdc($hdc)
    $g.Dispose()
    if (-not $ok) { $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); Write-Output "printwindow failed, saved empty"; exit 2 }
    $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    Write-Output "saved $Out ${w}x${ht}"
  }
}
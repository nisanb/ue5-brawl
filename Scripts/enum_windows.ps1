Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class Win32 {
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
}
"@

$found = @()
$cb = [Delegate]::CreateDelegate(
    [Win32+EnumWindowsProc],
    [ScriptBlock]::Create({
        param($hWnd, $lParam)
        $sb = New-Object System.Text.StringBuilder 256
        [Win32]::GetWindowText($hWnd, $sb, 256)
        $title = $sb.ToString()
        if ($title.Length -gt 0) {
            $found += "$hWnd = $title"
        }
        return $true
    })
)

[Win32]::EnumWindows($cb, [IntPtr]::Zero)

Write-Host "=== Found $($found.Count) windows ==="
$found | Select-Object -First 20

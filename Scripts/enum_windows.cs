using System;
using System.Runtime.InteropServices;
using System.Text;

class Program {
    [UnmanagedFunctionPointer(CallingConvention.StdCall)]
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);

    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);

    static bool Callback(IntPtr hWnd, IntPtr lParam) {
        var sb = new StringBuilder(256);
        GetWindowText(hWnd, sb, 256);
        string title = sb.ToString();
        if (!string.IsNullOrEmpty(title)) {
            Console.WriteLine(string.Format("{0}: {1}", hWnd.ToInt64(), title));
        }
        return true;
    }

    static void Main() {
        EnumWindowsProc callback = new EnumWindowsProc(Callback);
        EnumWindows(callback, IntPtr.Zero);
    }
}

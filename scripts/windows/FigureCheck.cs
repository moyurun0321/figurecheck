// A portable, online application window. No embedded credentials or separate browser profile.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

internal static class FigureCheck
{
    private static string Browser()
    {
        foreach (string relative in new[] { @"Microsoft\Edge\Application\msedge.exe", @"Google\Chrome\Application\chrome.exe" })
        {
            foreach (var folder in new[] {Environment.SpecialFolder.ProgramFilesX86, Environment.SpecialFolder.ProgramFiles})
            {
                string root = Environment.GetFolderPath(folder);
                if (String.IsNullOrEmpty(root)) continue;
                string path = Path.Combine(root, relative);
                if (File.Exists(path)) return path;
            }
        }
        return null;
    }

    [STAThread]
    private static int Main(string[] args)
    {
        string url = "https://figurecheck.app/app?windows=" +
            Assembly.GetExecutingAssembly().GetName().Version.ToString(3);
        string browser = Browser();
        if (args.Length == 1 && args[0] == "--check")
            return Uri.IsWellFormedUriString(url, UriKind.Absolute) && browser != null ? 0 : 1;
        if (browser != null)
        {
            try
            {
                Process.Start(new ProcessStartInfo(browser, "--app=" + url) {
                    UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(browser)
                });
                return 0;
            }
            catch (System.ComponentModel.Win32Exception) { /* Try the default HTTPS handler. */ }
        }
        try
        {
            Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
            return 0;
        }
        catch (System.ComponentModel.Win32Exception)
        {
            MessageBox.Show("Open https://figurecheck.app/app in your browser to start FigureCheck.",
                "FigureCheck", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return 1;
        }
    }
}

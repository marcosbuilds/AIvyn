using System.IO;
using Microsoft.Web.WebView2.Core;

namespace Aivyn.Windows.Services;

public static class WindowsWebViewEnvironment
{
    private static readonly object Sync = new();
    private static Task<CoreWebView2Environment>? _environmentTask;

    public static Task<CoreWebView2Environment> GetSharedAsync()
    {
        lock (Sync)
        {
            if (_environmentTask is not null) return _environmentTask;

            var userDataFolder = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Aivyn",
                "Browser");
            Directory.CreateDirectory(userDataFolder);
            _environmentTask = CoreWebView2Environment.CreateAsync(userDataFolder: userDataFolder);
            return _environmentTask;
        }
    }
}

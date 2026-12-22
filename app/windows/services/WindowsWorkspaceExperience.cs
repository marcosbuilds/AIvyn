using System.IO;
using System.Text.Json;
using System.Windows;

namespace Aivyn.Windows.Services;

public static class WindowsWorkspaceExperience
{
    public static string BuildStylesheetScript()
    {
        var stylesheet = ReadResource("assets/windows-workspace.css");
        return "(() => { let style = document.getElementById('aivyn-windows-style'); if (!style) { style = document.createElement('style'); style.id = 'aivyn-windows-style'; document.head.append(style); } style.textContent = "
            + JsonSerializer.Serialize(stylesheet)
            + "; })();";
    }

    public static string BuildBehaviorScript()
    {
        var script = ReadResource("assets/windows-workspace.js");
        return script;
    }

    private static string ReadResource(string relativePath)
    {
        var resourceUri = new Uri($"/Aivyn.Windows;component/{relativePath}", UriKind.Relative);
        using var stream = Application.GetResourceStream(resourceUri)?.Stream
            ?? throw new InvalidOperationException($"Workspace resource not found: {relativePath}");
        using var reader = new StreamReader(stream);
        return reader.ReadToEnd();
    }
}

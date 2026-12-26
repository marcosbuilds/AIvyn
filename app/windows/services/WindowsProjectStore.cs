using System.IO;
using System.Text.Json;

namespace Aivyn.Windows.Services;

public sealed record WindowsProject(string Id, string Name, string FolderPath, DateTimeOffset CreatedAt);

/// <summary>Stores local project names and source folders for the current Windows account.</summary>
public sealed class WindowsProjectStore
{
    private static readonly object Sync = new();
    private readonly string _path = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "Aivyn",
        "projects.json");

    public IReadOnlyList<WindowsProject> GetAvailable()
    {
        lock (Sync)
        {
            return Load()
                .Where(project => Directory.Exists(project.FolderPath))
                .OrderBy(project => project.Name, StringComparer.CurrentCultureIgnoreCase)
                .ToArray();
        }
    }

    public WindowsProject Create(string name, string folderPath)
    {
        var normalizedName = name.Trim();
        if (normalizedName.Length is < 1 or > 80 || normalizedName.Any(char.IsControl))
            throw new ArgumentException("Digite um nome de até 80 caracteres.", nameof(name));

        var normalizedPath = Path.GetFullPath(folderPath.Trim());
        if (!Directory.Exists(normalizedPath))
            throw new DirectoryNotFoundException("A pasta escolhida não está disponível.");

        lock (Sync)
        {
            var projects = Load();
            var existing = projects.FirstOrDefault(project =>
                string.Equals(project.FolderPath, normalizedPath, StringComparison.OrdinalIgnoreCase));
            if (existing is not null)
                throw new InvalidOperationException("Esta pasta já está vinculada a um projeto.");

            var project = new WindowsProject(Guid.NewGuid().ToString("N"), normalizedName, normalizedPath, DateTimeOffset.UtcNow);
            projects.Add(project);
            Save(projects);
            return project;
        }
    }

    public WindowsProject? GetAvailable(string id) =>
        GetAvailable().FirstOrDefault(project => string.Equals(project.Id, id, StringComparison.Ordinal));

    private List<WindowsProject> Load()
    {
        try
        {
            if (!File.Exists(_path)) return [];
            return JsonSerializer.Deserialize<List<WindowsProject>>(File.ReadAllText(_path)) ?? [];
        }
        catch (JsonException)
        {
            return [];
        }
        catch (IOException)
        {
            return [];
        }
        catch (UnauthorizedAccessException)
        {
            return [];
        }
    }

    private void Save(IReadOnlyList<WindowsProject> projects)
    {
        var directory = Path.GetDirectoryName(_path) ?? throw new InvalidOperationException("Pasta local do AIvyn indisponível.");
        Directory.CreateDirectory(directory);
        var temporaryPath = _path + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            File.WriteAllText(temporaryPath, JsonSerializer.Serialize(projects));
            File.Move(temporaryPath, _path, overwrite: true);
        }
        finally
        {
            try
            {
                if (File.Exists(temporaryPath)) File.Delete(temporaryPath);
            }
            catch (IOException)
            {
                // A later save replaces a stale temporary file.
            }
        }
    }
}

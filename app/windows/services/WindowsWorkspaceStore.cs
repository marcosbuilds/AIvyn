using System.IO;

namespace Aivyn.Windows.Services;

public sealed record WindowsWorkspace(string Label, bool IsManaged, string FolderPath);

/// <summary>Creates per-conversation workspaces under the current user's local AIvyn data folder.</summary>
public sealed class WindowsWorkspaceStore
{
    private readonly WindowsProjectStore _projectStore;
    private readonly string _root = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "AIvyn",
        "Workspaces");

    public WindowsWorkspaceStore(WindowsProjectStore projectStore) => _projectStore = projectStore;

    public string RootPath => _root;

    public WindowsWorkspace Ensure(string conversationId, string? projectId)
    {
        if (!Guid.TryParse(conversationId, out var conversationGuid))
            throw new ArgumentException("A conversa não é válida.", nameof(conversationId));

        if (!string.IsNullOrWhiteSpace(projectId))
        {
            var project = _projectStore.GetAvailable(projectId);
            if (project is null) throw new DirectoryNotFoundException("O projeto selecionado não está disponível.");
            return new WindowsWorkspace(project.Name, false, Path.GetFullPath(project.FolderPath));
        }

        Directory.CreateDirectory(_root);
        if ((File.GetAttributes(_root) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("A pasta local do AIvyn foi substituída por um atalho.");
        var path = Path.Combine(_root, conversationGuid.ToString("N"));
        Directory.CreateDirectory(path);
        if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("O workspace local usa um atalho de pasta.");
        return new WindowsWorkspace("Workspace local", true, path);
    }

    public string ResolveProjectRoot(string projectId)
    {
        var project = _projectStore.GetAvailable(projectId)
            ?? throw new DirectoryNotFoundException("Escolha um projeto disponível para esta ação.");
        var root = Path.GetFullPath(project.FolderPath);
        if ((File.GetAttributes(root) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("O projeto usa um atalho de pasta. Escolha uma pasta local direta.");
        return root;
    }
}

namespace Aivyn.Windows.Services;

public sealed record BrowserTabSnapshot(
    string Id,
    string Title,
    string Address,
    bool IsActive,
    bool IsLoading);

public sealed record BrowserWorkspaceSnapshot(
    IReadOnlyList<BrowserTabSnapshot> Tabs,
    string? ActiveTabId,
    bool CanGoBack,
    bool CanGoForward);

public sealed record BrowserElementBounds(double X, double Y, double Width, double Height);

public sealed record BrowserPageElementSnapshot(
    string Id,
    string Role,
    string Name,
    string Text,
    string? Address,
    bool IsEnabled,
    BrowserElementBounds Bounds);

public sealed record BrowserPageSnapshot(
    string ObservationId,
    string TabId,
    string Title,
    string Address,
    string VisibleText,
    IReadOnlyList<BrowserPageElementSnapshot> Elements);

/// <summary>
/// App-owned navigation and page interaction surface for the embedded browser.
/// Runtime integrations can depend on this contract without referencing a
/// model or lab repository.
/// </summary>
public interface IBrowserWorkspaceController
{
    event Action<BrowserWorkspaceSnapshot>? SnapshotChanged;
    event EventHandler? RevealRequested;

    BrowserWorkspaceSnapshot Snapshot { get; }

    Task InitializeAsync(CancellationToken cancellationToken = default);
    Task<string> OpenTabAsync(string? address = null, CancellationToken cancellationToken = default);
    Task NavigateActiveAsync(string address, CancellationToken cancellationToken = default);
    Task SelectTabAsync(string tabId, CancellationToken cancellationToken = default);
    Task CloseTabAsync(string tabId, CancellationToken cancellationToken = default);
    Task<BrowserPageSnapshot> ObserveActivePageAsync(CancellationToken cancellationToken = default);
    Task<bool> ClickElementAsync(string observationId, string elementId, CancellationToken cancellationToken = default);
    Task<bool> FillElementAsync(string observationId, string elementId, string value, CancellationToken cancellationToken = default);
    Task<bool> ScrollPageAsync(string observationId, double x, double y, double deltaX, double deltaY, CancellationToken cancellationToken = default);
    Task<bool> MovePointerAsync(string observationId, double x, double y, CancellationToken cancellationToken = default);
    void GoBack();
    void GoForward();
    void Reload();
}

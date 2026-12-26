using System.Diagnostics;
using System.IO;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Aivyn.Windows.Services;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.Wpf;

namespace Aivyn.Windows;

public partial class BrowserWorkspace : UserControl, IBrowserWorkspaceController
{
    private const int MaximumHistoryEntries = 40;
    private const int MaximumRestoredTabs = 8;
    private const string BrowserCopyProtectionScript = """
        (() => {
          const block = event => { event.preventDefault(); };
          document.addEventListener("copy", block, true);
          document.addEventListener("cut", block, true);
          document.addEventListener("contextmenu", block, true);
          document.addEventListener("keydown", event => {
            const key = String(event.key || "").toLowerCase();
            if (((event.ctrlKey || event.metaKey) && (key === "c" || key === "x" || key === "insert"))
              || (event.shiftKey && key === "delete")) {
              event.preventDefault();
              event.stopImmediatePropagation();
            }
          }, true);
          try {
            const clipboard = navigator.clipboard;
            for (const method of ["write", "writeText"]) {
              if (clipboard && typeof clipboard[method] === "function") {
                Object.defineProperty(clipboard, method, { configurable: false, value: () => Promise.reject(new DOMException("Copy is disabled.", "NotAllowedError")) });
              }
            }
          } catch { }
        })();
        """;
    private readonly List<BrowserTab> _tabs = [];
    private readonly List<BrowserHistoryEntry> _history = [];
    private readonly List<string> _restoredOpenTabs = [];
    private readonly List<string> _closedTabAddresses = [];
    private readonly string _stateFilePath;
    private BrowserTab? _activeTab;
    private string? _lastSelectedAddress;
    private bool _initialized;
    private Task? _initializationTask;
    private bool _compactMode;
    private bool _updatingAddress;

    public BrowserWorkspace()
    {
        InitializeComponent();
        var dataDirectory = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Aivyn",
            "Browser");
        Directory.CreateDirectory(dataDirectory);
        _stateFilePath = Path.Combine(dataDirectory, "workspace-state.json");
        LoadState();
        RefreshStartPage();
    }

    public event RoutedEventHandler? CloseRequested;
    public event EventHandler? RevealRequested;
    public event EventHandler? ChatTabRequested;
    public event Action<BrowserWorkspaceSnapshot>? SnapshotChanged;

    public BrowserWorkspaceSnapshot Snapshot => new(
        _tabs.Select(tab => new BrowserTabSnapshot(
            tab.Id,
            tab.Title,
            tab.Address,
            ReferenceEquals(tab, _activeTab),
            tab.IsLoading)).ToArray(),
        _activeTab?.Id,
        _activeTab?.View.CoreWebView2?.CanGoBack == true,
        _activeTab?.View.CoreWebView2?.CanGoForward == true);

    public void FocusAddress()
    {
        if (_activeTab is not null && IsBlank(_activeTab.Address))
        {
            NewTabSearchBox.Focus();
            NewTabSearchBox.SelectAll();
            return;
        }
        AddressBox.Focus();
        AddressBox.SelectAll();
    }

    public void SetCompactMode(bool compact)
    {
        _compactMode = compact;
        ChatTabButton.Visibility = compact ? Visibility.Visible : Visibility.Collapsed;
    }

    public Task InitializeAsync(CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            return Dispatcher.InvokeAsync(() => InitializeAsync(cancellationToken)).Task.Unwrap();
        }

        if (_initialized) return Task.CompletedTask;
        if (_initializationTask is { IsCompleted: false }) return _initializationTask;
        _initializationTask = InitializeCoreAsync(cancellationToken);
        return _initializationTask;
    }

    private async Task InitializeCoreAsync(CancellationToken cancellationToken)
    {
        try
        {
            var restoredTabs = _restoredOpenTabs
                .Where(IsAllowedUri)
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .Take(MaximumRestoredTabs)
                .ToArray();
            _restoredOpenTabs.Clear();
            if (restoredTabs.Length == 0)
            {
                await OpenTabCoreAsync(null, cancellationToken);
            }
            else
            {
                foreach (var address in restoredTabs)
                {
                    cancellationToken.ThrowIfCancellationRequested();
                    await OpenTabCoreAsync(address, cancellationToken, persistState: false);
                }

                var selected = _tabs.FirstOrDefault(tab =>
                    string.Equals(tab.Address, _lastSelectedAddress, StringComparison.OrdinalIgnoreCase));
                if (selected is not null) SetActiveTab(selected);
            }
            RefreshStartPage();
            SaveState();
            _initialized = true;
        }
        catch
        {
            _initialized = false;
            _initializationTask = null;
            throw;
        }
    }

    public async Task<string> OpenTabAsync(string? address = null, CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            return await Dispatcher.InvokeAsync(() => OpenTabAsync(address, cancellationToken)).Task.Unwrap();
        }

        await InitializeAsync(cancellationToken);
        var id = await OpenTabCoreAsync(address, cancellationToken);
        RevealRequested?.Invoke(this, EventArgs.Empty);
        return id;
    }

    public async Task NavigateActiveAsync(string address, CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            await Dispatcher.InvokeAsync(() => NavigateActiveAsync(address, cancellationToken)).Task.Unwrap();
            return;
        }

        cancellationToken.ThrowIfCancellationRequested();
        await InitializeAsync(cancellationToken);
        var tab = _activeTab ?? throw new InvalidOperationException("The browser has no active tab.");
        var target = ResolveAddress(address);
        RevealRequested?.Invoke(this, EventArgs.Empty);
        tab.Address = target;
        tab.Title = target == "about:blank" ? "Nova aba" : tab.Title;
        tab.IsLoading = true;
        SetActiveTab(tab);
        tab.View.CoreWebView2!.Navigate(target);
        PublishSnapshot();
    }

    public async Task SelectTabAsync(string tabId, CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            await Dispatcher.InvokeAsync(() => SelectTabAsync(tabId, cancellationToken)).Task.Unwrap();
            return;
        }

        cancellationToken.ThrowIfCancellationRequested();
        var tab = _tabs.FirstOrDefault(item => item.Id == tabId);
        if (tab is null) return;
        SetActiveTab(tab);
        SaveState();
        RevealRequested?.Invoke(this, EventArgs.Empty);
    }

    public async Task CloseTabAsync(string tabId, CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            await Dispatcher.InvokeAsync(() => CloseTabAsync(tabId, cancellationToken)).Task.Unwrap();
            return;
        }

        cancellationToken.ThrowIfCancellationRequested();
        var tab = _tabs.FirstOrDefault(item => item.Id == tabId);
        if (tab is null) return;
        if (!IsBlank(tab.Address) && IsAllowedUri(tab.Address))
        {
            _closedTabAddresses.Insert(0, tab.Address);
            if (_closedTabAddresses.Count > MaximumRestoredTabs) _closedTabAddresses.RemoveAt(_closedTabAddresses.Count - 1);
        }
        if (_tabs.Count == 1)
        {
            await NavigateTabAsync(tab, "about:blank", cancellationToken);
            SaveState();
            return;
        }

        var index = _tabs.IndexOf(tab);
        var wasActive = ReferenceEquals(tab, _activeTab);
        tab.View.CoreWebView2?.Stop();
        BrowserSurface.Children.Remove(tab.View);
        _tabs.Remove(tab);
        if (wasActive)
        {
            SetActiveTab(_tabs[Math.Min(index, _tabs.Count - 1)]);
        }
        else
        {
            RefreshTabStrip();
            PublishSnapshot();
        }
        SaveState();
    }

    public async Task<BrowserPageSnapshot> ObserveActivePageAsync(CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            return await Dispatcher.InvokeAsync(() => ObserveActivePageAsync(cancellationToken)).Task.Unwrap();
        }

        cancellationToken.ThrowIfCancellationRequested();
        await InitializeAsync(cancellationToken);
        RevealRequested?.Invoke(this, EventArgs.Empty);
        var tab = _activeTab ?? throw new InvalidOperationException("The browser has no active tab.");
        var core = tab.View.CoreWebView2 ?? throw new InvalidOperationException("The active browser tab is not ready.");
        var observationId = Guid.NewGuid().ToString("N");
        var observationLiteral = JsonSerializer.Serialize(observationId);
        var script = $$"""
            (() => {
              const observationId = {{observationLiteral}};
              const isVisible = element => {
                const rect = element.getBoundingClientRect();
                const style = window.getComputedStyle(element);
                return rect.width > 0 && rect.height > 0
                  && style.display !== "none"
                  && style.visibility !== "hidden"
                  && Number(style.opacity) !== 0;
              };
              const elements = [...document.querySelectorAll(
                'a[href],button,input:not([type="hidden"]):not([type="password"]),textarea,select,[role="button"],[role="link"],[contenteditable="true"]'
              )].filter(isVisible).slice(0, 100).map((element, index) => {
                const rect = element.getBoundingClientRect();
                const id = observationId + "-" + (index + 1);
                element.setAttribute("data-aivyn-browser-target", id);
                const name = element.getAttribute("aria-label")
                  || element.getAttribute("title")
                  || element.innerText
                  || element.value
                  || element.getAttribute("placeholder")
                  || "";
                return {
                  id,
                  role: element.getAttribute("role") || element.tagName.toLowerCase(),
                  name: String(name).trim().slice(0, 240),
                  text: String(element.innerText || element.value || "").trim().slice(0, 400),
                  address: element instanceof HTMLAnchorElement ? element.href : null,
                  isEnabled: !element.disabled && element.getAttribute("aria-disabled") !== "true",
                  bounds: {
                    x: Math.round(rect.x),
                    y: Math.round(rect.y),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height)
                  }
                };
              });
              return JSON.stringify({
                title: document.title || "",
                address: window.location.href,
                visibleText: String(document.body?.innerText || "").slice(0, 16000),
                elements
              });
            })()
            """;

        var rawResult = await core.ExecuteScriptAsync(script);
        using var wrapper = JsonDocument.Parse(rawResult);
        var payload = wrapper.RootElement.ValueKind == JsonValueKind.String
            ? wrapper.RootElement.GetString()
            : wrapper.RootElement.GetRawText();
        if (string.IsNullOrWhiteSpace(payload))
        {
            throw new InvalidOperationException("The active page could not be observed.");
        }

        using var page = JsonDocument.Parse(payload);
        var root = page.RootElement;
        var elementsResult = new List<BrowserPageElementSnapshot>();
        foreach (var element in root.GetProperty("elements").EnumerateArray())
        {
            var bounds = element.GetProperty("bounds");
            elementsResult.Add(new BrowserPageElementSnapshot(
                ReadString(element, "id"),
                ReadString(element, "role"),
                ReadString(element, "name"),
                ReadString(element, "text"),
                ReadNullableString(element, "address"),
                element.TryGetProperty("isEnabled", out var enabled) && enabled.GetBoolean(),
                new BrowserElementBounds(
                    ReadDouble(bounds, "x"),
                    ReadDouble(bounds, "y"),
                    ReadDouble(bounds, "width"),
                    ReadDouble(bounds, "height"))));
        }

        tab.LastObservationId = observationId;
        return new BrowserPageSnapshot(
            observationId,
            tab.Id,
            ReadString(root, "title"),
            ReadString(root, "address"),
            ReadString(root, "visibleText"),
            elementsResult);
    }

    public async Task<bool> ClickElementAsync(
        string observationId,
        string elementId,
        CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            return await Dispatcher.InvokeAsync(
                () => ClickElementAsync(observationId, elementId, cancellationToken)).Task.Unwrap();
        }

        cancellationToken.ThrowIfCancellationRequested();
        var core = GetObservedActiveCore(observationId);
        if (core is null || string.IsNullOrWhiteSpace(elementId)) return false;
        RevealRequested?.Invoke(this, EventArgs.Empty);
        var elementLiteral = JsonSerializer.Serialize(elementId);
        var script = $$"""
            (() => {
              const id = {{elementLiteral}};
              const element = [...document.querySelectorAll("[data-aivyn-browser-target]")]
                .find(item => item.getAttribute("data-aivyn-browser-target") === id);
              if (!element || !element.isConnected || !element.getClientRects().length
                  || element.disabled || element.getAttribute("aria-disabled") === "true") return false;
              element.click();
              return true;
            })()
            """;
        return await ExecuteBooleanScriptAsync(core, script);
    }

    public async Task<bool> FillElementAsync(
        string observationId,
        string elementId,
        string value,
        CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            return await Dispatcher.InvokeAsync(
                () => FillElementAsync(observationId, elementId, value, cancellationToken)).Task.Unwrap();
        }

        cancellationToken.ThrowIfCancellationRequested();
        var core = GetObservedActiveCore(observationId);
        if (core is null || string.IsNullOrWhiteSpace(elementId)) return false;
        RevealRequested?.Invoke(this, EventArgs.Empty);
        var elementLiteral = JsonSerializer.Serialize(elementId);
        var valueLiteral = JsonSerializer.Serialize(value ?? string.Empty);
        var script = $$"""
            (() => {
              const id = {{elementLiteral}};
              const value = {{valueLiteral}};
              const element = [...document.querySelectorAll("[data-aivyn-browser-target]")]
                .find(item => item.getAttribute("data-aivyn-browser-target") === id);
              if (!element || !element.isConnected || !element.getClientRects().length
                  || element.disabled || element.readOnly
                  || element.getAttribute("aria-disabled") === "true"
                  || element instanceof HTMLInputElement && ["password", "hidden", "file"].includes(element.type)) return false;
              if (!element.isContentEditable
                  && !(element instanceof HTMLInputElement)
                  && !(element instanceof HTMLTextAreaElement)
                  && !(element instanceof HTMLSelectElement)) return false;
              element.focus();
              if (element.isContentEditable) {
                document.execCommand("selectAll", false);
                document.execCommand("insertText", false, value);
              } else {
                const prototype = element instanceof HTMLTextAreaElement
                  ? HTMLTextAreaElement.prototype
                  : element instanceof HTMLSelectElement
                    ? HTMLSelectElement.prototype
                    : HTMLInputElement.prototype;
                const setter = Object.getOwnPropertyDescriptor(prototype, "value")?.set;
                if (!setter) return false;
                setter.call(element, value);
                element.dispatchEvent(new InputEvent("input", {
                  bubbles: true,
                  inputType: "insertText",
                  data: value
                }));
                element.dispatchEvent(new Event("change", { bubbles: true }));
              }
              return true;
            })()
            """;
        return await ExecuteBooleanScriptAsync(core, script);
    }

    public async Task<bool> ScrollPageAsync(
        string observationId,
        double x,
        double y,
        double deltaX,
        double deltaY,
        CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            return await Dispatcher.InvokeAsync(
                () => ScrollPageAsync(observationId, x, y, deltaX, deltaY, cancellationToken)).Task.Unwrap();
        }

        cancellationToken.ThrowIfCancellationRequested();
        var core = GetObservedActiveCore(observationId);
        if (core is null || !AreFinite(x, y, deltaX, deltaY)) return false;
        RevealRequested?.Invoke(this, EventArgs.Empty);
        var xLiteral = JsonSerializer.Serialize(x);
        var yLiteral = JsonSerializer.Serialize(y);
        var deltaXLiteral = JsonSerializer.Serialize(deltaX);
        var deltaYLiteral = JsonSerializer.Serialize(deltaY);
        var script = $$"""
            (() => {
              const x = {{xLiteral}};
              const y = {{yLiteral}};
              const deltaX = {{deltaXLiteral}};
              const deltaY = {{deltaYLiteral}};
              const element = document.elementFromPoint(x, y);
              let scroller = element;
              while (scroller && scroller !== document.body && scroller !== document.documentElement) {
                const style = window.getComputedStyle(scroller);
                const canScrollY = /(auto|scroll)/.test(style.overflowY) && scroller.scrollHeight > scroller.clientHeight;
                const canScrollX = /(auto|scroll)/.test(style.overflowX) && scroller.scrollWidth > scroller.clientWidth;
                if (canScrollY || canScrollX) break;
                scroller = scroller.parentElement;
              }
              if (!scroller || scroller === document.body || scroller === document.documentElement) {
                window.scrollBy({ left: deltaX, top: deltaY, behavior: "instant" });
              } else {
                scroller.scrollBy({ left: deltaX, top: deltaY, behavior: "instant" });
              }
              return true;
            })()
            """;
        return await ExecuteBooleanScriptAsync(core, script);
    }

    public async Task<bool> MovePointerAsync(
        string observationId,
        double x,
        double y,
        CancellationToken cancellationToken = default)
    {
        if (!Dispatcher.CheckAccess())
        {
            return await Dispatcher.InvokeAsync(
                () => MovePointerAsync(observationId, x, y, cancellationToken)).Task.Unwrap();
        }

        cancellationToken.ThrowIfCancellationRequested();
        var core = GetObservedActiveCore(observationId);
        if (core is null || !AreFinite(x, y)) return false;
        RevealRequested?.Invoke(this, EventArgs.Empty);
        var xLiteral = JsonSerializer.Serialize(x);
        var yLiteral = JsonSerializer.Serialize(y);
        var script = $$"""
            (() => {
              const x = {{xLiteral}};
              const y = {{yLiteral}};
              const element = document.elementFromPoint(x, y);
              if (!element) return false;
              const pointer = {
                bubbles: true,
                cancelable: true,
                clientX: x,
                clientY: y,
                pointerId: 1,
                pointerType: "mouse",
                isPrimary: true
              };
              element.dispatchEvent(new PointerEvent("pointerover", pointer));
              element.dispatchEvent(new PointerEvent("pointermove", pointer));
              element.dispatchEvent(new MouseEvent("mouseover", pointer));
              element.dispatchEvent(new MouseEvent("mousemove", pointer));
              return true;
            })()
            """;
        return await ExecuteBooleanScriptAsync(core, script);
    }

    public void GoBack()
    {
        if (_activeTab?.View.CoreWebView2?.CanGoBack == true) _activeTab.View.CoreWebView2.GoBack();
        UpdateNavigationControls();
    }

    public void GoForward()
    {
        if (_activeTab?.View.CoreWebView2?.CanGoForward == true) _activeTab.View.CoreWebView2.GoForward();
        UpdateNavigationControls();
    }

    public void Reload()
    {
        if (_activeTab?.View.CoreWebView2 is { } core) core.Reload();
    }

    private async Task<string> OpenTabCoreAsync(
        string? address,
        CancellationToken cancellationToken,
        bool persistState = true)
    {
        cancellationToken.ThrowIfCancellationRequested();
        var environment = await WindowsWebViewEnvironment.GetSharedAsync();
        var view = new WebView2
        {
            Visibility = Visibility.Collapsed,
            DefaultBackgroundColor = System.Drawing.Color.FromArgb(17, 16, 15),
            ZoomFactor = 1.0
        };
        var tab = new BrowserTab(Guid.NewGuid().ToString("N"), view);
        _tabs.Add(tab);
        WebViewHost.Children.Add(view);
        await view.EnsureCoreWebView2Async(environment);
        var core = view.CoreWebView2
            ?? throw new InvalidOperationException("The embedded browser did not initialize.");
        ConfigureCore(tab, core);
        await core.AddScriptToExecuteOnDocumentCreatedAsync(BrowserCopyProtectionScript);
        SetActiveTab(tab);

        if (!string.IsNullOrWhiteSpace(address))
        {
            await NavigateTabAsync(tab, ResolveAddress(address), cancellationToken);
        }
        else
        {
            core.Navigate("about:blank");
        }

        PublishSnapshot();
        if (persistState) SaveState();
        await Dispatcher.InvokeAsync(new Action(TabStripScrollViewer.ScrollToRightEnd));
        return tab.Id;
    }

    private void ConfigureCore(BrowserTab tab, CoreWebView2 core)
    {
        core.Settings.AreDevToolsEnabled = false;
        core.Settings.IsStatusBarEnabled = false;
        core.Settings.IsZoomControlEnabled = true;
        core.Settings.AreDefaultContextMenusEnabled = false;
        core.PermissionRequested += (_, permission) =>
        {
            if (permission.PermissionKind != CoreWebView2PermissionKind.ClipboardRead) return;
            permission.State = CoreWebView2PermissionState.Deny;
            permission.Handled = true;
        };
        core.NavigationStarting += (_, e) => NavigationStarting(tab, e);
        core.NavigationCompleted += (_, e) => NavigationCompleted(tab, e);
        core.HistoryChanged += (_, _) =>
        {
            if (ReferenceEquals(tab, _activeTab)) UpdateNavigationControls();
            PublishSnapshot();
        };
        core.DocumentTitleChanged += (_, _) =>
        {
            tab.Title = string.IsNullOrWhiteSpace(core.DocumentTitle) ? "Nova aba" : core.DocumentTitle.Trim();
            RefreshTabStrip();
            PublishSnapshot();
        };
        core.FaviconChanged += (_, _) => _ = RefreshFaviconAsync(tab, core);
        core.NewWindowRequested += async (_, e) =>
        {
            var deferral = e.GetDeferral();
            e.Handled = true;
            try
            {
                if (!IsAllowedUri(e.Uri))
                {
                    ShowError("Este navegador abre endereços da web.");
                    return;
                }

                var id = await OpenTabAsync(e.Uri);
                e.NewWindow = _tabs.FirstOrDefault(item => item.Id == id)?.View.CoreWebView2;
            }
            catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException)
            {
                ShowError("Não foi possível abrir uma nova aba.");
            }
            finally
            {
                deferral.Complete();
            }
        };
    }

    private void NavigationStarting(BrowserTab tab, CoreWebView2NavigationStartingEventArgs e)
    {
        if (!IsAllowedUri(e.Uri))
        {
            e.Cancel = true;
            ShowError("Este navegador abre endereços da web.");
            return;
        }

        tab.LastObservationId = null;
        tab.Address = e.Uri;
        tab.IsLoading = true;
        tab.FaviconData = null;
        tab.Title = string.Equals(e.Uri, "about:blank", StringComparison.OrdinalIgnoreCase)
            ? "Nova aba"
            : tab.Title;
        if (ReferenceEquals(tab, _activeTab))
        {
            SetAddress(e.Uri);
            NewTabView.Visibility = IsBlank(e.Uri) ? Visibility.Visible : Visibility.Collapsed;
            BrowserErrorPanel.Visibility = Visibility.Collapsed;
            UpdateNavigationControls();
        }
        RefreshTabStrip();
        PublishSnapshot();
    }

    private void NavigationCompleted(BrowserTab tab, CoreWebView2NavigationCompletedEventArgs e)
    {
        tab.IsLoading = false;
        var core = tab.View.CoreWebView2;
        if (core is not null)
        {
            tab.Address = core.Source;
            tab.Title = string.IsNullOrWhiteSpace(core.DocumentTitle)
                ? IsBlank(core.Source) ? "Nova aba" : GetHostLabel(core.Source)
                : core.DocumentTitle.Trim();
        }

        if (ReferenceEquals(tab, _activeTab))
        {
            SetAddress(tab.Address);
            NewTabView.Visibility = IsBlank(tab.Address) ? Visibility.Visible : Visibility.Collapsed;
            if (e.IsSuccess) BrowserErrorPanel.Visibility = Visibility.Collapsed;
            else ShowError("Não foi possível carregar esta página. Confira o endereço e tente novamente.");
            UpdateNavigationControls();
        }
        if (e.IsSuccess && !IsBlank(tab.Address)) RecordVisit(tab);
        RefreshTabStrip();
        PublishSnapshot();
        if (e.IsSuccess && core is not null) _ = RefreshFaviconAsync(tab, core);
    }

    private async Task NavigateTabAsync(BrowserTab tab, string address, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (tab.View.CoreWebView2 is null)
        {
            var environment = await WindowsWebViewEnvironment.GetSharedAsync();
            await tab.View.EnsureCoreWebView2Async(environment);
        }
        tab.Address = address;
        tab.IsLoading = true;
        if (ReferenceEquals(tab, _activeTab)) SetActiveTab(tab);
        tab.View.CoreWebView2!.Navigate(address);
        PublishSnapshot();
    }

    private void SetActiveTab(BrowserTab tab)
    {
        _activeTab = tab;
        _lastSelectedAddress = tab.Address;
        foreach (var item in _tabs)
        {
            item.IsActive = ReferenceEquals(item, tab);
            item.View.Visibility = item.IsActive && !IsBlank(item.Address)
                ? Visibility.Visible
                : Visibility.Collapsed;
        }
        SetAddress(tab.Address);
        NewTabView.Visibility = IsBlank(tab.Address) ? Visibility.Visible : Visibility.Collapsed;
        UpdateNavigationControls();
        RefreshTabStrip();
        PublishSnapshot();
    }

    private void RefreshTabStrip()
    {
        TabsItems.Items.Clear();
        ChatTabButton.Visibility = _compactMode ? Visibility.Visible : Visibility.Collapsed;
        ChatTabButton.Background = Brushes.Transparent;
        ChatTabButton.BorderBrush = Brushes.Transparent;
        foreach (var tab in _tabs)
        {
            var surface = new Border
            {
                MinWidth = 112,
                MaxWidth = 190,
                Height = 32,
                Margin = new Thickness(0, 0, 4, 0),
                Padding = new Thickness(3, 0, 3, 0),
                Background = tab.IsActive ? new SolidColorBrush(Color.FromRgb(37, 33, 30)) : Brushes.Transparent,
                BorderBrush = tab.IsActive ? new SolidColorBrush(Color.FromRgb(67, 58, 51)) : Brushes.Transparent,
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(8)
            };
            var grid = new Grid();
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(28) });
            var select = new Button
            {
                Tag = tab.Id,
                Padding = new Thickness(7, 0, 4, 0),
                HorizontalContentAlignment = HorizontalAlignment.Left,
                Background = Brushes.Transparent,
                BorderBrush = Brushes.Transparent,
                BorderThickness = new Thickness(1),
                Cursor = Cursors.Hand,
                ToolTip = tab.Title,
                Style = (Style)FindResource("BrowserQuietButton")
            };
            var tabContent = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                VerticalAlignment = VerticalAlignment.Center
            };
            tabContent.Children.Add(CreateSiteIcon(tab.FaviconData, 14, new Thickness(0, 0, 6, 0)));
            tabContent.Children.Add(new TextBlock
            {
                Text = tab.IsLoading ? $"{tab.Title} ·" : tab.Title,
                Foreground = new SolidColorBrush(tab.IsActive ? Color.FromRgb(244, 235, 221) : Color.FromRgb(174, 166, 154)),
                FontSize = 11,
                MaxWidth = 134,
                TextTrimming = TextTrimming.CharacterEllipsis,
                VerticalAlignment = VerticalAlignment.Center
            });
            select.Content = tabContent;
            AutomationProperties.SetName(select, $"Selecionar aba {tab.Title}");
            select.Click += TabButton_Click;
            Grid.SetColumn(select, 0);
            var close = new Button
            {
                Tag = tab.Id,
                Content = new System.Windows.Shapes.Path
                {
                    Width = 9,
                    Height = 9,
                    Stroke = new SolidColorBrush(Color.FromRgb(177, 168, 156)),
                    StrokeThickness = 1.55,
                    StrokeStartLineCap = PenLineCap.Round,
                    StrokeEndLineCap = PenLineCap.Round,
                    Data = Geometry.Parse("M2,6 H10")
                },
                Background = Brushes.Transparent,
                BorderBrush = Brushes.Transparent,
                BorderThickness = new Thickness(1),
                Focusable = true,
                Cursor = Cursors.Hand,
                Style = (Style)FindResource("BrowserQuietButton")
            };
            AutomationProperties.SetName(close, $"Fechar aba {tab.Title}");
            close.Click += CloseTabButton_Click;
            Grid.SetColumn(close, 1);
            grid.Children.Add(select);
            grid.Children.Add(close);
            surface.Child = grid;
            TabsItems.Items.Add(surface);
        }
    }

    private void RecordVisit(BrowserTab tab)
    {
        if (!IsAllowedUri(tab.Address) || IsBlank(tab.Address)) return;
        var address = tab.Address;
        var existing = _history.FirstOrDefault(entry =>
            string.Equals(entry.Address, address, StringComparison.OrdinalIgnoreCase));
        if (existing is null)
        {
            existing = new BrowserHistoryEntry
            {
                Title = string.IsNullOrWhiteSpace(tab.Title) ? GetHostLabel(address) : tab.Title,
                Address = address,
                FaviconData = tab.FaviconData,
                VisitCount = 1,
                VisitedAt = DateTimeOffset.Now
            };
        }
        else
        {
            _history.Remove(existing);
            existing.Title = string.IsNullOrWhiteSpace(tab.Title) ? GetHostLabel(address) : tab.Title;
            existing.FaviconData = tab.FaviconData ?? existing.FaviconData;
            existing.VisitCount = Math.Max(1, existing.VisitCount) + 1;
            existing.VisitedAt = DateTimeOffset.Now;
        }
        _history.Insert(0, existing);
        if (_history.Count > MaximumHistoryEntries)
        {
            _history.RemoveRange(MaximumHistoryEntries, _history.Count - MaximumHistoryEntries);
        }
        RefreshStartPage();
        SaveState();
    }

    private void RefreshStartPage()
    {
        FrequentSitesItems.Items.Clear();
        HistoryItems.Items.Clear();
        ClearHistoryButton.IsEnabled = _history.Count > 0;

        var frequentSites = _history
            .Where(entry => IsAllowedUri(entry.Address) && !IsBlank(entry.Address))
            .GroupBy(entry => GetHostLabel(entry.Address), StringComparer.OrdinalIgnoreCase)
            .Select(group =>
            {
                var latest = group.OrderByDescending(entry => entry.VisitedAt).First();
                var icon = group.OrderByDescending(entry => entry.VisitedAt)
                    .Select(entry => entry.FaviconData)
                    .FirstOrDefault(data => !string.IsNullOrWhiteSpace(data));
                return new
                {
                    Host = group.Key,
                    Address = latest.Address,
                    FaviconData = icon,
                    VisitCount = group.Sum(entry => Math.Max(1, entry.VisitCount)),
                    LatestVisit = latest.VisitedAt
                };
            })
            .OrderByDescending(site => site.VisitCount)
            .ThenByDescending(site => site.LatestVisit)
            .Take(5)
            .ToArray();

        FrequentSitesSection.Visibility = frequentSites.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
        foreach (var site in frequentSites)
        {
            var button = new Button
            {
                Tag = site.Address,
                MinWidth = 118,
                Height = 38,
                Margin = new Thickness(0, 0, 14, 0),
                Padding = new Thickness(4, 2, 8, 2),
                HorizontalContentAlignment = HorizontalAlignment.Left,
                VerticalContentAlignment = VerticalAlignment.Center,
                Background = Brushes.Transparent,
                BorderBrush = Brushes.Transparent,
                BorderThickness = new Thickness(1),
                Foreground = new SolidColorBrush(Color.FromRgb(214, 208, 197)),
                Cursor = Cursors.Hand,
                Style = (Style)FindResource("BrowserQuietButton")
            };
            var content = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                VerticalAlignment = VerticalAlignment.Center
            };
            content.Children.Add(CreateSiteIcon(site.FaviconData, 16, new Thickness(0, 0, 7, 0)));
            content.Children.Add(new TextBlock
            {
                Text = site.Host,
                MaxWidth = 108,
                FontSize = 11,
                Foreground = new SolidColorBrush(Color.FromRgb(214, 208, 197)),
                TextTrimming = TextTrimming.CharacterEllipsis,
                VerticalAlignment = VerticalAlignment.Center
            });
            button.Content = content;
            AutomationProperties.SetName(button, $"Abrir {site.Host}");
            button.Click += HistoryEntryButton_Click;
            FrequentSitesItems.Items.Add(button);
        }

        foreach (var entry in _history.Take(8))
        {
            var content = new Grid();
            content.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(28) });
            content.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            content.Children.Add(CreateSiteIcon(entry.FaviconData, 16, new Thickness(2, 0, 8, 0)));
            var copy = new StackPanel { Orientation = Orientation.Vertical, VerticalAlignment = VerticalAlignment.Center };
            copy.Children.Add(new TextBlock
            {
                Text = entry.Title,
                Foreground = new SolidColorBrush(Color.FromRgb(230, 224, 214)),
                FontSize = 12,
                FontWeight = FontWeights.SemiBold,
                TextTrimming = TextTrimming.CharacterEllipsis
            });
            copy.Children.Add(new TextBlock
            {
                Text = GetHostLabel(entry.Address),
                Margin = new Thickness(0, 3, 0, 0),
                Foreground = new SolidColorBrush(Color.FromRgb(143, 136, 125)),
                FontSize = 10,
                TextTrimming = TextTrimming.CharacterEllipsis
            });
            Grid.SetColumn(copy, 1);
            content.Children.Add(copy);
            var button = new Button
            {
                Tag = entry.Address,
                Content = content,
                Margin = new Thickness(0, 1, 0, 1),
                Padding = new Thickness(7, 6, 5, 6),
                HorizontalContentAlignment = HorizontalAlignment.Stretch,
                VerticalContentAlignment = VerticalAlignment.Center,
                Background = Brushes.Transparent,
                BorderBrush = Brushes.Transparent,
                BorderThickness = new Thickness(1),
                Cursor = Cursors.Hand,
                Style = (Style)FindResource("BrowserQuietButton")
            };
            AutomationProperties.SetName(button, $"{entry.Title}, {GetHostLabel(entry.Address)}");
            button.Click += HistoryEntryButton_Click;
            HistoryItems.Items.Add(button);
        }

        if (_history.Count == 0)
        {
            HistoryItems.Items.Add(new TextBlock
            {
                Text = "Os sites que você visitar vão aparecer aqui.",
                Foreground = new SolidColorBrush(Color.FromRgb(143, 136, 125)),
                FontSize = 11,
                Margin = new Thickness(2, 2, 2, 0)
            });
        }
    }

    private async Task RefreshFaviconAsync(BrowserTab tab, CoreWebView2 core)
    {
        var source = core.Source;
        var faviconUri = core.FaviconUri;
        if (IsBlank(source) || string.IsNullOrWhiteSpace(faviconUri)) return;

        try
        {
            await using var stream = await core.GetFaviconAsync(CoreWebView2FaviconImageFormat.Png);
            if (stream is null) return;
            using var buffer = new MemoryStream();
            await stream.CopyToAsync(buffer);
            var bytes = buffer.ToArray();
            if (bytes.Length is 0 or > 131_072) return;
            var faviconData = Convert.ToBase64String(bytes);
            await Dispatcher.InvokeAsync(() => ApplyFavicon(tab, core, source, faviconUri, faviconData));
        }
        catch (Exception exception) when (exception is IOException or InvalidOperationException or System.Runtime.InteropServices.COMException)
        {
            Debug.WriteLine($"AIvyn browser favicon could not be read: {exception.GetType().Name}");
        }
    }

    private void ApplyFavicon(BrowserTab tab, CoreWebView2 core, string source, string faviconUri, string faviconData)
    {
        if (!_tabs.Contains(tab)
            || !ReferenceEquals(tab.View.CoreWebView2, core)
            || !string.Equals(core.Source, source, StringComparison.OrdinalIgnoreCase)
            || !string.Equals(core.FaviconUri, faviconUri, StringComparison.OrdinalIgnoreCase)) return;

        tab.FaviconData = faviconData;
        var historyEntry = _history.FirstOrDefault(entry =>
            string.Equals(entry.Address, source, StringComparison.OrdinalIgnoreCase));
        if (historyEntry is not null) historyEntry.FaviconData = faviconData;
        RefreshTabStrip();
        RefreshStartPage();
        SaveState();
    }

    private static FrameworkElement CreateSiteIcon(string? faviconData, double size, Thickness margin)
    {
        var source = LoadFaviconImage(faviconData);
        if (source is not null)
        {
            return new Image
            {
                Width = size,
                Height = size,
                Margin = margin,
                Source = source,
                Stretch = Stretch.Uniform,
                VerticalAlignment = VerticalAlignment.Center
            };
        }

        return new System.Windows.Shapes.Path
        {
            Width = size,
            Height = size,
            Margin = margin,
            Stroke = new SolidColorBrush(Color.FromRgb(143, 136, 125)),
            StrokeThickness = 1.2,
            StrokeStartLineCap = PenLineCap.Round,
            StrokeEndLineCap = PenLineCap.Round,
            StrokeLineJoin = PenLineJoin.Round,
            Data = Geometry.Parse("M7,1.5 A5.5,5.5 0 1 0 7,12.5 A5.5,5.5 0 1 0 7,1.5 M1.8,7 H12.2 M7,1.7 C4.4,4.4 4.4,9.6 7,12.3 M7,1.7 C9.6,4.4 9.6,9.6 7,12.3")
        };
    }

    private static ImageSource? LoadFaviconImage(string? faviconData)
    {
        if (string.IsNullOrWhiteSpace(faviconData)) return null;
        try
        {
            var bytes = Convert.FromBase64String(faviconData);
            if (bytes.Length is 0 or > 131_072) return null;
            using var stream = new MemoryStream(bytes);
            var image = new BitmapImage();
            image.BeginInit();
            image.CacheOption = BitmapCacheOption.OnLoad;
            image.DecodePixelWidth = 48;
            image.StreamSource = stream;
            image.EndInit();
            image.Freeze();
            return image;
        }
        catch (Exception exception) when (exception is FormatException or IOException or NotSupportedException)
        {
            return null;
        }
    }

    private void ClearHistoryButton_Click(object sender, RoutedEventArgs e)
    {
        if (_history.Count == 0) return;
        _history.Clear();
        RefreshStartPage();
        SaveState();
    }

    private async void HistoryEntryButton_Click(object sender, RoutedEventArgs e)
    {
        if (sender is not Button { Tag: string address }) return;
        try
        {
            await NavigateActiveAsync(address);
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException or IOException)
        {
            ShowError("Não foi possível abrir esse site.");
        }
    }

    private void LoadState()
    {
        try
        {
            if (!File.Exists(_stateFilePath)) return;
            var state = JsonSerializer.Deserialize<BrowserWorkspaceState>(File.ReadAllText(_stateFilePath));
            if (state is null) return;
            _history.AddRange((state.History ?? [])
                .Where(entry => entry is not null
                    && !string.IsNullOrWhiteSpace(entry.Address)
                    && IsAllowedUri(entry.Address))
                .Take(MaximumHistoryEntries));
            _restoredOpenTabs.AddRange((state.OpenTabs ?? [])
                .Where(IsAllowedUri)
                .Take(MaximumRestoredTabs));
            _lastSelectedAddress = state.LastSelectedAddress is { } address && IsAllowedUri(address)
                ? address
                : null;
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or JsonException)
        {
            Debug.WriteLine($"AIvyn browser state could not be read: {exception.GetType().Name}");
        }
    }

    private void SaveState()
    {
        try
        {
            var state = new BrowserWorkspaceState
            {
                History = _history.Take(MaximumHistoryEntries).ToList(),
                OpenTabs = _tabs
                    .OrderByDescending(tab => ReferenceEquals(tab, _activeTab))
                    .Where(tab => IsAllowedUri(tab.Address) && !IsBlank(tab.Address))
                    .Select(tab => tab.Address)
                    .Take(MaximumRestoredTabs)
                    .ToList(),
                LastSelectedAddress = _activeTab?.Address ?? _lastSelectedAddress
            };
            File.WriteAllText(_stateFilePath, JsonSerializer.Serialize(state));
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
        {
            Debug.WriteLine($"AIvyn browser state could not be saved: {exception.GetType().Name}");
        }
    }

    private void SetAddress(string? address)
    {
        _updatingAddress = true;
        AddressBox.Text = IsBlank(address) ? string.Empty : address;
        AddressPlaceholder.Visibility = string.IsNullOrEmpty(AddressBox.Text) ? Visibility.Visible : Visibility.Collapsed;
        _updatingAddress = false;
    }

    private void UpdateNavigationControls()
    {
        var core = _activeTab?.View.CoreWebView2;
        BackButton.IsEnabled = core?.CanGoBack == true;
        ForwardButton.IsEnabled = core?.CanGoForward == true;
        ReloadButton.IsEnabled = core is not null;
    }

    private CoreWebView2? GetObservedActiveCore(string observationId)
    {
        var tab = _activeTab;
        return tab is not null
            && string.Equals(tab.LastObservationId, observationId, StringComparison.Ordinal)
            ? tab.View.CoreWebView2
            : null;
    }

    private static async Task<bool> ExecuteBooleanScriptAsync(CoreWebView2 core, string script)
    {
        var result = await core.ExecuteScriptAsync(script);
        using var document = JsonDocument.Parse(result);
        return document.RootElement.ValueKind == JsonValueKind.True;
    }

    private static string ReadString(JsonElement element, string propertyName) =>
        element.TryGetProperty(propertyName, out var property) && property.ValueKind == JsonValueKind.String
            ? property.GetString() ?? string.Empty
            : string.Empty;

    private static string? ReadNullableString(JsonElement element, string propertyName) =>
        !element.TryGetProperty(propertyName, out var property) || property.ValueKind is JsonValueKind.Null or JsonValueKind.Undefined
            ? null
            : property.ValueKind == JsonValueKind.String ? property.GetString() : null;

    private static double ReadDouble(JsonElement element, string propertyName) =>
        element.TryGetProperty(propertyName, out var property) && property.TryGetDouble(out var value)
            ? value
            : 0;

    private static bool AreFinite(params double[] values) => values.All(double.IsFinite);

    private void PublishSnapshot() => SnapshotChanged?.Invoke(Snapshot);

    private static bool IsBlank(string? address) =>
        string.IsNullOrWhiteSpace(address) || string.Equals(address, "about:blank", StringComparison.OrdinalIgnoreCase);

    private static bool IsAllowedUri(string address) =>
        Uri.TryCreate(address, UriKind.Absolute, out var uri)
        && (uri.Scheme == Uri.UriSchemeHttp || uri.Scheme == Uri.UriSchemeHttps
            || uri.Scheme == "about" && uri.AbsoluteUri.Equals("about:blank", StringComparison.OrdinalIgnoreCase));

    private static string ResolveAddress(string input)
    {
        var value = input.Trim();
        if (value.Length == 0) return "about:blank";
        if (Uri.TryCreate(value, UriKind.Absolute, out var absolute))
        {
            if (absolute.Scheme is "http" or "https") return absolute.AbsoluteUri;
            if (absolute.Scheme == "about" && absolute.AbsoluteUri.Equals("about:blank", StringComparison.OrdinalIgnoreCase))
            {
                return "about:blank";
            }
            if (Regex.IsMatch(value, "^(localhost|127(?:\\.\\d{1,3}){3})(:\\d+)?(/|$)", RegexOptions.IgnoreCase))
            {
                return "http://" + value;
            }
            return SearchAddress(value);
        }

        if (value.Any(char.IsWhiteSpace)) return SearchAddress(value);
        if (Regex.IsMatch(value, "^(localhost|127(?:\\.\\d{1,3}){3})(:\\d+)?(/|$)", RegexOptions.IgnoreCase))
        {
            return "http://" + value;
        }
        if (!value.Contains('.')) return SearchAddress(value);
        return "https://" + value;
    }

    private static string SearchAddress(string query) =>
        "https://www.google.com/search?q=" + Uri.EscapeDataString(query);

    private static string GetHostLabel(string address)
    {
        if (!Uri.TryCreate(address, UriKind.Absolute, out var uri)) return "Nova aba";
        return uri.Host.StartsWith("www.", StringComparison.OrdinalIgnoreCase)
            ? uri.Host[4..]
            : uri.Host;
    }

    private void ShowError(string message)
    {
        BrowserErrorText.Text = message;
        BrowserErrorPanel.Visibility = Visibility.Visible;
    }

    private async void NewTabButton_Click(object sender, RoutedEventArgs e)
    {
        try { await OpenTabAsync(); }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException or IOException)
        {
            ShowError("Não foi possível abrir uma nova aba.");
        }
    }

    private void MinimizePanelButton_Click(object sender, RoutedEventArgs e) => CloseRequested?.Invoke(this, new RoutedEventArgs());

    private void ChatTabButton_Click(object sender, RoutedEventArgs e) =>
        ChatTabRequested?.Invoke(this, EventArgs.Empty);

    private void BackButton_Click(object sender, RoutedEventArgs e) => GoBack();

    private void ForwardButton_Click(object sender, RoutedEventArgs e) => GoForward();

    private void ReloadButton_Click(object sender, RoutedEventArgs e) => Reload();

    private async void AddressBox_KeyDown(object sender, KeyEventArgs e)
    {
        if (e.Key != Key.Enter) return;
        e.Handled = true;
        await NavigateFromTextBoxAsync(AddressBox);
    }

    private async void NewTabSearchBox_KeyDown(object sender, KeyEventArgs e)
    {
        if (e.Key != Key.Enter) return;
        e.Handled = true;
        await NavigateFromTextBoxAsync(NewTabSearchBox);
    }

    private void NewTabSearchBox_TextChanged(object sender, TextChangedEventArgs e)
    {
        if (NewTabSearchPlaceholder is not null)
        {
            NewTabSearchPlaceholder.Visibility = string.IsNullOrEmpty(NewTabSearchBox.Text)
                ? Visibility.Visible
                : Visibility.Collapsed;
        }
    }

    private async Task NavigateFromTextBoxAsync(TextBox source)
    {
        var address = source.Text.Trim();
        if (address.Length == 0) return;
        source.Clear();
        try
        {
            await NavigateActiveAsync(address);
            AddressBox.Focus();
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException or IOException)
        {
            ShowError("Não foi possível abrir este endereço.");
        }
    }

    private void AddressBox_TextChanged(object sender, TextChangedEventArgs e)
    {
        if (!_updatingAddress && AddressPlaceholder is not null)
        {
            AddressPlaceholder.Visibility = string.IsNullOrEmpty(AddressBox.Text) ? Visibility.Visible : Visibility.Collapsed;
        }
    }

    private async void TabButton_Click(object sender, RoutedEventArgs e)
    {
        if (sender is Button { Tag: string tabId }) await SelectTabAsync(tabId);
    }

    private async void CloseTabButton_Click(object sender, RoutedEventArgs e)
    {
        e.Handled = true;
        if (sender is Button { Tag: string tabId }) await CloseTabAsync(tabId);
    }

    private void BrowserWorkspace_PreviewKeyDown(object sender, KeyEventArgs e) =>
        HandleKeyboardShortcut(e);

    public bool HandleKeyboardShortcut(KeyEventArgs e)
    {
        var modifiers = Keyboard.Modifiers;
        var control = (modifiers & ModifierKeys.Control) != 0;
        var shift = (modifiers & ModifierKeys.Shift) != 0;
        var alt = (modifiers & ModifierKeys.Alt) != 0;

        if ((control && (e.Key is Key.C or Key.X or Key.Insert))
            || (shift && e.Key == Key.Delete))
        {
            e.Handled = true;
            return true;
        }
        else if (alt && e.Key == Key.Left)
        {
            GoBack();
        }
        else if (alt && e.Key == Key.Right)
        {
            GoForward();
        }
        else if ((e.Key == Key.F5 && modifiers == ModifierKeys.None)
            || (control && !shift && e.Key == Key.R))
        {
            Reload();
        }
        else if (control && !shift && (e.Key == Key.L || e.Key == Key.D))
        {
                AddressBox.Focus();
                AddressBox.SelectAll();
        }
        else if (control && shift && e.Key == Key.T)
        {
            _ = ReopenClosedTabAsync();
        }
        else if (control && !shift && e.Key == Key.T)
        {
            _ = OpenTabAsync();
        }
        else if (control && !shift && e.Key == Key.W && _activeTab is not null)
        {
            _ = CloseTabAsync(_activeTab.Id);
        }
        else if (control && e.Key == Key.Tab)
        {
            SelectRelativeTab(shift ? -1 : 1);
        }
        else if (control && TryGetTabOrdinal(e.Key, out var ordinal))
        {
            SelectTabByOrdinal(ordinal);
        }
        else
        {
            return false;
        }

        e.Handled = true;
        return true;
    }

    private async Task ReopenClosedTabAsync()
    {
        if (_closedTabAddresses.Count == 0) return;
        var address = _closedTabAddresses[0];
        _closedTabAddresses.RemoveAt(0);
        try { await OpenTabAsync(address); }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException or IOException)
        {
            ShowError("Não foi possível reabrir essa aba.");
        }
    }

    private void SelectRelativeTab(int offset)
    {
        if (_tabs.Count == 0) return;
        var index = _activeTab is null ? 0 : _tabs.IndexOf(_activeTab);
        var targetIndex = (index + offset + _tabs.Count) % _tabs.Count;
        SetActiveTab(_tabs[targetIndex]);
        SaveState();
    }

    private void SelectTabByOrdinal(int ordinal)
    {
        if (_tabs.Count == 0) return;
        var index = ordinal == 9 ? _tabs.Count - 1 : ordinal - 1;
        if (index < 0 || index >= _tabs.Count) return;
        SetActiveTab(_tabs[index]);
        SaveState();
    }

    private static bool TryGetTabOrdinal(Key key, out int ordinal)
    {
        ordinal = key switch
        {
            Key.D1 or Key.NumPad1 => 1,
            Key.D2 or Key.NumPad2 => 2,
            Key.D3 or Key.NumPad3 => 3,
            Key.D4 or Key.NumPad4 => 4,
            Key.D5 or Key.NumPad5 => 5,
            Key.D6 or Key.NumPad6 => 6,
            Key.D7 or Key.NumPad7 => 7,
            Key.D8 or Key.NumPad8 => 8,
            Key.D9 or Key.NumPad9 => 9,
            _ => 0
        };
        return ordinal != 0;
    }

    private sealed class BrowserTab(string id, WebView2 view)
    {
        public string Id { get; } = id;
        public WebView2 View { get; } = view;
        public string Title { get; set; } = "Nova aba";
        public string Address { get; set; } = "about:blank";
        public string? FaviconData { get; set; }
        public bool IsActive { get; set; }
        public bool IsLoading { get; set; }
        public string? LastObservationId { get; set; }
    }

    private sealed class BrowserWorkspaceState
    {
        public List<BrowserHistoryEntry> History { get; set; } = [];
        public List<string> OpenTabs { get; set; } = [];
        public string? LastSelectedAddress { get; set; }
    }

    private sealed class BrowserHistoryEntry
    {
        public string Title { get; set; } = "Site";
        public string Address { get; set; } = string.Empty;
        public string? FaviconData { get; set; }
        public int VisitCount { get; set; } = 1;
        public DateTimeOffset VisitedAt { get; set; }
    }
}

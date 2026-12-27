using System.ComponentModel;
using System.IO.Compression;
using System.Diagnostics;
using System.IO;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Animation;
using Microsoft.Web.WebView2.Core;
using Microsoft.Win32;
using Aivyn.Windows.Models;
using Aivyn.Windows.Services;

namespace Aivyn.Windows;

public partial class MainWindow : Window
{
    private static bool SignOutBroadcastInProgress;
    private readonly AivynAuthClient _authClient = new();
    private readonly BrowserAuthBridge _browserAuth = new();
    private readonly WindowsSessionStore _sessionStore = new();
    private readonly WindowsProjectStore _projectStore = new();
    private readonly WindowsWorkspaceStore _workspaceStore;
    private readonly Dictionary<string, string> _localFileHandles = new(StringComparer.Ordinal);
    private readonly HashSet<string> _pickedProjectFolders = new(StringComparer.OrdinalIgnoreCase);
    private string _approvalMode = "request";
    private AuthSession? _pendingSessionValidation;
    private AuthSession? _activeSession;
    private bool _webViewEventsConfigured;
    private bool _copyProtectionScriptInstalled;
    private string? _initialConversationId;
    private bool _busy;
    private bool _sidebarCollapsed;
    private bool _sidebarManuallyChanged;
    private bool _browserPanelOpen;
    private bool _browserPanelRequestedOpen;
    private bool _browserPanelRestoreFocusRequested;
    private Task? _browserPanelTransitionTask;
    private Task? _browserPanelInitializationTask;

    private const int DwmwaWindowCornerPreference = 33;
    private const int DwmwaBorderColor = 34;
    private const int DwmwaCaptionColor = 35;
    private const int DwmwaTextColor = 36;
    private const int DwmwaUseImmersiveDarkMode = 20;
    private const int DwmwaUseImmersiveDarkModeLegacy = 19;
    private const double SideBySideChatMinimumWidth = 660;
    private const double SideBySideBrowserMinimumWidth = 420;

    [DllImport("dwmapi.dll", PreserveSig = true)]
    private static extern int DwmSetWindowAttribute(nint windowHandle, int attribute, ref int value, int valueSize);

    public MainWindow()
        : this(null)
    {
    }

    public MainWindow(string? initialConversationId)
    {
        _initialConversationId = initialConversationId;
        _workspaceStore = new WindowsWorkspaceStore(_projectStore);
        InitializeComponent();
        SetAuthenticatedChrome(false);
        SecurityAuditLog.Write("app.window", "opened");
        BrowserPanel.RevealRequested += BrowserPanel_RevealRequested;
        BrowserPanel.ChatTabRequested += BrowserPanel_ChatTabRequested;
        SizeChanged += MainWindow_SizeChanged;
        WorkspaceView.SizeChanged += WorkspaceView_SizeChanged;
        SourceInitialized += Window_SourceInitialized;
        SetWorkspaceCommandsEnabled(false);
        UpdateWindowCaptionButtons();
    }

    private void Window_SourceInitialized(object? sender, EventArgs e)
    {
        var handle = new WindowInteropHelper(this).Handle;
        var enabled = 1;
        var result = SetDwmWindowAttribute(handle, DwmwaUseImmersiveDarkMode, enabled);
        if (result != 0) SetDwmWindowAttribute(handle, DwmwaUseImmersiveDarkModeLegacy, enabled);

        SetDwmWindowAttribute(handle, DwmwaCaptionColor, unchecked((int)0x00171614));
        SetDwmWindowAttribute(handle, DwmwaTextColor, unchecked((int)0x00DDEBF4));
        SetDwmWindowAttribute(handle, DwmwaBorderColor, unchecked((int)0xFFFFFFFE));
        SetDwmWindowAttribute(handle, DwmwaWindowCornerPreference, 1);
    }

    private static int SetDwmWindowAttribute(nint handle, int attribute, int value)
    {
        return DwmSetWindowAttribute(handle, attribute, ref value, sizeof(int));
    }

    private void MinimizeButton_Click(object sender, RoutedEventArgs e) =>
        WindowState = System.Windows.WindowState.Minimized;

    private void MaximizeRestoreButton_Click(object sender, RoutedEventArgs e)
    {
        WindowState = WindowState == System.Windows.WindowState.Maximized
            ? System.Windows.WindowState.Normal
            : System.Windows.WindowState.Maximized;
        UpdateWindowCaptionButtons();
    }

    private void CloseButton_Click(object sender, RoutedEventArgs e) => Close();

    private void Window_StateChanged(object? sender, EventArgs e) => UpdateWindowCaptionButtons();

    private void UpdateWindowCaptionButtons()
    {
        if (MaximizeRestoreButton is null || MaximizeRestoreIcon is null) return;
        var maximized = WindowState == System.Windows.WindowState.Maximized;
        MaximizeRestoreButton.ToolTip = maximized ? "Restaurar" : "Maximizar";
        AutomationProperties.SetName(MaximizeRestoreButton, maximized ? "Restaurar" : "Maximizar");
        MaximizeRestoreIcon.Data = Geometry.Parse(maximized
            ? "M8,4 H20 V16 M4,8 H16 V20 H4 Z"
            : "M5,5 H19 V19 H5 Z");
    }

    private void SetAuthenticatedChrome(bool authenticated)
    {
        AuthenticatedTopBarCommands.Visibility = authenticated ? Visibility.Visible : Visibility.Collapsed;
        MaximizeRestoreButton.Visibility = authenticated ? Visibility.Visible : Visibility.Collapsed;
        ResizeMode = authenticated ? ResizeMode.CanResize : ResizeMode.CanMinimize;
        TopBar.Background = authenticated
            ? new SolidColorBrush(Color.FromRgb(0x21, 0x1E, 0x1A))
            : (Brush)FindResource("CanvasBrush");
    }

    public IBrowserWorkspaceController BrowserController => BrowserPanel;

    private async void Window_Loaded(object sender, RoutedEventArgs e)
    {
        var savedSession = _sessionStore.Load();
        if (savedSession is null)
        {
            SecurityAuditLog.Write("auth.saved_session", "not_found_or_invalid");
            return;
        }

        SecurityAuditLog.Write("auth.saved_session", "found_validation_required");
        _pendingSessionValidation = savedSession;
        await ValidateSavedSessionAsync(savedSession);
    }

    private void SidebarToggleButton_Click(object sender, RoutedEventArgs e)
    {
        if (WorkspaceBrowser.CoreWebView2 is null) return;

        _sidebarManuallyChanged = true;
        ApplySidebarCollapsedState(!_sidebarCollapsed, syncWebView: true);
    }

    private void ApplySidebarCollapsedState(bool collapsed, bool syncWebView)
    {
        _sidebarCollapsed = collapsed;
        SidebarToggleIcon.Data = Geometry.Parse(_sidebarCollapsed
            ? "M5,3.75 H19 A1.75,1.75 0 0 1 20.75,5.5 V18.5 A1.75,1.75 0 0 1 19,20.25 H5 A1.75,1.75 0 0 1 3.25,18.5 V5.5 A1.75,1.75 0 0 1 5,3.75 Z M15,4 V20"
            : "M5,3.75 H19 A1.75,1.75 0 0 1 20.75,5.5 V18.5 A1.75,1.75 0 0 1 19,20.25 H5 A1.75,1.75 0 0 1 3.25,18.5 V5.5 A1.75,1.75 0 0 1 5,3.75 Z M9,4 V20");
        SidebarToggleButton.SetValue(
            AutomationProperties.NameProperty,
            _sidebarCollapsed ? "Mostrar menu lateral" : "Ocultar menu lateral");
        if (syncWebView && WorkspaceBrowser.CoreWebView2 is not null)
        {
            _ = WorkspaceBrowser.ExecuteScriptAsync(
                $"window.aivynWindows?.setSidebarCollapsed?.({_sidebarCollapsed.ToString().ToLowerInvariant()});");
        }
    }

    private void BackButton_Click(object sender, RoutedEventArgs e)
    {
        if (WorkspaceBrowser.CoreWebView2?.CanGoBack == true)
        {
            WorkspaceBrowser.CoreWebView2.GoBack();
        }
    }

    private void ForwardButton_Click(object sender, RoutedEventArgs e)
    {
        if (WorkspaceBrowser.CoreWebView2?.CanGoForward == true)
        {
            WorkspaceBrowser.CoreWebView2.GoForward();
        }
    }

    private void NewWindowMenuItem_Click(object sender, RoutedEventArgs e)
    {
        var window = new MainWindow();
        window.Show();
        window.Activate();
    }

    private async void NewChatMenuItem_Click(object sender, RoutedEventArgs e)
    {
        if (WorkspaceBrowser.CoreWebView2 is null) return;

        try
        {
            await WorkspaceBrowser.ExecuteScriptAsync("window.aivynWindows?.newChat?.();");
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException)
        {
            ShowWorkspaceError("Não foi possível iniciar uma nova conversa. Tente carregar a área novamente.");
        }
    }

    private void SignOutMenuItem_Click(object sender, RoutedEventArgs e) =>
        SignOutButton_Click(sender, e);

    private void ExitApplicationMenuItem_Click(object sender, RoutedEventArgs e) =>
        Application.Current.Shutdown();

    private void HelpCenterMenuItem_Click(object sender, RoutedEventArgs e)
    {
#if DEBUG
        var helpUri = new Uri(new Uri(BrowserAuthBridge.ApplicationUri.GetLeftPart(UriPartial.Authority)), "/help/");
#else
        var helpUri = new Uri("https://help.itsaivyn.com/");
#endif
        try
        {
            Process.Start(new ProcessStartInfo(helpUri.AbsoluteUri) { UseShellExecute = true });
        }
        catch (Exception exception) when (exception is InvalidOperationException or Win32Exception)
        {
            ShowStatus("Não foi possível abrir a central de ajuda.", isError: true);
        }
    }

    private void AboutMenuItem_Click(object sender, RoutedEventArgs e)
    {
        var version = typeof(MainWindow).Assembly.GetName().Version?.ToString(3) ?? "desenvolvimento";
        MessageBox.Show(this, $"AIvyn\nVersão {version}", "Sobre o AIvyn", MessageBoxButton.OK, MessageBoxImage.Information);
    }

    private async void BrowserContinueButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        _busy = true;
        SetBusy(true);
        HideStatus();
        SecurityAuditLog.Write("auth.desktop_login", "attempt");
        BrowserContinueContent.Visibility = Visibility.Collapsed;
        BrowserContinueLoading.Visibility = Visibility.Visible;
        BrowserWaitPanel.Visibility = Visibility.Visible;
        BrowserActionsPanel.Visibility = Visibility.Collapsed;
        BrowserWaitText.Text = "Abrindo o site para você entrar…";
        try
        {
            await System.Windows.Threading.Dispatcher.Yield(System.Windows.Threading.DispatcherPriority.Render);
            _browserAuth.Start();
            SecurityAuditLog.Write("auth.browser_open", "started");
            BrowserContinueButton.Visibility = Visibility.Collapsed;
            BrowserContinueLoading.Visibility = Visibility.Collapsed;
            BrowserWaitText.Text = "Continue no navegador. Esta janela abre depois que o site confirmar sua entrada.";
            BrowserActionsPanel.Visibility = Visibility.Visible;
            RetryBrowserButton.IsEnabled = true;
            CopyBrowserLinkButton.IsEnabled = true;
            var result = await _browserAuth.WaitForCodeAsync(TimeSpan.FromMinutes(5));
            if (result is null)
            {
                SecurityAuditLog.Write("auth.desktop_callback", "timeout_or_cancelled");
                BrowserContinueButton.Visibility = Visibility.Visible;
                BrowserContinueContent.Visibility = Visibility.Visible;
                BrowserWaitText.Text = "A entrada não foi concluída. Você pode tentar abrir o site novamente.";
                BrowserActionsPanel.Visibility = Visibility.Visible;
                ShowStatus("A entrada não foi concluída no navegador. Tente novamente.", isError: true);
                return;
            }

            BrowserWaitText.Text = "Confirmando sua entrada…";
            var exchange = await _authClient.ExchangeDesktopCodeAsync(result.Code, result.ReturnUri, result.State);
            if (exchange.Session is null)
            {
                SecurityAuditLog.Write("auth.desktop_exchange", "rejected");
                BrowserContinueButton.Visibility = Visibility.Visible;
                BrowserContinueContent.Visibility = Visibility.Visible;
                BrowserWaitText.Text = "Não foi possível confirmar sua entrada. Tente novamente pelo site.";
                ShowStatus(exchange.Error ?? "Não foi possível confirmar sua entrada. Tente novamente.", isError: true);
                return;
            }

            SecurityAuditLog.Write("auth.desktop_exchange", "validated");
            await CompleteLoginAsync(exchange.Session);
        }
        catch (Exception exception) when (exception is InvalidOperationException or Win32Exception or IOException)
        {
            SecurityAuditLog.Write("auth.browser_open", "failed");
            BrowserContinueButton.Visibility = Visibility.Visible;
            BrowserContinueContent.Visibility = Visibility.Visible;
            BrowserContinueLoading.Visibility = Visibility.Collapsed;
            BrowserWaitPanel.Visibility = Visibility.Visible;
            BrowserWaitText.Text = "Não foi possível abrir o site agora. Tente novamente ou copie o link.";
            BrowserActionsPanel.Visibility = Visibility.Visible;
            ShowStatus("Não foi possível abrir a entrada agora. Tente novamente.", isError: true);
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private void RetryBrowserButton_Click(object sender, RoutedEventArgs e)
    {
        if (string.IsNullOrWhiteSpace(_browserAuth.BrowserTargetUrl)) return;
        SecurityAuditLog.Write("auth.browser_retry", "attempt");
        try
        {
            Process.Start(new ProcessStartInfo(_browserAuth.BrowserTargetUrl) { UseShellExecute = true });
            SecurityAuditLog.Write("auth.browser_retry", "opened");
            BrowserWaitText.Text = "Abrimos o site novamente. Continue por lá para entrar.";
            HideStatus();
        }
        catch (Exception exception) when (exception is InvalidOperationException or Win32Exception)
        {
            SecurityAuditLog.Write("auth.browser_retry", "failed");
            ShowStatus("Não foi possível abrir o navegador. Copie o link e tente em outro navegador.", isError: true);
        }
    }

    private void CopyBrowserLinkButton_Click(object sender, RoutedEventArgs e)
    {
        if (string.IsNullOrWhiteSpace(_browserAuth.BrowserTargetUrl)) return;
        try
        {
            Clipboard.SetText(_browserAuth.BrowserTargetUrl);
            SecurityAuditLog.Write("auth.browser_link_copy", "completed");
            ShowStatus("Link copiado. Abra no navegador para continuar.");
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.ExternalException)
        {
            SecurityAuditLog.Write("auth.browser_link_copy", "failed");
            ShowStatus("Não foi possível copiar o link. Tente novamente.", isError: true);
        }
    }

    private async void RetrySavedSessionButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        SecurityAuditLog.Write("auth.saved_session_retry", "attempt");
        var savedSession = _pendingSessionValidation ?? _sessionStore.Load();
        if (savedSession is null)
        {
            SecurityAuditLog.Write("auth.saved_session_retry", "not_found_or_invalid");
            ShowLogin("Não encontramos uma sessão salva. Entre novamente.", isError: true);
            return;
        }

        await ValidateSavedSessionAsync(savedSession);
    }

    private void SignOutButton_Click(object sender, RoutedEventArgs e)
    {
        if (SignOutBroadcastInProgress) return;
        SecurityAuditLog.Write("auth.sign_out", "attempt");
        SignOutBroadcastInProgress = true;
        try
        {
            foreach (var window in Application.Current.Windows.OfType<MainWindow>().ToArray())
            {
                window._sessionStore.Clear();
                window.ClearWebViewAccountCookie();
                window._pendingSessionValidation = null;
                window._activeSession = null;
                window._localFileHandles.Clear();
                window._pickedProjectFolders.Clear();
                window.ShowStart();
            }
            SecurityAuditLog.Write("auth.sign_out", "completed");
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception)
        {
            SecurityAuditLog.Write("auth.sign_out", "failed");
            ShowSessionRecovery("Não foi possível limpar a sessão deste app. Tente novamente.");
        }
        finally
        {
            SignOutBroadcastInProgress = false;
        }
    }

    private async Task ValidateSavedSessionAsync(AuthSession savedSession)
    {
        if (_busy) return;
        _busy = true;
        _pendingSessionValidation = savedSession;
        SetBusy(true);
        SecurityAuditLog.Write("auth.session_validation", "attempt");
        ShowSessionChecking();
        try
        {
            var result = await _authClient.ValidateSessionAsync(savedSession.SessionToken);
            if (_pendingSessionValidation?.SessionToken != savedSession.SessionToken) return;
            if (result.Account is not null)
            {
                SecurityAuditLog.Write("auth.session_validation", "validated");
                _pendingSessionValidation = null;
                await OpenWorkspaceAsync(savedSession with { Account = result.Account });
                return;
            }

            if (IsExpiredSessionError(result.Error))
            {
                SecurityAuditLog.Write("auth.session_validation", "expired_or_invalid");
                _sessionStore.Clear();
                ClearWebViewAccountCookie();
                _pendingSessionValidation = null;
                _activeSession = null;
                ShowLogin("Sua sessão terminou. Entre novamente.", isError: true);
                return;
            }

            SecurityAuditLog.Write("auth.session_validation", "unavailable");
            ShowSessionRecovery(result.Error ?? "Não foi possível confirmar sua conta agora.");
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception or CryptographicException)
        {
            SecurityAuditLog.Write("auth.session_validation", "failed");
            if (_pendingSessionValidation?.SessionToken == savedSession.SessionToken)
            {
                ShowSessionRecovery("Não foi possível confirmar sua conta agora. Tente novamente.");
            }
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private async Task CompleteLoginAsync(AuthSession session)
    {
        SecurityAuditLog.Write("auth.session_validation", "post_exchange_attempt");
        var validation = await _authClient.ValidateSessionAsync(session.SessionToken);
        if (validation.Account is null)
        {
            SecurityAuditLog.Write("auth.session_validation", "post_exchange_rejected");
            ShowLogin("O site não confirmou uma sessão válida. Entre novamente pelo navegador.", isError: true);
            return;
        }

        SecurityAuditLog.Write("auth.session_validation", "post_exchange_validated");
        session = session with { Account = validation.Account };
        SecurityAuditLog.Write("auth.session_persist", "attempt");
        try
        {
            _sessionStore.Save(session);
            SecurityAuditLog.Write("auth.session_persist", "protected_and_saved");
            _pendingSessionValidation = null;
            await OpenWorkspaceAsync(session);
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception or CryptographicException)
        {
            SecurityAuditLog.Write("auth.session_persist", "failed");
            _pendingSessionValidation = null;
            ShowLogin("Sua conta foi confirmada, mas não conseguimos proteger a sessão neste app. Tente novamente.", isError: true);
        }
    }

    private void ShowStart()
    {
        SetAuthenticatedChrome(false);
        _activeSession = null;
        _localFileHandles.Clear();
        _pickedProjectFolders.Clear();
        FinishClosingBrowserPanel();
        StartView.Visibility = Visibility.Visible;
        WorkspaceView.Visibility = Visibility.Collapsed;
        WorkspaceBrowser.Visibility = Visibility.Collapsed;
        HideStatus();
        BrowserContinueButton.Visibility = Visibility.Visible;
        BrowserContinueContent.Visibility = Visibility.Visible;
        BrowserContinueLoading.Visibility = Visibility.Collapsed;
        BrowserWaitPanel.Visibility = Visibility.Collapsed;
        BrowserActionsPanel.Visibility = Visibility.Collapsed;
        WorkspaceStatusPanel.Visibility = Visibility.Collapsed;
        WorkspaceErrorPanel.Visibility = Visibility.Collapsed;
        RetrySavedSessionButton.Visibility = Visibility.Collapsed;
        RetryWorkspaceButton.Visibility = Visibility.Collapsed;
        SignOutButton.Visibility = Visibility.Collapsed;
        SetWorkspaceCommandsEnabled(false);
    }

    private void ShowLogin(string? message = null, bool isError = false)
    {
        ShowStart();
        if (string.IsNullOrWhiteSpace(message)) HideStatus();
        else ShowStatus(message, isError);
    }

    private void ShowSessionChecking()
    {
        SetAuthenticatedChrome(false);
        StartView.Visibility = Visibility.Collapsed;
        WorkspaceView.Visibility = Visibility.Visible;
        WorkspaceBrowser.Visibility = Visibility.Collapsed;
        WorkspaceStatusPanel.Visibility = Visibility.Visible;
        WorkspaceStatusTitle.Text = "Validando acesso…";
        WorkspaceStatusText.Text = "Confirmando sua sessão protegida.";
        WorkspaceErrorPanel.Visibility = Visibility.Collapsed;
        RetrySavedSessionButton.Visibility = Visibility.Collapsed;
        RetryWorkspaceButton.Visibility = Visibility.Collapsed;
        SignOutButton.Visibility = Visibility.Collapsed;
        SetWorkspaceCommandsEnabled(false);
    }

    private void ShowSessionRecovery(string message)
    {
        SetAuthenticatedChrome(false);
        _activeSession = null;
        _localFileHandles.Clear();
        _pickedProjectFolders.Clear();
        ClearWebViewAccountCookie();
        StartView.Visibility = Visibility.Collapsed;
        WorkspaceView.Visibility = Visibility.Visible;
        WorkspaceBrowser.Visibility = Visibility.Collapsed;
        WorkspaceStatusPanel.Visibility = Visibility.Visible;
        WorkspaceStatusTitle.Text = "Não foi possível confirmar o acesso.";
        WorkspaceStatusText.Text = "Confira sua conexão e tente novamente.";
        WorkspaceErrorText.Text = message;
        WorkspaceErrorPanel.Visibility = Visibility.Visible;
        RetrySavedSessionButton.Visibility = _pendingSessionValidation is null ? Visibility.Collapsed : Visibility.Visible;
        RetryWorkspaceButton.Visibility = Visibility.Collapsed;
        SignOutButton.Visibility = Visibility.Visible;
        SetWorkspaceCommandsEnabled(false);
    }

    private async Task OpenWorkspaceAsync(AuthSession session)
    {
        SecurityAuditLog.Write("auth.workspace_open", "attempt");
        _activeSession = session;
        SetAuthenticatedChrome(true);
        StartView.Visibility = Visibility.Collapsed;
        WorkspaceView.Visibility = Visibility.Visible;
        WorkspaceBrowser.Visibility = Visibility.Collapsed;
        WorkspaceStatusPanel.Visibility = Visibility.Visible;
        WorkspaceStatusTitle.Text = "Abrindo o AIvyn…";
        WorkspaceStatusText.Text = "Carregando sua conta autorizada.";
        WorkspaceErrorPanel.Visibility = Visibility.Collapsed;
        RetrySavedSessionButton.Visibility = Visibility.Collapsed;
        RetryWorkspaceButton.Visibility = Visibility.Collapsed;
        SignOutButton.Visibility = Visibility.Collapsed;

        try
        {
            var core = WorkspaceBrowser.CoreWebView2;
            if (core is null)
            {
                var environment = await WindowsWebViewEnvironment.GetSharedAsync();
                await WorkspaceBrowser.EnsureCoreWebView2Async(environment);
                core = WorkspaceBrowser.CoreWebView2;
            }
            if (core is null) throw new InvalidOperationException("The AIvyn workspace did not initialize.");

            if (!_webViewEventsConfigured)
            {
                core.NavigationStarting += WorkspaceBrowser_NavigationStarting;
                core.NewWindowRequested += WorkspaceBrowser_NewWindowRequested;
                core.ProcessFailed += WorkspaceBrowser_ProcessFailed;
                core.WebResourceResponseReceived += WorkspaceBrowser_WebResourceResponseReceived;
                core.WebMessageReceived += WorkspaceBrowser_WebMessageReceived;
                core.HistoryChanged += WorkspaceBrowser_HistoryChanged;
                core.NavigationCompleted += WorkspaceBrowser_NavigationCompleted;
                core.PermissionRequested += (_, permission) =>
                {
                    if (permission.PermissionKind != CoreWebView2PermissionKind.ClipboardRead) return;
                    permission.State = CoreWebView2PermissionState.Deny;
                    permission.Handled = true;
                };
                _webViewEventsConfigured = true;
            }

            core.Settings.AreDevToolsEnabled = false;
            core.Settings.IsStatusBarEnabled = false;
            core.Settings.IsZoomControlEnabled = false;
            core.Settings.AreDefaultContextMenusEnabled = false;
            core.Settings.IsWebMessageEnabled = true;
            if (!_copyProtectionScriptInstalled)
            {
                await core.AddScriptToExecuteOnDocumentCreatedAsync(WorkspaceCopyProtectionScript);
                _copyProtectionScriptInstalled = true;
            }

            var apiUri = AivynAuthClient.ApiBaseUri;
            var cookie = core.CookieManager.CreateCookie(
                AivynAuthClient.AccountSessionCookieName,
                session.SessionToken,
                apiUri.Host,
                "/");
            cookie.IsHttpOnly = true;
            cookie.IsSecure = apiUri.Scheme == Uri.UriSchemeHttps;
            cookie.SameSite = CoreWebView2CookieSameSiteKind.Lax;
            core.CookieManager.AddOrUpdateCookie(cookie);

            var appUri = new UriBuilder(BrowserAuthBridge.ApplicationUri)
            {
                Query = "ui=20261224-2",
                Fragment = "home"
            };
            WorkspaceBrowser.Visibility = Visibility.Visible;
            core.Navigate(appUri.Uri.AbsoluteUri);
            SecurityAuditLog.Write("auth.workspace_open", "navigation_started");
            SetWorkspaceCommandsEnabled(false);
        }
        catch (Exception exception)
        {
            SecurityAuditLog.Write("auth.workspace_open", "failed");
            Debug.WriteLine($"AIvyn workspace initialization failed: {exception.GetType().Name}");
            ShowWorkspaceError("O AIvyn não abriu. Verifique se o Microsoft Edge WebView2 está disponível e tente novamente.");
        }
    }

    private void WorkspaceBrowser_NavigationStarting(object? sender, CoreWebView2NavigationStartingEventArgs e)
    {
        var allowed = _activeSession is not null && IsSameOrigin(e.Uri, BrowserAuthBridge.ApplicationUri);
        SecurityAuditLog.Write("webview.navigation", allowed ? "same_origin_allowed" : "blocked_session_or_origin");
        if (!allowed) e.Cancel = true;
    }

    private void WorkspaceBrowser_NewWindowRequested(object? sender, CoreWebView2NewWindowRequestedEventArgs e)
    {
        e.Handled = true;
        if (_activeSession is null)
        {
            SecurityAuditLog.Write("webview.new_window", "blocked_without_session");
            return;
        }
        if (IsSameOrigin(e.Uri, BrowserAuthBridge.ApplicationUri))
        {
            SecurityAuditLog.Write("webview.new_window", "same_origin_redirected_in_app");
            WorkspaceBrowser.CoreWebView2?.Navigate(e.Uri);
            return;
        }

        if (Uri.TryCreate(e.Uri, UriKind.Absolute, out var uri) && uri.Scheme == Uri.UriSchemeHttps)
        {
            SecurityAuditLog.Write("webview.new_window", "https_opened_externally");
            try
            {
                Process.Start(new ProcessStartInfo(uri.AbsoluteUri) { UseShellExecute = true });
            }
            catch (Exception exception) when (exception is InvalidOperationException or Win32Exception)
            {
                ShowWorkspaceError("Não foi possível abrir esse link.");
            }
        }
        else SecurityAuditLog.Write("webview.new_window", "blocked_invalid_or_insecure");
    }

    private async void WorkspaceBrowser_NavigationCompleted(object? sender, CoreWebView2NavigationCompletedEventArgs e)
    {
        if (e.IsSuccess)
        {
            SecurityAuditLog.Write("webview.navigation_result", "completed");
            WorkspaceStatusPanel.Visibility = Visibility.Collapsed;
            try
            {
                var core = WorkspaceBrowser.CoreWebView2;
                if (core is not null)
                {
                    await core.ExecuteScriptAsync(WindowsWorkspaceExperience.BuildStylesheetScript());
                    await core.ExecuteScriptAsync(WindowsWorkspaceExperience.BuildBehaviorScript());
                    await core.ExecuteScriptAsync(
                        $"window.aivynWindows?.setSidebarCollapsed?.({_sidebarCollapsed.ToString().ToLowerInvariant()});");
                    if (_initialConversationId is not null)
                    {
                        await core.ExecuteScriptAsync(
                            $"window.aivynConversationActions?.open?.({JsonSerializer.Serialize(_initialConversationId)});");
                        _initialConversationId = null;
                    }
                }
            }
            catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException)
            {
                Debug.WriteLine($"AIvyn Windows workspace enhancement failed: {exception.GetType().Name}");
            }
            UpdateWorkspaceNavigationState();
            return;
        }

        SecurityAuditLog.Write("webview.navigation_result", "failed");
        SetWorkspaceCommandsEnabled(false);
        ShowWorkspaceError("Confira sua conexão e tente novamente.");
    }

    private void WorkspaceBrowser_HistoryChanged(object? sender, object e) => UpdateWorkspaceNavigationState();

    private void WorkspaceBrowser_WebMessageReceived(object? sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        if (_activeSession is null)
        {
            SecurityAuditLog.Write("workspace.bridge_message", "blocked_without_session");
            return;
        }
        if (!IsSameOrigin(e.Source, BrowserAuthBridge.ApplicationUri))
        {
            SecurityAuditLog.Write("workspace.bridge_message", "blocked_origin");
            return;
        }
        if (e.WebMessageAsJson.Length > 64 * 1024)
        {
            SecurityAuditLog.Write("workspace.bridge_message", "blocked_oversized");
            return;
        }

        try
        {
            using var message = JsonDocument.Parse(e.WebMessageAsJson);
            if (message.RootElement.ValueKind != JsonValueKind.Object
                || !message.RootElement.TryGetProperty("type", out var typeElement)
                || typeElement.ValueKind != JsonValueKind.String)
            {
                SecurityAuditLog.Write("workspace.bridge_message", "blocked_invalid_shape");
                return;
            }
            var type = typeElement.GetString();
            SecurityAuditLog.Write("workspace.bridge_message", "same_origin_received");
            if (type == "projects.list") ReplyWithProjects(message.RootElement);
            else if (type == "projects.pick-folder") PickProjectFolder(message.RootElement);
            else if (type == "projects.create") CreateProject(message.RootElement);
            else if (type == "permissions.get-mode") ReplyWithLocalApprovalMode(message.RootElement);
            else if (type == "permissions.set-mode") SetLocalApprovalMode(message.RootElement);
            else if (type == "permissions.request-full-access") RequestFullAccessPermission(message.RootElement);
            else if (type == "workspace.ensure") EnsureConversationWorkspace(message.RootElement);
            else if (type == "files.pick") PickLocalFiles(message.RootElement);
            else if (type == "files.read-text") ReadLocalFileText(message.RootElement);
            else if (type == "archives.extract") ExtractLocalArchive(message.RootElement);
            else if (type == "conversation.open-window"
                && message.RootElement.TryGetProperty("conversationId", out var conversationIdElement)
                && conversationIdElement.ValueKind == JsonValueKind.String)
            {
                var conversationId = conversationIdElement.GetString();
                if (Guid.TryParse(conversationId, out _))
                {
                    var window = new MainWindow(conversationId);
                    window.Show();
                    window.Activate();
                }
            }
            else if (type == "browser.open") _ = SetBrowserPanelOpenAsync(true);
            else if (type == "browser.close") _ = SetBrowserPanelOpenAsync(false, restoreFocus: true);
            else if (type == "browser.navigate"
                && message.RootElement.TryGetProperty("address", out var addressElement)
                && addressElement.ValueKind == JsonValueKind.String)
            {
                _ = NavigateMarkdownLinkAsync(addressElement.GetString() ?? string.Empty);
            }
            else SecurityAuditLog.Write("workspace.bridge_message", "unsupported_type");
        }
        catch (JsonException)
        {
            SecurityAuditLog.Write("workspace.bridge_message", "blocked_invalid_json");
            Debug.WriteLine("AIvyn Windows ignored an invalid workspace message.");
        }
    }

    private async Task NavigateMarkdownLinkAsync(string address)
    {
        if (!Uri.TryCreate(address, UriKind.Absolute, out var uri)
            || (!uri.Scheme.Equals(Uri.UriSchemeHttp, StringComparison.OrdinalIgnoreCase)
                && !uri.Scheme.Equals(Uri.UriSchemeHttps, StringComparison.OrdinalIgnoreCase))
            || !string.IsNullOrEmpty(uri.UserInfo)) return;

        try
        {
            await SetBrowserPanelOpenAsync(true);
            await BrowserPanel.InitializeAsync();
            await BrowserPanel.NavigateActiveAsync(uri.AbsoluteUri);
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException or IOException)
        {
            Debug.WriteLine($"AIvyn Markdown link could not open in the browser: {exception.GetType().Name}");
        }
    }

    private void BrowserPanel_RevealRequested(object? sender, EventArgs e) =>
        _ = SetBrowserPanelOpenAsync(true);

    private void BrowserPanel_ChatTabRequested(object? sender, EventArgs e) =>
        _ = SetBrowserPanelOpenAsync(false, restoreFocus: true);

    private void Window_PreviewMouseDown(object sender, MouseButtonEventArgs e)
    {
        if (IsWithin(e.OriginalSource as DependencyObject, WorkspaceBrowser)) return;
        _ = CloseWorkspacePopoversAsync();
    }

    private async Task CloseWorkspacePopoversAsync()
    {
        if (WorkspaceBrowser.CoreWebView2 is not { } core) return;
        try
        {
            await core.ExecuteScriptAsync("window.aivynWindows?.closeAllPopovers?.();");
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException)
        {
            Debug.WriteLine($"AIvyn Windows popover dismissal failed: {exception.GetType().Name}");
        }
    }

    private static bool IsWithin(DependencyObject? element, DependencyObject ancestor)
    {
        while (element is not null)
        {
            if (ReferenceEquals(element, ancestor)) return true;
            element = element switch
            {
                Visual visual => VisualTreeHelper.GetParent(visual),
                FrameworkContentElement frameworkContent => frameworkContent.Parent,
                ContentElement content => ContentOperations.GetParent(content),
                _ => null
            };
        }
        return false;
    }

    private void Window_PreviewKeyDown(object sender, KeyEventArgs e)
    {
        var control = (Keyboard.Modifiers & ModifierKeys.Control) != 0;
        if ((control && (e.Key is Key.C or Key.X or Key.Insert))
            || ((Keyboard.Modifiers & ModifierKeys.Shift) != 0 && e.Key == Key.Delete))
        {
            e.Handled = true;
            return;
        }
        if (_browserPanelOpen) BrowserPanel.HandleKeyboardShortcut(e);
    }

    private const string WorkspaceCopyProtectionScript = """
        (() => {
          if (window.__aivynCopyProtectionInstalled) return;
          window.__aivynCopyProtectionInstalled = true;
          const blockCopy = event => { event.preventDefault(); };
          document.addEventListener("copy", blockCopy, true);
          document.addEventListener("cut", blockCopy, true);
          document.addEventListener("contextmenu", event => event.preventDefault(), true);
          document.addEventListener("keydown", event => {
            const key = String(event.key || "").toLowerCase();
            if (((event.ctrlKey || event.metaKey) && (key === "c" || key === "x" || key === "insert"))
              || (event.shiftKey && key === "delete")) {
              event.preventDefault();
              event.stopImmediatePropagation();
            }
          }, true);
          document.addEventListener("contextmenu", event => event.preventDefault(), true);
          try {
            const clipboard = navigator.clipboard;
            for (const method of ["write", "writeText"]) {
              if (clipboard && typeof clipboard[method] === "function") {
                Object.defineProperty(clipboard, method, { configurable: false, value: () => Promise.reject(new DOMException("A cópia de conteúdo está desativada.", "NotAllowedError")) });
              }
            }
          } catch { }
        })();
        """;

    private void ReplyWithProjects(JsonElement request)
    {
        var requestId = GetRequestId(request);
        PostWorkspaceMessage(new
        {
            type = "projects.list.result",
            requestId,
            projects = _projectStore.GetAvailable().Select(project => new { id = project.Id, name = project.Name }).ToArray()
        });
    }

    private void PickProjectFolder(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.project_folder_picker", "attempt");
        var dialog = new OpenFolderDialog
        {
            Title = "Escolha uma pasta para o projeto",
            Multiselect = false
        };
        var selected = dialog.ShowDialog(this) == true;
        var folderPath = selected ? Path.GetFullPath(dialog.FolderName) : null;
        if (folderPath is not null) _pickedProjectFolders.Add(folderPath);
        SecurityAuditLog.Write("local.project_folder_picker", selected ? "selected" : "cancelled");
        PostWorkspaceMessage(new
        {
            type = "projects.folder-picked",
            requestId,
            folderPath,
            folderName = folderPath is not null ? Path.GetFileName(Path.TrimEndingDirectorySeparator(folderPath)) : null
        });
    }

    private void CreateProject(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.project_create", "attempt");
        try
        {
            if (!request.TryGetProperty("name", out var nameElement) || nameElement.ValueKind != JsonValueKind.String
                || !request.TryGetProperty("folderPath", out var pathElement) || pathElement.ValueKind != JsonValueKind.String)
            {
                throw new ArgumentException("Informe o nome e uma pasta para o projeto.");
            }

            var folderPath = Path.GetFullPath(pathElement.GetString() ?? string.Empty);
            if (!_pickedProjectFolders.Remove(folderPath))
                throw new InvalidOperationException("Escolha a pasta do projeto pela janela do Windows antes de continuar.");
            var project = _projectStore.Create(nameElement.GetString() ?? string.Empty, folderPath);
            SecurityAuditLog.Write("local.project_create", "completed");
            PostWorkspaceMessage(new
            {
                type = "projects.created",
                requestId,
                ok = true,
                project = new { id = project.Id, name = project.Name },
                projects = _projectStore.GetAvailable().Select(item => new { id = item.Id, name = item.Name }).ToArray()
            });
        }
        catch (Exception exception) when (exception is ArgumentException or DirectoryNotFoundException or InvalidOperationException or IOException or UnauthorizedAccessException)
        {
            SecurityAuditLog.Write("local.project_create", "rejected_or_failed");
            PostWorkspaceMessage(new { type = "projects.created", requestId, ok = false, error = exception.Message });
        }
    }

    private void SetLocalApprovalMode(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.access_mode", "change_attempt");
        var mode = GetStringProperty(request, "mode");
        if (mode is not ("request" or "approve"))
        {
            SecurityAuditLog.Write("local.access_mode", "invalid_value_rejected");
            PostWorkspaceMessage(new { type = "permissions.mode.updated", requestId, ok = false });
            return;
        }

        _approvalMode = mode;
        SecurityAuditLog.Write("local.access_mode", "changed");
        PostWorkspaceMessage(new { type = "permissions.mode.updated", requestId, ok = true, mode });
    }

    private void ReplyWithLocalApprovalMode(JsonElement request) =>
        PostWorkspaceMessage(new
        {
            type = "permissions.mode.updated",
            requestId = GetRequestId(request),
            ok = true,
            mode = _approvalMode
        });

    private void RequestFullAccessPermission(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.access_full_mode", "requested");
        var dialog = new LocalAccessConfirmationWindow { Owner = this };
        var approved = dialog.ShowDialog() == true;
        if (approved) _approvalMode = "full";
        SecurityAuditLog.Write("local.access_full_mode", approved ? "approved" : "denied");
        PostWorkspaceMessage(new
        {
            type = "permissions.full-access-result",
            requestId,
            ok = true,
            approved,
            mode = _approvalMode
        });
    }

    private void EnsureConversationWorkspace(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.workspace_access", "attempt");
        try
        {
            var conversationId = GetStringProperty(request, "conversationId");
            var projectId = GetStringProperty(request, "projectId");
            var workspace = _workspaceStore.Ensure(conversationId, projectId);
            SecurityAuditLog.Write("local.workspace_access", "allowed");
            PostWorkspaceMessage(new
            {
                type = "workspace.ready",
                requestId,
                ok = true,
                label = workspace.Label,
                managed = workspace.IsManaged
            });
        }
        catch (Exception exception) when (exception is ArgumentException or DirectoryNotFoundException or IOException or UnauthorizedAccessException)
        {
            SecurityAuditLog.Write("local.workspace_access", "rejected_or_failed");
            PostWorkspaceMessage(new { type = "workspace.ready", requestId, ok = false, error = exception.Message });
        }
    }

    private void PickLocalFiles(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.file_picker", "attempt");
        var dialog = new OpenFileDialog
        {
            Title = "Escolha arquivos para usar neste computador",
            Multiselect = true,
            CheckFileExists = true,
            DereferenceLinks = true,
            Filter = "Todos os arquivos (*.*)|*.*"
        };
        if (dialog.ShowDialog(this) != true)
        {
            SecurityAuditLog.Write("local.file_picker", "cancelled");
            PostWorkspaceMessage(new { type = "files.picked", requestId, files = Array.Empty<object>() });
            return;
        }

        if (_localFileHandles.Count + dialog.FileNames.Length > 512)
        {
            SecurityAuditLog.Write("local.file_picker", "limit_rejected");
            PostWorkspaceMessage(new { type = "files.picked", requestId, ok = false, error = "Feche esta janela e abra uma nova para limpar a lista de arquivos locais." });
            return;
        }

        var files = new List<object>();
        foreach (var path in dialog.FileNames)
        {
            var info = new FileInfo(path);
            if (!info.Exists) continue;
            var id = Guid.NewGuid().ToString("N");
            _localFileHandles[id] = info.FullName;
            var extension = info.Extension.ToLowerInvariant();
            files.Add(new
            {
                id,
                name = info.Name,
                sizeBytes = info.Length,
                mediaType = GetLocalMediaType(extension),
                isText = IsReadableTextExtension(extension),
                isArchive = extension == ".zip"
            });
        }

        PostWorkspaceMessage(new { type = "files.picked", requestId, files });
        SecurityAuditLog.Write("local.file_picker", "selection_registered");
    }

    private void ReadLocalFileText(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.file_read", "attempt");
        try
        {
            var path = ResolveLocalFileHandle(request);
            var extension = Path.GetExtension(path).ToLowerInvariant();
            if (!IsReadableTextExtension(extension)) throw new InvalidOperationException("Este formato não pode ser lido como texto.");
            RequireLocalApproval(path, "ler o conteúdo do arquivo", changesData: false);

            var info = new FileInfo(path);
            const int maxCharacters = 80_000;

            using var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read);
            using var reader = new StreamReader(stream, detectEncodingFromByteOrderMarks: true);
            var buffer = new char[maxCharacters + 1];
            var read = reader.ReadBlock(buffer, 0, buffer.Length);
            var truncated = read > maxCharacters || !reader.EndOfStream;
            var content = new string(buffer, 0, Math.Min(read, maxCharacters));
            PostWorkspaceMessage(new { type = "files.text-read", requestId, ok = true, content, truncated });
            SecurityAuditLog.Write("local.file_read", "allowed_and_completed");
        }
        catch (Exception exception) when (exception is ArgumentException or IOException or UnauthorizedAccessException or InvalidOperationException)
        {
            SecurityAuditLog.Write("local.file_read", "denied_or_failed");
            PostWorkspaceMessage(new { type = "files.text-read", requestId, ok = false, error = exception.Message });
        }
    }

    private void ExtractLocalArchive(JsonElement request)
    {
        var requestId = GetRequestId(request);
        SecurityAuditLog.Write("local.archive_extract", "attempt");
        string? destination = null;
        try
        {
            var archivePath = ResolveLocalFileHandle(request);
            if (!Path.GetExtension(archivePath).Equals(".zip", StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Escolha um arquivo ZIP para extrair.");
            var projectId = GetStringProperty(request, "projectId");
            var projectRoot = string.IsNullOrWhiteSpace(projectId)
                ? _workspaceStore.Ensure(GetStringProperty(request, "conversationId"), null).FolderPath
                : _workspaceStore.ResolveProjectRoot(projectId);
            RequireLocalApproval(archivePath, "extrair um pacote ZIP no projeto", changesData: true);

            const int maxEntries = 10_000;
            const long maxTotalBytes = 512L * 1024 * 1024;
            const long maxEntryBytes = 128L * 1024 * 1024;
            using var archive = ZipFile.OpenRead(archivePath);
            if (archive.Entries.Count > maxEntries) throw new InvalidOperationException("O pacote tem arquivos demais para extração segura.");
            long declaredBytes = 0;
            foreach (var entry in archive.Entries)
            {
                if (entry.Length > maxEntryBytes || entry.Length > maxTotalBytes - declaredBytes)
                    throw new InvalidOperationException("O pacote excede o limite de extração local de 512 MB.");
                declaredBytes += entry.Length;
            }

            var baseName = Path.GetFileNameWithoutExtension(archivePath);
            var safeName = string.Concat(baseName.Select(character => Path.GetInvalidFileNameChars().Contains(character) ? '_' : character));
            if (string.IsNullOrWhiteSpace(safeName)) safeName = "arquivo";
            var extractedRoot = Path.Combine(projectRoot, ".aivyn", "extracted");
            Directory.CreateDirectory(extractedRoot);
            if (HasReparsePointBetween(projectRoot, extractedRoot))
                throw new IOException("A pasta de extração foi substituída por um atalho. Escolha outro projeto.");
            destination = Path.Combine(extractedRoot, $"{safeName}-{DateTime.UtcNow:yyyyMMdd-HHmmss}-{Guid.NewGuid().ToString("N")[..8]}");
            Directory.CreateDirectory(destination);
            if (HasReparsePointBetween(projectRoot, destination))
                throw new IOException("A pasta de extração foi substituída por um atalho. Escolha outro projeto.");
            var destinationPrefix = Path.GetFullPath(destination).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
            var extractedFiles = 0;
            long extractedBytes = 0;
            foreach (var entry in archive.Entries)
            {
                if (entry.FullName.Length == 0) continue;
                if (entry.FullName.Count(character => character is '/' or '\\') > 32)
                    throw new InvalidOperationException("O pacote excede a profundidade máxima de pastas.");
                var unixType = (entry.ExternalAttributes >> 16) & 0xF000;
                if (unixType == 0xA000) throw new InvalidOperationException("O pacote contém um link que não pode ser extraído com segurança.");
                var normalizedEntry = entry.FullName.Replace('\\', '/');
                var segments = normalizedEntry.Split('/', StringSplitOptions.RemoveEmptyEntries);
                if (normalizedEntry.StartsWith("/", StringComparison.Ordinal)
                    || entry.FullName.Contains(':')
                    || entry.FullName.Any(char.IsControl)
                    || segments.Any(segment => segment is "." or ".."))
                    throw new InvalidOperationException("O pacote contém um nome de arquivo inválido.");

                var target = Path.GetFullPath(Path.Combine(destination, normalizedEntry.Replace('/', Path.DirectorySeparatorChar)));
                if (!target.StartsWith(destinationPrefix, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("O pacote tenta gravar fora da pasta de extração.");
                if (entry.FullName.EndsWith('/') || entry.FullName.EndsWith('\\'))
                {
                    Directory.CreateDirectory(target);
                    continue;
                }

                var parent = Path.GetDirectoryName(target) ?? throw new IOException("Caminho de extração inválido.");
                Directory.CreateDirectory(parent);
                if (HasReparsePointBetween(destination, parent))
                    throw new IOException("O pacote contém um caminho que usa um atalho de pasta.");
                using var input = entry.Open();
                using var output = new FileStream(target, FileMode.CreateNew, FileAccess.Write, FileShare.None);
                var buffer = new byte[64 * 1024];
                long entryBytes = 0;
                while (true)
                {
                    var read = input.Read(buffer, 0, buffer.Length);
                    if (read == 0) break;
                    entryBytes += read;
                    extractedBytes += read;
                    if (entryBytes > maxEntryBytes || extractedBytes > maxTotalBytes)
                        throw new InvalidOperationException("A extração ultrapassou o limite seguro de 512 MB.");
                    output.Write(buffer, 0, read);
                }
                extractedFiles++;
            }

            var workspaceLabel = string.IsNullOrWhiteSpace(projectId)
                ? "workspace local"
                : _projectStore.GetAvailable(projectId)?.Name ?? "projeto";
            PostWorkspaceMessage(new { type = "archives.extracted", requestId, ok = true, fileCount = extractedFiles, workspaceLabel });
            SecurityAuditLog.Write("local.archive_extract", "allowed_and_completed");
        }
        catch (Exception exception) when (exception is ArgumentException or IOException or UnauthorizedAccessException or InvalidOperationException or InvalidDataException)
        {
            SecurityAuditLog.Write("local.archive_extract", "denied_or_failed");
            if (destination is not null)
            {
                try { if (Directory.Exists(destination)) Directory.Delete(destination, recursive: true); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
            PostWorkspaceMessage(new { type = "archives.extracted", requestId, ok = false, error = exception.Message });
        }
    }

    private string ResolveLocalFileHandle(JsonElement request)
    {
        var id = GetStringProperty(request, "fileId");
        if (!_localFileHandles.TryGetValue(id, out var path) || !File.Exists(path))
            throw new FileNotFoundException("Este arquivo local não está mais disponível. Anexe novamente e tente de novo.");
        return path;
    }

    private void RequireLocalApproval(string path, string action, bool changesData)
    {
        var name = Path.GetFileName(path);
        var normalizedPath = path.Replace('\\', '/');
        var sensitive = name.StartsWith(".env", StringComparison.OrdinalIgnoreCase)
            || normalizedPath.Contains("/.ssh/", StringComparison.OrdinalIgnoreCase)
            || normalizedPath.Contains("/secrets/", StringComparison.OrdinalIgnoreCase)
            || normalizedPath.Contains("/credentials/", StringComparison.OrdinalIgnoreCase)
            || new[] { "secret", "credential", "password", "token", "private", "wallet", "id_rsa", "id_ed25519" }
                .Any(word => name.Contains(word, StringComparison.OrdinalIgnoreCase));
        var requireApproval = _approvalMode switch
        {
            "full" => false,
            "approve" => sensitive || changesData,
            _ => true
        };
        if (!requireApproval)
        {
            SecurityAuditLog.Write("local.file_approval", "policy_allowed");
            return;
        }

        var verb = sensitive ? "O nome deste arquivo indica que ele pode conter dados sensíveis.\n\n" : string.Empty;
        var answer = MessageBox.Show(this,
            $"Permitir que Vyn {action}?\n\n{verb}O arquivo permanece neste computador. Esse conteúdo só poderá ir ao modelo remoto se você revisar e confirmar o trecho na conversa.",
            "Acesso a arquivo local",
            MessageBoxButton.YesNo,
            sensitive ? MessageBoxImage.Warning : MessageBoxImage.Question,
            MessageBoxResult.No);
        SecurityAuditLog.Write("local.file_approval", answer == MessageBoxResult.Yes ? "approved" : "denied");
        if (answer != MessageBoxResult.Yes) throw new InvalidOperationException("Acesso local cancelado.");
    }

    private static bool IsReadableTextExtension(string extension) =>
        new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            ".txt", ".md", ".markdown", ".csv", ".json", ".xml", ".html", ".css", ".js", ".mjs", ".ts", ".tsx", ".jsx",
            ".py", ".cs", ".java", ".go", ".rs", ".yaml", ".yml", ".toml", ".sql", ".log", ".sh", ".ps1", ".ini"
        }.Contains(extension);

    private static string GetLocalMediaType(string extension) => extension switch
    {
        ".txt" or ".md" or ".markdown" or ".csv" or ".json" or ".xml" or ".html" or ".css" or ".js" or ".mjs" or ".ts" or ".tsx" or ".jsx" or ".py" or ".cs" or ".java" or ".go" or ".rs" or ".yaml" or ".yml" or ".toml" or ".sql" or ".log" or ".sh" or ".ps1" or ".ini" => "text/plain",
        ".zip" => "application/zip",
        ".png" => "image/png",
        ".jpg" or ".jpeg" => "image/jpeg",
        ".gif" => "image/gif",
        ".pdf" => "application/pdf",
        _ => "application/octet-stream"
    };

    private static bool HasReparsePointBetween(string root, string path)
    {
        var normalizedRoot = Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar);
        var current = Path.GetFullPath(path);
        while (current.Length > normalizedRoot.Length)
        {
            if ((File.GetAttributes(current) & FileAttributes.ReparsePoint) != 0) return true;
            var parent = Path.GetDirectoryName(current);
            if (parent is null) break;
            current = parent;
        }
        return false;
    }

    private static string GetStringProperty(JsonElement element, string propertyName) =>
        element.TryGetProperty(propertyName, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString() ?? string.Empty
            : string.Empty;

    private void PostWorkspaceMessage(object payload)
    {
        try
        {
            WorkspaceBrowser.CoreWebView2?.PostWebMessageAsJson(JsonSerializer.Serialize(payload));
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException)
        {
            Debug.WriteLine($"AIvyn project message failed: {exception.GetType().Name}");
        }
    }

    private static string GetRequestId(JsonElement request) =>
        request.TryGetProperty("requestId", out var requestId) && requestId.ValueKind == JsonValueKind.String
            ? requestId.GetString() ?? string.Empty
            : string.Empty;

    private async void BrowserPanel_CloseRequested(object sender, RoutedEventArgs e) =>
        await SetBrowserPanelOpenAsync(false, restoreFocus: true);

    private async void BrowserPanelScrim_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        e.Handled = true;
        await SetBrowserPanelOpenAsync(false, restoreFocus: true);
    }

    private void WorkspaceView_SizeChanged(object sender, SizeChangedEventArgs e)
    {
        if (!_sidebarManuallyChanged)
        {
            var collapseSidebar = WorkspaceView.ActualWidth < 540;
            if (_sidebarCollapsed != collapseSidebar)
            {
                ApplySidebarCollapsedState(collapseSidebar, syncWebView: true);
            }
        }
        if (_browserPanelOpen)
        {
            ConfigureBrowserPanelLayout();
            if (BrowserPanel.RenderTransform is TranslateTransform transform) transform.X = 0;
        }
    }

    private void MainWindow_SizeChanged(object sender, SizeChangedEventArgs e)
    {
        if (!_browserPanelOpen) return;
        ConfigureBrowserPanelLayout();
        if (BrowserPanel.RenderTransform is TranslateTransform transform) transform.X = 0;
    }

    private Task SetBrowserPanelOpenAsync(bool open, bool restoreFocus = false)
    {
        if (!Dispatcher.CheckAccess())
        {
            return Dispatcher.InvokeAsync(() => SetBrowserPanelOpenAsync(open, restoreFocus)).Task.Unwrap();
        }

        if (WorkspaceView.Visibility != Visibility.Visible)
        {
            return Task.CompletedTask;
        }

        _browserPanelRequestedOpen = open;
        _browserPanelRestoreFocusRequested |= restoreFocus;
        if (_browserPanelTransitionTask is null || _browserPanelTransitionTask.IsCompleted)
        {
            _browserPanelTransitionTask = RunBrowserPanelTransitionsAsync();
        }
        return _browserPanelTransitionTask;
    }

    private async Task RunBrowserPanelTransitionsAsync()
    {
        try
        {
            while (_browserPanelOpen != _browserPanelRequestedOpen)
            {
                if (_browserPanelRequestedOpen)
                {
                    _browserPanelOpen = true;
                    ConfigureBrowserPanelLayout();
                    BrowserPanel.Visibility = Visibility.Visible;
                    BrowserPanel.UpdateLayout();
                    if (_browserPanelInitializationTask is null || _browserPanelInitializationTask.IsCompleted)
                    {
                        _browserPanelInitializationTask = InitializeBrowserPanelInBackgroundAsync();
                    }

                    var width = Math.Max(120, BrowserPanel.ActualWidth);
                    var transform = new TranslateTransform(width, 0);
                    BrowserPanel.RenderTransform = transform;
                    if (SystemParameters.ClientAreaAnimation)
                    {
                        transform.BeginAnimation(
                            TranslateTransform.XProperty,
                            new DoubleAnimation(width, 0, TimeSpan.FromMilliseconds(190))
                            {
                                EasingFunction = new CubicEase { EasingMode = EasingMode.EaseOut }
                            });
                        await Task.Delay(210);
                        transform.BeginAnimation(TranslateTransform.XProperty, null);
                    }
                    transform.X = 0;
                    if (_browserPanelRequestedOpen)
                    {
                        await SyncBrowserPanelButtonStateAsync(true);
                    }
                    continue;
                }

                if (!_browserPanelOpen)
                {
                    var restoreFocus = _browserPanelRestoreFocusRequested;
                    _browserPanelRestoreFocusRequested = false;
                    await SyncBrowserPanelButtonStateAsync(false, restoreFocus);
                    continue;
                }

                _browserPanelOpen = false;
                var shouldRestoreFocus = _browserPanelRestoreFocusRequested;
                _browserPanelRestoreFocusRequested = false;
                var closingTransform = BrowserPanel.RenderTransform as TranslateTransform ?? new TranslateTransform();
                BrowserPanel.RenderTransform = closingTransform;
                var closeWidth = Math.Max(120, BrowserPanel.ActualWidth);
                if (SystemParameters.ClientAreaAnimation)
                {
                    var from = closingTransform.X;
                    closingTransform.BeginAnimation(
                        TranslateTransform.XProperty,
                        new DoubleAnimation(from, closeWidth, TimeSpan.FromMilliseconds(160))
                        {
                            EasingFunction = new CubicEase { EasingMode = EasingMode.EaseIn }
                        });
                    await Task.Delay(180);
                    closingTransform.BeginAnimation(TranslateTransform.XProperty, null);
                    closingTransform.X = closeWidth;
                }
                FinishClosingBrowserPanel();
                await SyncBrowserPanelButtonStateAsync(false, shouldRestoreFocus);
            }
        }
        catch (Exception exception)
        {
            Debug.WriteLine($"AIvyn browser panel transition failed: {exception.GetType().Name}");
            _browserPanelRequestedOpen = false;
            if (_browserPanelOpen) FinishClosingBrowserPanel();
            _browserPanelOpen = false;
            await SyncBrowserPanelButtonStateAsync(false, showError: true);
        }
        finally
        {
            _browserPanelTransitionTask = null;
            if (_browserPanelOpen != _browserPanelRequestedOpen)
            {
                _browserPanelTransitionTask = RunBrowserPanelTransitionsAsync();
            }
        }
    }

    private async Task InitializeBrowserPanelInBackgroundAsync()
    {
        try
        {
            await BrowserPanel.InitializeAsync();
            if (_browserPanelOpen && _browserPanelRequestedOpen)
            {
                await Dispatcher.InvokeAsync(new Action(BrowserPanel.FocusAddress));
            }
        }
        catch (Exception exception)
        {
            Debug.WriteLine($"AIvyn browser initialization failed: {exception.GetType().Name}");
            if (!_browserPanelOpen && !_browserPanelRequestedOpen) return;

            _browserPanelRequestedOpen = false;
            await SyncBrowserPanelButtonStateAsync(false, showError: true);
            if (_browserPanelTransitionTask is null || _browserPanelTransitionTask.IsCompleted)
            {
                _browserPanelTransitionTask = RunBrowserPanelTransitionsAsync();
            }
        }
        finally
        {
            _browserPanelInitializationTask = null;
        }
    }

    private async Task SyncBrowserPanelButtonStateAsync(bool open, bool restoreFocus = false, bool showError = false)
    {
        if (WorkspaceBrowser.CoreWebView2 is not { } core) return;

        var script = $"window.aivynWindows?.setBrowserPanelOpen?.({open.ToString().ToLowerInvariant()}, {{restoreFocus:{restoreFocus.ToString().ToLowerInvariant()}}});";
        if (showError)
        {
            script += "window.aivynWindows?.showToast?.('Não foi possível abrir o navegador agora. Tente novamente.');";
        }

        try
        {
            await core.ExecuteScriptAsync(script);
        }
        catch (Exception exception)
        {
            Debug.WriteLine($"AIvyn browser button state sync failed: {exception.GetType().Name}");
        }
    }

    private void ConfigureBrowserPanelLayout()
    {
        var compact = ActualWidth < SideBySideChatMinimumWidth + SideBySideBrowserMinimumWidth;
        if (compact)
        {
            WorkspaceMainColumn.MinWidth = 0;
            BrowserPanelColumn.MinWidth = 0;
            WorkspaceMainColumn.Width = new GridLength(1, GridUnitType.Star);
            BrowserPanelColumn.Width = new GridLength(0);
            Grid.SetColumn(BrowserPanel, 0);
            Grid.SetColumnSpan(BrowserPanel, 2);
            BrowserPanel.Width = double.NaN;
            BrowserPanel.HorizontalAlignment = HorizontalAlignment.Stretch;
            BrowserPanelScrim.Visibility = Visibility.Collapsed;
            WorkspaceBrowser.Visibility = _browserPanelOpen ? Visibility.Collapsed : Visibility.Visible;
        }
        else
        {
            WorkspaceMainColumn.MinWidth = SideBySideChatMinimumWidth;
            BrowserPanelColumn.MinWidth = SideBySideBrowserMinimumWidth;
            WorkspaceMainColumn.Width = new GridLength(1.15, GridUnitType.Star);
            BrowserPanelColumn.Width = new GridLength(0.85, GridUnitType.Star);
            Grid.SetColumn(BrowserPanel, 1);
            Grid.SetColumnSpan(BrowserPanel, 1);
            BrowserPanel.Width = double.NaN;
            BrowserPanel.HorizontalAlignment = HorizontalAlignment.Stretch;
            BrowserPanelScrim.Visibility = Visibility.Collapsed;
            WorkspaceBrowser.Visibility = Visibility.Visible;
        }
        BrowserPanel.SetCompactMode(compact);
    }

    private void FinishClosingBrowserPanel()
    {
        _browserPanelOpen = false;
        BrowserPanel.Visibility = Visibility.Collapsed;
        BrowserPanel.RenderTransform = null;
        BrowserPanel.Width = double.NaN;
        BrowserPanel.HorizontalAlignment = HorizontalAlignment.Stretch;
        BrowserPanel.SetCompactMode(false);
        WorkspaceBrowser.Visibility = Visibility.Visible;
        WorkspaceMainColumn.MinWidth = 0;
        BrowserPanelColumn.MinWidth = 0;
        Grid.SetColumn(BrowserPanel, 1);
        Grid.SetColumnSpan(BrowserPanel, 1);
        BrowserPanelColumn.Width = new GridLength(0);
        WorkspaceMainColumn.Width = new GridLength(1, GridUnitType.Star);
        BrowserPanelScrim.Visibility = Visibility.Collapsed;
    }

    private void WorkspaceBrowser_ProcessFailed(object? sender, CoreWebView2ProcessFailedEventArgs e)
    {
        ShowWorkspaceError("A área do AIvyn foi interrompida. Tente carregá-la novamente.");
    }

    private void WorkspaceBrowser_WebResourceResponseReceived(object? sender, CoreWebView2WebResourceResponseReceivedEventArgs e)
    {
        if (!e.Request.Method.Equals("POST", StringComparison.OrdinalIgnoreCase)
            || !Uri.TryCreate(e.Request.Uri, UriKind.Absolute, out var uri)
            || uri.AbsolutePath != "/api/auth/logout"
            || e.Response.StatusCode is < 200 or >= 300)
        {
            return;
        }

        SecurityAuditLog.Write("auth.web_logout", "server_confirmed");
        Dispatcher.BeginInvoke(() => SignOutButton_Click(this, new RoutedEventArgs()));
    }

    private async void RetryWorkspaceButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy || _activeSession is not { } session) return;

        SecurityAuditLog.Write("auth.workspace_retry", "attempt");
        _busy = true;
        SetBusy(true);
        try
        {
            var result = await _authClient.ValidateSessionAsync(session.SessionToken);
            if (_activeSession?.SessionToken != session.SessionToken) return;
            if (result.Account is null)
            {
                if (IsExpiredSessionError(result.Error))
                {
                    SecurityAuditLog.Write("auth.workspace_retry", "expired_or_invalid");
                    _sessionStore.Clear();
                    ClearWebViewAccountCookie();
                    _activeSession = null;
                    ShowLogin("Sua sessão terminou. Entre novamente.", isError: true);
                    return;
                }

                _pendingSessionValidation = session;
                SecurityAuditLog.Write("auth.workspace_retry", "unavailable");
                ShowSessionRecovery(result.Error ?? "Não foi possível confirmar sua conta agora.");
                return;
            }

            _pendingSessionValidation = null;
            SecurityAuditLog.Write("auth.workspace_retry", "validated");
            await OpenWorkspaceAsync(session with { Account = result.Account });
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception or CryptographicException)
        {
            SecurityAuditLog.Write("auth.workspace_retry", "failed");
            _pendingSessionValidation = session;
            ShowSessionRecovery("Não foi possível confirmar sua conta agora. Tente novamente.");
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private void ClearWebViewAccountCookie()
    {
        var core = WorkspaceBrowser.CoreWebView2;
        if (core is null) return;

        try
        {
            var apiUri = AivynAuthClient.ApiBaseUri;
            core.CookieManager.DeleteCookies(AivynAuthClient.AccountSessionCookieName, apiUri.AbsoluteUri);
        }
        catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException)
        {
            Debug.WriteLine($"AIvyn WebView session cookie cleanup failed: {exception.GetType().Name}");
        }
    }

    private static bool IsSameOrigin(string candidate, Uri expected)
    {
        return Uri.TryCreate(candidate, UriKind.Absolute, out var uri)
            && uri.Scheme == expected.Scheme
            && string.Equals(uri.Authority, expected.Authority, StringComparison.OrdinalIgnoreCase);
    }

    private void ShowWorkspaceError(string message)
    {
        WorkspaceView.Visibility = Visibility.Visible;
        WorkspaceBrowser.Visibility = Visibility.Collapsed;
        WorkspaceStatusPanel.Visibility = Visibility.Visible;
        WorkspaceStatusTitle.Text = "Não foi possível abrir o AIvyn.";
        WorkspaceStatusText.Text = "Sua sessão foi confirmada. Você pode tentar carregar a área novamente.";
        WorkspaceErrorText.Text = message;
        WorkspaceErrorPanel.Visibility = Visibility.Visible;
        RetrySavedSessionButton.Visibility = Visibility.Collapsed;
        RetryWorkspaceButton.Visibility = Visibility.Visible;
        SignOutButton.Visibility = Visibility.Visible;
        SetWorkspaceCommandsEnabled(false);
    }

    private void UpdateWorkspaceNavigationState()
    {
        var core = WorkspaceBrowser.CoreWebView2;
        var ready = core is not null
            && _activeSession is not null
            && WorkspaceBrowser.Visibility == Visibility.Visible
            && WorkspaceView.Visibility == Visibility.Visible;

        SidebarToggleButton.IsEnabled = ready;
        BackButton.IsEnabled = ready && core!.CanGoBack;
        ForwardButton.IsEnabled = ready && core!.CanGoForward;
        NewChatMenuItem.IsEnabled = ready;
        SignOutMenuItem.IsEnabled = _activeSession is not null;
    }

    private void SetWorkspaceCommandsEnabled(bool enabled)
    {
        SidebarToggleButton.IsEnabled = enabled;
        BackButton.IsEnabled = enabled && WorkspaceBrowser.CoreWebView2?.CanGoBack == true;
        ForwardButton.IsEnabled = enabled && WorkspaceBrowser.CoreWebView2?.CanGoForward == true;
        NewChatMenuItem.IsEnabled = enabled;
        SignOutMenuItem.IsEnabled = enabled || _activeSession is not null;
    }

    private void SetBusy(bool busy)
    {
        BrowserContinueButton.IsEnabled = !busy;
        RetryBrowserButton.IsEnabled = !busy;
        CopyBrowserLinkButton.IsEnabled = !busy;
        RetrySavedSessionButton.IsEnabled = !busy;
        RetryWorkspaceButton.IsEnabled = !busy;
        SignOutButton.IsEnabled = !busy;
    }

    private void ShowStatus(string message, bool isError = false)
    {
        StatusText.Text = message;
        StatusText.Foreground = (Brush)FindResource(isError ? "OxideBrush" : "MutedBoneBrush");
        StatusPanel.BorderBrush = isError
            ? (Brush)FindResource("OxideBrush")
            : new SolidColorBrush(Color.FromArgb(0x4D, 0xF1, 0xE4, 0xCF));
        StatusPanel.Visibility = Visibility.Visible;
    }

    private void HideStatus() => StatusPanel.Visibility = Visibility.Collapsed;

    private static bool IsExpiredSessionError(string? message)
    {
        if (string.IsNullOrWhiteSpace(message)) return false;
        return message.Contains("expir", StringComparison.OrdinalIgnoreCase)
            || message.Contains("sessão inválida", StringComparison.OrdinalIgnoreCase)
            || message.Contains("sessão não é válida", StringComparison.OrdinalIgnoreCase);
    }

    protected override void OnClosed(EventArgs e)
    {
        SecurityAuditLog.Write("app.window", "closed");
        _browserAuth.Dispose();
        _authClient.Dispose();
        base.OnClosed(e);
    }
}

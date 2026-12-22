using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text.Json;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using Microsoft.Web.WebView2.Core;
using Aivyn.Windows.Models;
using Aivyn.Windows.Services;

namespace Aivyn.Windows;

public partial class MainWindow : Window
{
    private static readonly object WebViewEnvironmentSync = new();
    private static Task<CoreWebView2Environment>? SharedWebViewEnvironmentTask;
    private static bool SignOutBroadcastInProgress;
    private readonly AivynAuthClient _authClient = new();
    private readonly BrowserAuthBridge _browserAuth = new();
    private readonly TurnstileBridge _turnstile = new();
    private readonly WindowsSessionStore _sessionStore = new();
    private AuthSession? _pendingSessionValidation;
    private AuthSession? _activeSession;
    private bool _webViewEventsConfigured;
    private string _normalizedEmail = string.Empty;
    private bool _busy;
    private bool _sidebarCollapsed;
    private bool _sidebarManuallyChanged;
    private bool _browserPanelOpen;
    private readonly SemaphoreSlim _browserPanelTransitionGate = new(1, 1);
    private int _browserPanelTransitionId;

    public MainWindow()
    {
        InitializeComponent();
        BrowserPanel.RevealRequested += BrowserPanel_RevealRequested;
        BrowserPanel.ChatTabRequested += BrowserPanel_ChatTabRequested;
        WorkspaceView.SizeChanged += WorkspaceView_SizeChanged;
        SetWorkspaceCommandsEnabled(false);
    }

    public IBrowserWorkspaceController BrowserController => BrowserPanel;

    private async void Window_Loaded(object sender, RoutedEventArgs e)
    {
        var savedSession = _sessionStore.Load();
        if (savedSession is null) return;

        _pendingSessionValidation = savedSession;
        await ValidateSavedSessionAsync(savedSession);
    }

    private void TopBar_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        if (e.ChangedButton == MouseButton.Left)
        {
            if (e.ClickCount == 2) ToggleMaximize();
            else DragMove();
        }
    }

    private void ToggleMaximize() =>
        WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized;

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
        MessageBox.Show(this, $"AIvyn for Windows\nVersão {version}", "Sobre o AIvyn", MessageBoxButton.OK, MessageBoxImage.Information);
    }

    private void BeginButton_Click(object sender, RoutedEventArgs e)
    {
        ShowLogin();
        EmailBox.Focus();
    }

    private void EmailBox_TextChanged(object sender, System.Windows.Controls.TextChangedEventArgs e)
    {
        UpdateEmailPlaceholder();
    }

    private void EmailBox_FocusChanged(object sender, KeyboardFocusChangedEventArgs e) => UpdateEmailPlaceholder();

    private void UpdateEmailPlaceholder()
    {
        EmailPlaceholder.Visibility = string.IsNullOrEmpty(EmailBox.Text) && !EmailBox.IsKeyboardFocused
            ? Visibility.Visible
            : Visibility.Collapsed;
    }

    private async void ItsaivynButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        _busy = true;
        SetBusy(true);
        HideStatus();
        ShowStatus("Abrindo sua conta no navegador…");
        try
        {
            _browserAuth.Start();
            var result = await _browserAuth.WaitForCodeAsync(TimeSpan.FromMinutes(5));
            if (result is null)
            {
                ShowStatus("A entrada não foi concluída no navegador. Tente novamente.", isError: true);
                return;
            }

            ShowStatus("Confirmando sua conta…");
            var exchange = await _authClient.ExchangeDesktopCodeAsync(result.Code, result.ReturnUri, result.State);
            if (exchange.Session is null)
            {
                ShowStatus(exchange.Error ?? "Não foi possível confirmar sua entrada. Tente novamente.", isError: true);
                return;
            }

            await CompleteLoginAsync(exchange.Session);
        }
        catch (Exception exception) when (exception is InvalidOperationException or Win32Exception or IOException)
        {
            ShowStatus("Não foi possível abrir a entrada agora. Tente novamente.", isError: true);
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private void EmailContinueButton_Click(object sender, RoutedEventArgs e)
    {
        HideStatus();
        if (!AivynAuthClient.TryNormalizeEmail(EmailBox.Text, out _normalizedEmail))
        {
            ShowStatus("Informe um endereço de e-mail válido.", isError: true);
            EmailBox.Focus();
            return;
        }

        PendingEmailText.Text = _normalizedEmail;
        EmailStage.Visibility = Visibility.Collapsed;
        PasswordStage.Visibility = Visibility.Visible;
        CaptchaStage.Visibility = Visibility.Collapsed;
        PasswordBox.Focus();
    }

    private async void PasswordLoginButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        HideStatus();
        if (string.IsNullOrWhiteSpace(PasswordBox.Password))
        {
            ShowStatus("Digite sua senha.", isError: true);
            PasswordBox.Focus();
            return;
        }

        if (AivynAuthClient.LocalDevelopmentTurnstileBypassEnabled)
        {
            await AuthenticatePasswordAsync("local-development-only");
            return;
        }

        PasswordStage.Visibility = Visibility.Collapsed;
        CaptchaStage.Visibility = Visibility.Visible;
        CaptchaVerifyButton.Focus();
    }

    private async Task AuthenticatePasswordAsync(string captchaToken)
    {
        if (_busy) return;
        _busy = true;
        SetBusy(true);
        ShowStatus("Confirmando sua conta…");
        try
        {
            var result = await _authClient.LoginAsync(_normalizedEmail, PasswordBox.Password, captchaToken);
            if (result.Session is null)
            {
                ShowStatus(result.Error ?? "Não foi possível entrar. Tente novamente.", isError: true);
                return;
            }

            await CompleteLoginAsync(result.Session);
        }
        catch (Exception exception) when (exception is InvalidOperationException or IOException or CryptographicException)
        {
            ShowStatus("Não foi possível concluir a entrada. Tente novamente.", isError: true);
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private async void CaptchaVerifyButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        var siteKey = AivynAuthClient.TurnstileSiteKey;
        if (string.IsNullOrWhiteSpace(siteKey))
        {
            ShowStatus("A verificação não está disponível agora. Tente entrar com itsaivyn.", isError: true);
            return;
        }

        string? captchaToken = null;
        _busy = true;
        SetBusy(true);
        ShowStatus("Abrindo a verificação…");
        try
        {
            _turnstile.Start(siteKey);
            captchaToken = await _turnstile.WaitForTokenAsync(TimeSpan.FromMinutes(5));
            if (string.IsNullOrWhiteSpace(captchaToken))
            {
                ShowStatus("A verificação não foi concluída. Tente novamente.", isError: true);
                return;
            }
        }
        catch (Exception exception) when (exception is InvalidOperationException or Win32Exception or IOException)
        {
            ShowStatus("Não foi possível abrir a verificação. Tente novamente.", isError: true);
            return;
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }

        await AuthenticatePasswordAsync(captchaToken);
    }

    private void BackToEmailButton_Click(object sender, RoutedEventArgs e)
    {
        CaptchaStage.Visibility = Visibility.Collapsed;
        PasswordStage.Visibility = Visibility.Collapsed;
        EmailStage.Visibility = Visibility.Visible;
        HideStatus();
        PasswordBox.Clear();
        EmailBox.Focus();
    }

    private void BackToPasswordButton_Click(object sender, RoutedEventArgs e)
    {
        CaptchaStage.Visibility = Visibility.Collapsed;
        PasswordStage.Visibility = Visibility.Visible;
        HideStatus();
        PasswordBox.Focus();
    }

    private void PrivacyLink_Click(object sender, RoutedEventArgs e)
    {
        var privacyUrl = Environment.GetEnvironmentVariable("AIVYN_PRIVACY_URL")?.Trim();
        if (string.IsNullOrWhiteSpace(privacyUrl))
        {
#if DEBUG
            privacyUrl = "http://127.0.0.1:4178/privacy/";
#else
            privacyUrl = "https://itsaivyn.com/privacy/";
#endif
        }
        try
        {
            Process.Start(new ProcessStartInfo(privacyUrl) { UseShellExecute = true });
        }
        catch (Exception exception) when (exception is InvalidOperationException or Win32Exception)
        {
            ShowStatus("Não foi possível abrir a política de privacidade.", isError: true);
        }
    }

    private async void RetrySavedSessionButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        var savedSession = _pendingSessionValidation ?? _sessionStore.Load();
        if (savedSession is null)
        {
            ShowLogin("Não encontramos uma sessão salva. Entre novamente.", isError: true);
            return;
        }

        await ValidateSavedSessionAsync(savedSession);
    }

    private void SignOutButton_Click(object sender, RoutedEventArgs e)
    {
        if (SignOutBroadcastInProgress) return;
        SignOutBroadcastInProgress = true;
        try
        {
            foreach (var window in Application.Current.Windows.OfType<MainWindow>().ToArray())
            {
                window._sessionStore.Clear();
                window.ClearWebViewAccountCookie();
                window._pendingSessionValidation = null;
                window._activeSession = null;
                window.PasswordBox.Clear();
                window.EmailBox.Clear();
                window.ShowStart();
            }
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception)
        {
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
        ShowSessionChecking();
        try
        {
            var result = await _authClient.ValidateSessionAsync(savedSession.SessionToken);
            if (_pendingSessionValidation?.SessionToken != savedSession.SessionToken) return;
            if (result.Account is not null)
            {
                _pendingSessionValidation = null;
                await OpenWorkspaceAsync(savedSession with { Account = result.Account });
                return;
            }

            if (IsExpiredSessionError(result.Error))
            {
                _sessionStore.Clear();
                ClearWebViewAccountCookie();
                _pendingSessionValidation = null;
                _activeSession = null;
                ShowLogin("Sua sessão terminou. Entre novamente.", isError: true);
                return;
            }

            ShowSessionRecovery(result.Error ?? "Não foi possível confirmar sua conta agora.");
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception or CryptographicException)
        {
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
        PasswordBox.Clear();
        try
        {
            _sessionStore.Save(session);
            _pendingSessionValidation = null;
            await OpenWorkspaceAsync(session);
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception or CryptographicException)
        {
            _pendingSessionValidation = null;
            ShowLogin("Sua conta foi confirmada, mas não conseguimos proteger a sessão neste app. Tente novamente.", isError: true);
        }
    }

    private void ShowStart()
    {
        FinishClosingBrowserPanel();
        StartView.Visibility = Visibility.Visible;
        LoginView.Visibility = Visibility.Collapsed;
        WorkspaceView.Visibility = Visibility.Collapsed;
        WorkspaceBrowser.Visibility = Visibility.Collapsed;
        HideStatus();
        WorkspaceStatusPanel.Visibility = Visibility.Collapsed;
        WorkspaceErrorPanel.Visibility = Visibility.Collapsed;
        RetrySavedSessionButton.Visibility = Visibility.Collapsed;
        RetryWorkspaceButton.Visibility = Visibility.Collapsed;
        SignOutButton.Visibility = Visibility.Collapsed;
        SetWorkspaceCommandsEnabled(false);
    }

    private void ShowLogin(string? message = null, bool isError = false)
    {
        FinishClosingBrowserPanel();
        StartView.Visibility = Visibility.Collapsed;
        LoginView.Visibility = Visibility.Visible;
        WorkspaceView.Visibility = Visibility.Collapsed;
        WorkspaceBrowser.Visibility = Visibility.Collapsed;
        WorkspaceStatusPanel.Visibility = Visibility.Collapsed;
        EmailStage.Visibility = Visibility.Visible;
        PasswordStage.Visibility = Visibility.Collapsed;
        CaptchaStage.Visibility = Visibility.Collapsed;
        PasswordBox.Clear();
        UpdateEmailPlaceholder();
        if (string.IsNullOrWhiteSpace(message)) HideStatus();
        else ShowStatus(message, isError);
        SetWorkspaceCommandsEnabled(false);
    }

    private void ShowSessionChecking()
    {
        StartView.Visibility = Visibility.Collapsed;
        LoginView.Visibility = Visibility.Collapsed;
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
        StartView.Visibility = Visibility.Collapsed;
        LoginView.Visibility = Visibility.Collapsed;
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
        _activeSession = session;
        StartView.Visibility = Visibility.Collapsed;
        LoginView.Visibility = Visibility.Collapsed;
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
                var environment = await GetSharedWebViewEnvironmentAsync();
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
                _webViewEventsConfigured = true;
            }

            core.Settings.AreDevToolsEnabled = false;
            core.Settings.IsStatusBarEnabled = false;
            core.Settings.IsZoomControlEnabled = false;
            core.Settings.IsWebMessageEnabled = true;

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
                Query = string.Empty,
                Fragment = "home"
            };
            WorkspaceBrowser.Visibility = Visibility.Visible;
            core.Navigate(appUri.Uri.AbsoluteUri);
            SetWorkspaceCommandsEnabled(false);
        }
        catch (Exception exception)
        {
            Debug.WriteLine($"AIvyn workspace initialization failed: {exception.GetType().Name}");
            ShowWorkspaceError("O AIvyn não abriu. Verifique se o Microsoft Edge WebView2 está disponível e tente novamente.");
        }
    }

    private void WorkspaceBrowser_NavigationStarting(object? sender, CoreWebView2NavigationStartingEventArgs e)
    {
        if (!IsSameOrigin(e.Uri, BrowserAuthBridge.ApplicationUri)) e.Cancel = true;
    }

    private void WorkspaceBrowser_NewWindowRequested(object? sender, CoreWebView2NewWindowRequestedEventArgs e)
    {
        e.Handled = true;
        if (IsSameOrigin(e.Uri, BrowserAuthBridge.ApplicationUri))
        {
            WorkspaceBrowser.CoreWebView2?.Navigate(e.Uri);
            return;
        }

        if (Uri.TryCreate(e.Uri, UriKind.Absolute, out var uri) && uri.Scheme == Uri.UriSchemeHttps)
        {
            try
            {
                Process.Start(new ProcessStartInfo(uri.AbsoluteUri) { UseShellExecute = true });
            }
            catch (Exception exception) when (exception is InvalidOperationException or Win32Exception)
            {
                ShowWorkspaceError("Não foi possível abrir esse link.");
            }
        }
    }

    private async void WorkspaceBrowser_NavigationCompleted(object? sender, CoreWebView2NavigationCompletedEventArgs e)
    {
        if (e.IsSuccess)
        {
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
                }
            }
            catch (Exception exception) when (exception is InvalidOperationException or System.Runtime.InteropServices.COMException)
            {
                Debug.WriteLine($"AIvyn Windows workspace enhancement failed: {exception.GetType().Name}");
            }
            UpdateWorkspaceNavigationState();
            return;
        }

        SetWorkspaceCommandsEnabled(false);
        ShowWorkspaceError("Confira sua conexão e tente novamente.");
    }

    private void WorkspaceBrowser_HistoryChanged(object? sender, object e) => UpdateWorkspaceNavigationState();

    private void WorkspaceBrowser_WebMessageReceived(object? sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        if (!IsSameOrigin(e.Source, BrowserAuthBridge.ApplicationUri)) return;

        try
        {
            using var message = JsonDocument.Parse(e.WebMessageAsJson);
            if (!message.RootElement.TryGetProperty("type", out var typeElement)) return;
            if (typeElement.ValueKind != JsonValueKind.String) return;
            var type = typeElement.GetString();
            if (type == "browser.open") _ = SetBrowserPanelOpenAsync(true);
            else if (type == "browser.close") _ = SetBrowserPanelOpenAsync(false, restoreFocus: true);
        }
        catch (JsonException)
        {
            Debug.WriteLine("AIvyn Windows ignored an invalid workspace message.");
        }
    }

    private void BrowserPanel_RevealRequested(object? sender, EventArgs e) =>
        _ = SetBrowserPanelOpenAsync(true);

    private void BrowserPanel_ChatTabRequested(object? sender, EventArgs e) =>
        _ = SetBrowserPanelOpenAsync(false, restoreFocus: true);

    private void Window_PreviewKeyDown(object sender, KeyEventArgs e)
    {
        if (_browserPanelOpen) BrowserPanel.HandleKeyboardShortcut(e);
    }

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
            var collapseSidebar = WorkspaceView.ActualWidth < 900;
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

    private async Task SetBrowserPanelOpenAsync(bool open, bool restoreFocus = false)
    {
        if (WorkspaceView.Visibility != Visibility.Visible || _activeSession is null) return;
        var transitionId = Interlocked.Increment(ref _browserPanelTransitionId);
        await _browserPanelTransitionGate.WaitAsync();
        try
        {
            if (transitionId != Volatile.Read(ref _browserPanelTransitionId)) return;
            if (open)
            {
                if (_browserPanelOpen) return;
                try
                {
                    await BrowserPanel.InitializeAsync();
                }
                catch (Exception exception) when (exception is InvalidOperationException or IOException or System.Runtime.InteropServices.COMException)
                {
                    Debug.WriteLine($"AIvyn browser initialization failed: {exception.GetType().Name}");
                    if (WorkspaceBrowser.CoreWebView2 is { } workspaceCore)
                    {
                        await workspaceCore.ExecuteScriptAsync("window.aivynWindows?.setBrowserPanelOpen?.(false);");
                    }
                    return;
                }
                if (transitionId != Volatile.Read(ref _browserPanelTransitionId)) return;

                _browserPanelOpen = true;
                ConfigureBrowserPanelLayout();
                BrowserPanel.Visibility = Visibility.Visible;
                BrowserPanel.UpdateLayout();
                var width = Math.Max(120, BrowserPanel.ActualWidth);
                var transform = new TranslateTransform(width, 0);
                BrowserPanel.RenderTransform = transform;
                if (SystemParameters.ClientAreaAnimation)
                {
                    var animation = new DoubleAnimation(width, 0, TimeSpan.FromMilliseconds(190))
                    {
                        EasingFunction = new CubicEase { EasingMode = EasingMode.EaseOut }
                    };
                    transform.BeginAnimation(TranslateTransform.XProperty, animation);
                }
                else
                {
                    transform.X = 0;
                }

                if (WorkspaceBrowser.CoreWebView2 is { } core)
                {
                    await core.ExecuteScriptAsync("window.aivynWindows?.setBrowserPanelOpen?.(true);");
                }
                if (transitionId != Volatile.Read(ref _browserPanelTransitionId)) return;
                await Dispatcher.InvokeAsync(new Action(BrowserPanel.FocusAddress));
                return;
            }

            if (!_browserPanelOpen)
            {
                if (restoreFocus && WorkspaceBrowser.CoreWebView2 is { } core)
                {
                    await core.ExecuteScriptAsync("window.aivynWindows?.setBrowserPanelOpen?.(false, {restoreFocus:true});");
                }
                return;
            }

            _browserPanelOpen = false;
            if (restoreFocus && WorkspaceBrowser.CoreWebView2 is { } focusCore)
            {
                await focusCore.ExecuteScriptAsync("window.aivynWindows?.setBrowserPanelOpen?.(false, {restoreFocus:true});");
            }
            if (transitionId != Volatile.Read(ref _browserPanelTransitionId)) return;
            var closingTransform = BrowserPanel.RenderTransform as TranslateTransform ?? new TranslateTransform();
            BrowserPanel.RenderTransform = closingTransform;
            var closeWidth = Math.Max(120, BrowserPanel.ActualWidth);
            if (SystemParameters.ClientAreaAnimation)
            {
                var animation = new DoubleAnimation(closingTransform.X, closeWidth, TimeSpan.FromMilliseconds(160))
                {
                    EasingFunction = new CubicEase { EasingMode = EasingMode.EaseIn }
                };
                animation.Completed += (_, _) =>
                {
                    if (transitionId != Volatile.Read(ref _browserPanelTransitionId) || _browserPanelOpen) return;
                    FinishClosingBrowserPanel();
                };
                closingTransform.BeginAnimation(TranslateTransform.XProperty, animation);
            }
            else
            {
                FinishClosingBrowserPanel();
            }
        }
        finally
        {
            _browserPanelTransitionGate.Release();
        }
    }

    private void ConfigureBrowserPanelLayout()
    {
        var compact = WorkspaceView.ActualWidth < 1040;
        if (compact)
        {
            WorkspaceMainColumn.Width = new GridLength(1, GridUnitType.Star);
            BrowserPanelColumn.Width = new GridLength(0);
            Grid.SetColumn(BrowserPanel, 0);
            Grid.SetColumnSpan(BrowserPanel, 2);
            BrowserPanel.Width = double.NaN;
            BrowserPanel.HorizontalAlignment = HorizontalAlignment.Stretch;
            BrowserPanelScrim.Visibility = Visibility.Collapsed;
        }
        else
        {
            WorkspaceMainColumn.Width = new GridLength(1.08, GridUnitType.Star);
            BrowserPanelColumn.Width = new GridLength(0.92, GridUnitType.Star);
            Grid.SetColumn(BrowserPanel, 1);
            Grid.SetColumnSpan(BrowserPanel, 1);
            BrowserPanel.Width = double.NaN;
            BrowserPanel.HorizontalAlignment = HorizontalAlignment.Stretch;
            BrowserPanelScrim.Visibility = Visibility.Collapsed;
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

        Dispatcher.BeginInvoke(() => SignOutButton_Click(this, new RoutedEventArgs()));
    }

    private async void RetryWorkspaceButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy || _activeSession is not { } session) return;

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
                    _sessionStore.Clear();
                    ClearWebViewAccountCookie();
                    _activeSession = null;
                    ShowLogin("Sua sessão terminou. Entre novamente.", isError: true);
                    return;
                }

                _pendingSessionValidation = session;
                ShowSessionRecovery(result.Error ?? "Não foi possível confirmar sua conta agora.");
                return;
            }

            _pendingSessionValidation = null;
            await OpenWorkspaceAsync(session with { Account = result.Account });
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or Win32Exception or CryptographicException)
        {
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

    private static Task<CoreWebView2Environment> GetSharedWebViewEnvironmentAsync()
    {
        lock (WebViewEnvironmentSync)
        {
            if (SharedWebViewEnvironmentTask is not null) return SharedWebViewEnvironmentTask;

            var dataDirectory = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Aivyn",
                "WebView2");
            Directory.CreateDirectory(dataDirectory);
            SharedWebViewEnvironmentTask = CoreWebView2Environment.CreateAsync(userDataFolder: dataDirectory);
            return SharedWebViewEnvironmentTask;
        }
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
        ItsaivynButton.IsEnabled = !busy;
        EmailContinueButton.IsEnabled = !busy;
        PasswordLoginButton.IsEnabled = !busy;
        CaptchaVerifyButton.IsEnabled = !busy;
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
        _browserAuth.Dispose();
        _turnstile.Dispose();
        _authClient.Dispose();
        base.OnClosed(e);
    }
}

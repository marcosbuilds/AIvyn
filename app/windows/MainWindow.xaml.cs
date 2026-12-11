using System.Diagnostics;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Input;
using System.Windows.Media.Imaging;
using Aivyn.Windows.Services;

namespace Aivyn.Windows;

public partial class MainWindow : Window
{
    private readonly AivynAuthClient _authClient = new();
    private readonly BrowserAuthBridge _browserAuth = new();
    private readonly TurnstileBridge _turnstile = new();
    private readonly WindowsSessionStore _sessionStore = new();
    private string _normalizedEmail = string.Empty;
    private bool _busy;
    private readonly BitmapImage _desktopBackground = new(new Uri("pack://application:,,,/Aivyn.Windows;component/Assets/Backgrounds/aivyn-desktop.png", UriKind.Absolute));
    private readonly BitmapImage _mobileBackground = new(new Uri("pack://application:,,,/Aivyn.Windows;component/Assets/Backgrounds/aivyn-mobile.png", UriKind.Absolute));

    public MainWindow()
    {
        InitializeComponent();
        SurfaceBackground.ImageSource = _desktopBackground;
    }

    private async void Window_Loaded(object sender, RoutedEventArgs e)
    {
        var savedSession = _sessionStore.Load();
        if (savedSession is null) return;

        StartView.Visibility = Visibility.Collapsed;
        LoginView.Visibility = Visibility.Visible;
        ShowStatus("Verificando a sessão salva…");
        var result = await _authClient.ValidateSessionAsync(savedSession.SessionToken);
        if (result.Account is not null)
        {
            ShowStatus($"Olá, {result.Account.DisplayName}. A sessão está protegida neste app.");
            return;
        }

        if (result.Error is "A sessão salva expirou." or "A sessão salva não é válida.")
            _sessionStore.Clear();
        ShowStatus(result.Error ?? "Não foi possível verificar a sessão salva.", isError: true);
    }

    private void Window_SizeChanged(object sender, SizeChangedEventArgs e)
    {
        if (ActualHeight <= 0 || ActualWidth <= 0) return;
        SurfaceBackground.ImageSource = ActualWidth < ActualHeight ? _mobileBackground : _desktopBackground;
    }

    private void TopBar_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        if (e.ChangedButton == MouseButton.Left)
        {
            if (e.ClickCount == 2) ToggleMaximize();
            else DragMove();
        }
    }

    private void MinimizeButton_Click(object sender, RoutedEventArgs e) => WindowState = WindowState.Minimized;

    private void MaximizeButton_Click(object sender, RoutedEventArgs e) => ToggleMaximize();

    private void ToggleMaximize()
    {
        WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized;
        MaximizeButton.Content = WindowState == WindowState.Maximized ? "❐" : "□";
        MaximizeButton.SetValue(AutomationProperties.NameProperty, WindowState == WindowState.Maximized ? "Restaurar" : "Maximizar");
    }

    private void CloseButton_Click(object sender, RoutedEventArgs e) => Close();

    private void BeginButton_Click(object sender, RoutedEventArgs e)
    {
        StartView.Visibility = Visibility.Collapsed;
        LoginView.Visibility = Visibility.Visible;
        EmailBox.Focus();
    }

    private void EmailBox_TextChanged(object sender, System.Windows.Controls.TextChangedEventArgs e)
    {
        EmailPlaceholder.Visibility = string.IsNullOrEmpty(EmailBox.Text) ? Visibility.Visible : Visibility.Collapsed;
    }

    private async void ItsaivynButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        _busy = true;
        SetBusy(true);
        ShowStatus("Abrindo o seletor de contas no navegador…");
        try
        {
            _browserAuth.Start();
            var result = await _browserAuth.WaitForCodeAsync(TimeSpan.FromMinutes(5));
            if (result is null)
            {
                ShowStatus("O navegador não retornou a conta. Você pode tentar novamente.", isError: true);
            }
            else
            {
                ShowStatus("Trocando o retorno por uma sessão protegida…");
                var exchange = await _authClient.ExchangeDesktopCodeAsync(result.Code, result.ReturnUri, result.State);
                if (exchange.Session is null)
                {
                    ShowStatus(exchange.Error ?? "Não foi possível concluir o login.", isError: true);
                }
                else
                {
                    _sessionStore.Save(exchange.Session);
                    ShowStatus($"Olá, {exchange.Session.Account.DisplayName}. A conta está conectada neste app.");
                }
            }
        }
        catch (Exception ex) when (ex is InvalidOperationException or System.ComponentModel.Win32Exception)
        {
            ShowStatus("Não foi possível abrir o navegador agora.", isError: true);
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private void EmailContinueButton_Click(object sender, RoutedEventArgs e)
    {
        if (!AivynAuthClient.TryNormalizeEmail(EmailBox.Text, out _normalizedEmail))
        {
            ShowStatus("Use um endereço @itsaivyn.com válido.", isError: true);
            EmailBox.Focus();
            return;
        }

        PendingEmailText.Text = _normalizedEmail;
        EmailStage.Visibility = Visibility.Collapsed;
        PasswordStage.Visibility = Visibility.Visible;
        CaptchaStage.Visibility = Visibility.Collapsed;
        StatusText.Visibility = Visibility.Collapsed;
        PasswordBox.Focus();
    }

    private void PasswordLoginButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        if (string.IsNullOrWhiteSpace(PasswordBox.Password))
        {
            ShowStatus("Digite sua senha.", isError: true);
            PasswordBox.Focus();
            return;
        }

        PasswordStage.Visibility = Visibility.Collapsed;
        CaptchaStage.Visibility = Visibility.Visible;
        StatusText.Visibility = Visibility.Collapsed;
        CaptchaVerifyButton.Focus();
    }

    private async void CaptchaVerifyButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        var siteKey = AivynAuthClient.TurnstileSiteKey;
        if (string.IsNullOrWhiteSpace(siteKey))
        {
            ShowStatus("A verificação humana ainda não está configurada neste ambiente.", isError: true);
            return;
        }

        _busy = true;
        SetBusy(true);
        ShowStatus("Abrindo a verificação no navegador…");
        try
        {
            _turnstile.Start(siteKey);
            var captchaToken = await _turnstile.WaitForTokenAsync(TimeSpan.FromMinutes(5));
            if (string.IsNullOrWhiteSpace(captchaToken))
            {
                ShowStatus("A verificação não foi concluída. Tente novamente.", isError: true);
                return;
            }

            ShowStatus("Verificando…");
            var result = await _authClient.LoginAsync(_normalizedEmail, PasswordBox.Password, captchaToken);
            if (result.Session is null)
            {
                ShowStatus(result.Error ?? "Não foi possível entrar.", isError: true);
                return;
            }

            _sessionStore.Save(result.Session);
            PasswordBox.Clear();
            CaptchaStage.Visibility = Visibility.Collapsed;
            ShowStatus($"Olá, {result.Session.Account.DisplayName}. A conta está conectada neste app.");
        }
        catch (Exception ex) when (ex is InvalidOperationException or System.ComponentModel.Win32Exception)
        {
            ShowStatus("Não foi possível abrir a verificação no navegador.", isError: true);
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private void BackToEmailButton_Click(object sender, RoutedEventArgs e)
    {
        CaptchaStage.Visibility = Visibility.Collapsed;
        PasswordStage.Visibility = Visibility.Collapsed;
        EmailStage.Visibility = Visibility.Visible;
        StatusText.Visibility = Visibility.Collapsed;
        PasswordBox.Clear();
        EmailBox.Focus();
    }

    private void BackToPasswordButton_Click(object sender, RoutedEventArgs e)
    {
        CaptchaStage.Visibility = Visibility.Collapsed;
        PasswordStage.Visibility = Visibility.Visible;
        StatusText.Visibility = Visibility.Collapsed;
        PasswordBox.Focus();
    }

    private void PrivacyLink_Click(object sender, RoutedEventArgs e)
    {
        try { Process.Start(new ProcessStartInfo("https://itsaivyn.com/privacy") { UseShellExecute = true }); }
        catch (InvalidOperationException) { ShowStatus("Não foi possível abrir a política de privacidade.", isError: true); }
    }

    private void SetBusy(bool busy)
    {
        ItsaivynButton.IsEnabled = !busy;
        EmailContinueButton.IsEnabled = !busy;
        PasswordLoginButton.IsEnabled = !busy;
        CaptchaVerifyButton.IsEnabled = !busy;
    }

    private void ShowStatus(string message, bool isError = false)
    {
        StatusText.Text = message;
        StatusText.Foreground = isError ? System.Windows.Media.Brushes.IndianRed : (System.Windows.Media.Brush)FindResource("MutedBoneBrush");
        StatusText.Visibility = Visibility.Visible;
    }

    protected override void OnClosed(EventArgs e)
    {
        _browserAuth.Dispose();
        _turnstile.Dispose();
        _authClient.Dispose();
        base.OnClosed(e);
    }
}

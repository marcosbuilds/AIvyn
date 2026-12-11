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
    private string _normalizedEmail = string.Empty;
    private bool _busy;
    private readonly BitmapImage _desktopBackground = new(new Uri("pack://application:,,,/Aivyn.Windows;component/Assets/Backgrounds/aivyn-desktop.png", UriKind.Absolute));
    private readonly BitmapImage _mobileBackground = new(new Uri("pack://application:,,,/Aivyn.Windows;component/Assets/Backgrounds/aivyn-mobile.png", UriKind.Absolute));

    public MainWindow()
    {
        InitializeComponent();
        SurfaceBackground.ImageSource = _desktopBackground;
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
                ShowStatus("Retorno recebido. A sessão do app será concluída pelo serviço.");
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

        if (NotRobotCheck.IsChecked != true)
        {
            ShowStatus("Confirme que você não é um robô para continuar.", isError: true);
            return;
        }

        PendingEmailText.Text = _normalizedEmail;
        EmailStage.Visibility = Visibility.Collapsed;
        PasswordStage.Visibility = Visibility.Visible;
        StatusText.Visibility = Visibility.Collapsed;
        PasswordBox.Focus();
    }

    private async void PasswordLoginButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        if (string.IsNullOrWhiteSpace(PasswordBox.Password))
        {
            ShowStatus("Digite sua senha.", isError: true);
            PasswordBox.Focus();
            return;
        }

        _busy = true;
        SetBusy(true);
        ShowStatus("Entrando…");
        try
        {
            var result = await _authClient.LoginAsync(_normalizedEmail, PasswordBox.Password);
            if (result.Session is null)
            {
                ShowStatus(result.Error ?? "Não foi possível entrar.", isError: true);
                return;
            }

            ShowStatus($"Olá, {result.Session.Account.DisplayName}. A conta está conectada neste app.");
        }
        finally
        {
            _busy = false;
            SetBusy(false);
        }
    }

    private void BackToEmailButton_Click(object sender, RoutedEventArgs e)
    {
        PasswordStage.Visibility = Visibility.Collapsed;
        EmailStage.Visibility = Visibility.Visible;
        StatusText.Visibility = Visibility.Collapsed;
        PasswordBox.Clear();
        EmailBox.Focus();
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
        _authClient.Dispose();
        base.OnClosed(e);
    }
}

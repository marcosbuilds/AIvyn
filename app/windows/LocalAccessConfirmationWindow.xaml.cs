using System.Windows;

namespace Aivyn.Windows;

public partial class LocalAccessConfirmationWindow : Window
{
    public LocalAccessConfirmationWindow() => InitializeComponent();

    private void CancelButton_Click(object sender, RoutedEventArgs e) => DialogResult = false;

    private void ConfirmButton_Click(object sender, RoutedEventArgs e) => DialogResult = true;
}

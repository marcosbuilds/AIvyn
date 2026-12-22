using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using Aivyn.Windows.Models;

namespace Aivyn.Windows.Services;

public sealed class BrowserAuthBridge : IDisposable
{
    private const string LocalDevelopmentAppUrl = "http://127.0.0.1:4178/app/";
    private const string ProductionAppUrl = "https://app.itsaivyn.com/app/";
    private TcpListener? _listener;
    private string? _state;
    private Uri? _callbackUri;

    public static Uri ApplicationUri => new(ResolveBrowserUrl(null), UriKind.Absolute);

    public Uri Start(string? browserUrl = null)
    {
        Stop();
        browserUrl = ResolveBrowserUrl(browserUrl);
        _listener = new TcpListener(IPAddress.Loopback, 0);
        _listener.Start();
        var port = ((IPEndPoint)_listener.LocalEndpoint).Port;
        _state = Guid.NewGuid().ToString("N");
        _callbackUri = new Uri($"http://127.0.0.1:{port}/auth/callback/?state={_state}");
        var separator = browserUrl.Contains('?', StringComparison.Ordinal) ? '&' : '?';
        var target = $"{browserUrl}{separator}desktop=1&return_uri={Uri.EscapeDataString(_callbackUri.ToString())}";
        Process.Start(new ProcessStartInfo(target) { UseShellExecute = true });
        return _callbackUri;
    }

    private static string ResolveBrowserUrl(string? browserUrl)
    {
        var configured = Environment.GetEnvironmentVariable("AIVYN_APP_URL")?.Trim();
        var selected = !string.IsNullOrWhiteSpace(browserUrl)
            ? browserUrl.Trim()
            : !string.IsNullOrWhiteSpace(configured)
                ? configured
                : DefaultBrowserUrl;

        if (!Uri.TryCreate(selected, UriKind.Absolute, out var uri)
            || uri.Scheme is not "http" and not "https"
            || !string.IsNullOrEmpty(uri.UserInfo)
            || !string.IsNullOrEmpty(uri.Fragment))
        {
            throw new InvalidOperationException("A URL de entrada do AIvyn não é válida.");
        }

        return uri.ToString();
    }

    private static string DefaultBrowserUrl
    {
        get
        {
#if DEBUG
            return LocalDevelopmentAppUrl;
#else
            return ProductionAppUrl;
#endif
        }
    }

    public async Task<BrowserAuthResult?> WaitForCodeAsync(TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        if (_listener is null || _state is null || _callbackUri is null) return null;
        using var timeoutSource = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeoutSource.CancelAfter(timeout);
        var expectedState = _state;
        var expectedReturnUri = _callbackUri.ToString();

        try
        {
            while (true)
            {
                using var client = await _listener.AcceptTcpClientAsync(timeoutSource.Token);
                using var stream = client.GetStream();
                using var reader = new StreamReader(stream, Encoding.ASCII, leaveOpen: true);
                var firstLine = await reader.ReadLineAsync(timeoutSource.Token);
                if (string.IsNullOrWhiteSpace(firstLine)) continue;
                while (!string.IsNullOrEmpty(await reader.ReadLineAsync(timeoutSource.Token))) { }

                var parts = firstLine.Split(' ', 3, StringSplitOptions.RemoveEmptyEntries);
                if (parts.Length < 2 || !parts[0].Equals("GET", StringComparison.OrdinalIgnoreCase))
                {
                    await WriteResponseAsync(stream, "400 Bad Request", timeoutSource.Token);
                    continue;
                }

                if (!Uri.TryCreate($"http://127.0.0.1{parts[1]}", UriKind.Absolute, out var requestUri)
                    || requestUri.AbsolutePath != "/auth/callback/")
                {
                    await WriteResponseAsync(stream, "400 Bad Request", timeoutSource.Token);
                    continue;
                }

                Dictionary<string, string> values;
                try
                {
                    values = ParseQuery(requestUri.Query);
                }
                catch (UriFormatException)
                {
                    await WriteResponseAsync(stream, "400 Bad Request", timeoutSource.Token);
                    continue;
                }

                if (values.Count != 2
                    || !values.ContainsKey("state")
                    || !values.ContainsKey("code")
                    || !values.TryGetValue("state", out var returnedState)
                    || !FixedTimeEquals(expectedState, returnedState)
                    || !values.TryGetValue("code", out var code)
                    || string.IsNullOrWhiteSpace(code)
                    || code.Length > 256)
                {
                    await WriteResponseAsync(stream, "400 Bad Request", timeoutSource.Token);
                    continue;
                }

                await WriteResponseAsync(stream, "200 OK", timeoutSource.Token);
                return new BrowserAuthResult(code, returnedState, expectedReturnUri);
            }
        }
        catch (OperationCanceledException)
        {
            return null;
        }
        catch (SocketException)
        {
            return null;
        }
        finally
        {
            Stop();
        }
    }

    private static bool FixedTimeEquals(string expected, string actual)
    {
        var expectedBytes = Encoding.UTF8.GetBytes(expected);
        var actualBytes = Encoding.UTF8.GetBytes(actual);
        return CryptographicOperations.FixedTimeEquals(expectedBytes, actualBytes);
    }

    private static Dictionary<string, string> ParseQuery(string query)
    {
        var result = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var item in query.TrimStart('?').Split('&', StringSplitOptions.RemoveEmptyEntries))
        {
            var pair = item.Split('=', 2);
            var key = Uri.UnescapeDataString(pair[0].Replace('+', ' '));
            var value = pair.Length == 2 ? Uri.UnescapeDataString(pair[1].Replace('+', ' ')) : string.Empty;
            if (!result.TryAdd(key, value)) throw new UriFormatException("duplicate callback parameter");
        }
        return result;
    }

    private static async Task WriteResponseAsync(NetworkStream stream, string status, CancellationToken cancellationToken)
    {
        const string body = "<!doctype html><meta charset=utf-8><title>AIvyn</title><p>Você pode voltar ao AIvyn.</p>";
        var bytes = Encoding.UTF8.GetBytes(body);
        var header = $"HTTP/1.1 {status}\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {bytes.Length}\r\nConnection: close\r\n\r\n";
        await stream.WriteAsync(Encoding.ASCII.GetBytes(header), cancellationToken);
        await stream.WriteAsync(bytes, cancellationToken);
    }

    public void Stop()
    {
        _listener?.Stop();
        _listener = null;
        _state = null;
        _callbackUri = null;
    }

    public void Dispose() => Stop();
}

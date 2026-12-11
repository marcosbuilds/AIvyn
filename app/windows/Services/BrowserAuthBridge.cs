using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using Aivyn.Windows.Models;

namespace Aivyn.Windows.Services;

public sealed class BrowserAuthBridge : IDisposable
{
    private TcpListener? _listener;
    private string? _state;

    public Uri Start(string browserUrl = "https://app.itsaivyn.com/app/")
    {
        _listener = new TcpListener(IPAddress.Loopback, 0);
        _listener.Start();
        var port = ((IPEndPoint)_listener.LocalEndpoint).Port;
        _state = Guid.NewGuid().ToString("N");
        var callback = new Uri($"http://127.0.0.1:{port}/auth/callback/?state={_state}");
        var target = $"{browserUrl}?desktop=1&return_uri={Uri.EscapeDataString(callback.ToString())}";
        Process.Start(new ProcessStartInfo(target) { UseShellExecute = true });
        return callback;
    }

    public async Task<BrowserAuthResult?> WaitForCodeAsync(TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        if (_listener is null || _state is null) return null;
        using var timeoutSource = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeoutSource.CancelAfter(timeout);

        try
        {
            using var client = await _listener.AcceptTcpClientAsync(timeoutSource.Token);
            using var stream = client.GetStream();
            using var reader = new StreamReader(stream, Encoding.ASCII, leaveOpen: true);
            var firstLine = await reader.ReadLineAsync(timeoutSource.Token);
            if (string.IsNullOrWhiteSpace(firstLine)) return null;
            while (!string.IsNullOrEmpty(await reader.ReadLineAsync(timeoutSource.Token))) { }

            var parts = firstLine.Split(' ', 3, StringSplitOptions.RemoveEmptyEntries);
            if (parts.Length < 2) return null;
            var requestUri = new Uri($"http://127.0.0.1{parts[1]}");
            var values = ParseQuery(requestUri.Query);
            if (!values.TryGetValue("state", out var returnedState) || returnedState != _state) return null;
            if (!values.TryGetValue("code", out var code) || string.IsNullOrWhiteSpace(code)) return null;

            var response = "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n" +
                           "<!doctype html><meta charset=utf-8><title>AIvyn</title><p>Você pode voltar ao AIvyn.</p>";
            var bytes = Encoding.UTF8.GetBytes(response);
            await stream.WriteAsync(bytes, timeoutSource.Token);
            return new BrowserAuthResult(code, returnedState);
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

    private static Dictionary<string, string> ParseQuery(string query)
    {
        var result = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var item in query.TrimStart('?').Split('&', StringSplitOptions.RemoveEmptyEntries))
        {
            var pair = item.Split('=', 2);
            var key = Uri.UnescapeDataString(pair[0].Replace('+', ' '));
            var value = pair.Length == 2 ? Uri.UnescapeDataString(pair[1].Replace('+', ' ')) : string.Empty;
            result[key] = value;
        }
        return result;
    }

    public void Stop()
    {
        _listener?.Stop();
        _listener = null;
        _state = null;
    }

    public void Dispose() => Stop();
}

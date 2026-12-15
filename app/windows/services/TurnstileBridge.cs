using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;

namespace Aivyn.Windows.Services;

/// <summary>
/// Hosts a short-lived local page containing the real Cloudflare Turnstile widget.
/// The token is posted to the loopback listener and never placed in a URL.
/// </summary>
public sealed class TurnstileBridge : IDisposable
{
    private TcpListener? _listener;
    private string? _challengePath;
    private string? _tokenPath;
    private string? _siteKey;

    public Uri Start(string siteKey)
    {
        if (string.IsNullOrWhiteSpace(siteKey))
            throw new InvalidOperationException("Turnstile site key is not configured.");

        Stop();
        _listener = new TcpListener(IPAddress.Loopback, 0);
        _listener.Start();
        var port = ((IPEndPoint)_listener.LocalEndpoint).Port;
        var nonce = Guid.NewGuid().ToString("N");
        _challengePath = $"/turnstile/{nonce}/";
        _tokenPath = $"{_challengePath}token";
        _siteKey = siteKey.Trim();
        var uri = new Uri($"http://127.0.0.1:{port}{_challengePath}");
        Process.Start(new ProcessStartInfo(uri.ToString()) { UseShellExecute = true });
        return uri;
    }

    public async Task<string?> WaitForTokenAsync(TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        if (_listener is null || _challengePath is null || _tokenPath is null || _siteKey is null) return null;
        using var timeoutSource = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeoutSource.CancelAfter(timeout);

        try
        {
            while (true)
            {
                using var client = await _listener.AcceptTcpClientAsync(timeoutSource.Token);
                using var stream = client.GetStream();
                using var reader = new StreamReader(stream, Encoding.ASCII, leaveOpen: true);
                var request = await ReadRequestAsync(reader, timeoutSource.Token);
                if (request is null) continue;

                if (request.Method.Equals("GET", StringComparison.OrdinalIgnoreCase) && request.Path == _challengePath)
                {
                    await WriteResponseAsync(stream, BuildChallengePage(_challengePath, _siteKey), timeoutSource.Token);
                    continue;
                }

                if (request.Method.Equals("POST", StringComparison.OrdinalIgnoreCase) && request.Path == _tokenPath)
                {
                    var token = ExtractToken(request.Body);
                    if (!string.IsNullOrWhiteSpace(token) && token.Length <= 4096)
                    {
                        await WriteResponseAsync(stream, "<!doctype html><meta charset=utf-8><title>AIvyn</title><p>Verificação recebida. Você pode voltar ao AIvyn.</p>", timeoutSource.Token);
                        return token;
                    }

                    await WriteResponseAsync(stream, "<!doctype html><meta charset=utf-8><title>AIvyn</title><p>A verificação expirou. Tente novamente.</p>", timeoutSource.Token, status: "400 Bad Request");
                }
                else
                {
                    await WriteResponseAsync(stream, "<!doctype html><meta charset=utf-8><title>AIvyn</title><p>Você pode voltar ao AIvyn.</p>", timeoutSource.Token, status: "404 Not Found");
                }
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

    private static async Task<LoopbackRequest?> ReadRequestAsync(StreamReader reader, CancellationToken cancellationToken)
    {
        var firstLine = await reader.ReadLineAsync(cancellationToken);
        if (string.IsNullOrWhiteSpace(firstLine)) return null;
        var parts = firstLine.Split(' ', 3, StringSplitOptions.RemoveEmptyEntries);
        if (parts.Length < 2) return null;

        var headers = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        string? line;
        while (!string.IsNullOrEmpty(line = await reader.ReadLineAsync(cancellationToken)))
        {
            var separator = line.IndexOf(':');
            if (separator > 0) headers[line[..separator].Trim()] = line[(separator + 1)..].Trim();
        }

        var body = string.Empty;
        if (headers.TryGetValue("Content-Length", out var lengthText) && int.TryParse(lengthText, out var length) && length > 0 && length <= 8192)
        {
            var chars = new char[length];
            var offset = 0;
            while (offset < chars.Length)
            {
                var read = await reader.ReadAsync(chars.AsMemory(offset, chars.Length - offset), cancellationToken);
                if (read == 0) break;
                offset += read;
            }
            body = new string(chars, 0, offset);
        }

        var path = new Uri($"http://127.0.0.1{parts[1]}").AbsolutePath;
        return new LoopbackRequest(parts[0], path, body);
    }

    private static string? ExtractToken(string body)
    {
        try
        {
            using var document = JsonDocument.Parse(body);
            return document.RootElement.TryGetProperty("token", out var token) && token.ValueKind == JsonValueKind.String
                ? token.GetString()
                : null;
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private static async Task WriteResponseAsync(NetworkStream stream, string body, CancellationToken cancellationToken, string status = "200 OK")
    {
        var bytes = Encoding.UTF8.GetBytes(body);
        var header = $"HTTP/1.1 {status}\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {bytes.Length}\r\nConnection: close\r\n\r\n";
        await stream.WriteAsync(Encoding.ASCII.GetBytes(header), cancellationToken);
        await stream.WriteAsync(bytes, cancellationToken);
    }

    private static string BuildChallengePage(string challengePath, string siteKey)
    {
        var safeSiteKey = WebUtility.HtmlEncode(siteKey);
        var safeTokenPath = WebUtility.HtmlEncode($"{challengePath}token");
        return $@"<!doctype html>
<html lang=""pt-BR""><head><meta charset=""utf-8""><meta name=""viewport"" content=""width=device-width,initial-scale=1""><title>AIvyn · Verificação</title>
<script src=""https://challenges.cloudflare.com/turnstile/v0/api.js"" async defer></script>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#090909;color:#e6e2d9;font:16px Segoe UI, sans-serif}}main{{width:min(440px,calc(100% - 40px));padding:32px;border:1px solid #2ee6e2d9;border-radius:0 24px 0 24px;background:#141210;text-align:center}}h1{{font-size:24px;font-weight:500}}p{{color:#b9b2a6;line-height:1.5}}.cf-turnstile{{display:flex;justify-content:center;margin:24px 0}}</style></head>
<body><main><h1>Verificação final</h1><p>Confirme que você é uma pessoa para terminar o login no AIvyn.</p>
<div class=""cf-turnstile"" data-sitekey=""{safeSiteKey}"" data-action=""desktop_login"" data-theme=""dark"" data-callback=""captchaDone"" data-error-callback=""captchaError"" data-expired-callback=""captchaExpired""></div>
<p id=""status"">Aguardando verificação…</p></main>
<script>const statusNode=document.getElementById('status');async function captchaDone(token){{statusNode.textContent='Verificação recebida. Voltando ao AIvyn…';await fetch('{safeTokenPath}',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{token}})}});}}function captchaError(){{statusNode.textContent='Não foi possível concluir a verificação. Tente novamente.';}}function captchaExpired(){{statusNode.textContent='A verificação expirou. Tente novamente.';}}</script></body></html>";
    }

    public void Stop()
    {
        _listener?.Stop();
        _listener = null;
        _challengePath = null;
        _tokenPath = null;
        _siteKey = null;
    }

    public void Dispose() => Stop();

    private sealed record LoopbackRequest(string Method, string Path, string Body);
}

using System.Net.Http;
using System.Net.Http.Json;
using System.Net.Mail;
using System.Text.Json;
using Aivyn.Windows.Models;

namespace Aivyn.Windows.Services;

public sealed class AivynAuthClient : IDisposable
{
    private const string LocalDevelopmentApiOrigin = "http://127.0.0.1:4179";
    private const string ProductionApiOrigin = "https://api.itsaivyn.com";
    public const string AccountSessionCookieName = "aivyn_account_session";
    private static readonly string[] ApiOrigins = ResolveApiOrigins();

    private readonly HttpClient _httpClient = new() { Timeout = TimeSpan.FromSeconds(20) };

    public static string TurnstileSiteKey => Environment.GetEnvironmentVariable("AIVYN_TURNSTILE_SITE_KEY")?.Trim() ?? string.Empty;
    public static Uri ApiBaseUri => new(ApiOrigins[0], UriKind.Absolute);

    public static bool LocalDevelopmentTurnstileBypassEnabled => IsLoopbackOrigin(ApiOrigins[0]) &&
#if DEBUG
        true;
#else
        string.Equals(Environment.GetEnvironmentVariable("AIVYN_ENV"), "development", StringComparison.OrdinalIgnoreCase) &&
        string.Equals(Environment.GetEnvironmentVariable("AIVYN_ALLOW_INSECURE_TURNSTILE"), "true", StringComparison.OrdinalIgnoreCase);
#endif

    private static string[] ResolveApiOrigins()
    {
        var configured = Environment.GetEnvironmentVariable("AIVYN_API_ORIGIN")?.Trim().TrimEnd('/');
        if (Uri.TryCreate(configured, UriKind.Absolute, out var configuredUri)
            && configuredUri.Scheme is "http" or "https"
            && string.IsNullOrEmpty(configuredUri.UserInfo))
        {
            return [configuredUri.GetLeftPart(UriPartial.Authority).TrimEnd('/')];
        }

#if DEBUG
        return [LocalDevelopmentApiOrigin];
#else
        return [ProductionApiOrigin, "https://orbit-8781dee9.aclclouds.online"];
#endif
    }

    private static bool IsLoopbackOrigin(string origin)
    {
        return Uri.TryCreate(origin, UriKind.Absolute, out var uri)
            && uri.Scheme == Uri.UriSchemeHttp
            && uri.IsLoopback;
    }

    public static bool TryNormalizeEmail(string input, out string email)
    {
        var normalized = (input ?? string.Empty).Trim().ToLowerInvariant();
        if (normalized.Length > 254 || !MailAddress.TryCreate(normalized, out var parsed) ||
            !string.Equals(parsed.Address, normalized, StringComparison.OrdinalIgnoreCase))
        {
            email = string.Empty;
            return false;
        }

        email = normalized;
        return true;
    }

    public async Task<(AuthSession? Session, string? Error)> LoginAsync(string email, string password, string? captchaToken = null, CancellationToken cancellationToken = default)
    {
        foreach (var origin in ApiOrigins.Distinct(StringComparer.OrdinalIgnoreCase))
        {
            try
            {
                using var response = await _httpClient.PostAsJsonAsync(
                    $"{origin}/api/auth/login",
                    new { email, password, captcha_token = captchaToken },
                    cancellationToken);
                var body = await response.Content.ReadAsStringAsync(cancellationToken);
                if (response.IsSuccessStatusCode)
                {
                    var session = JsonSerializer.Deserialize<AuthSession>(body, new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
                    return session is null || string.IsNullOrWhiteSpace(session.SessionToken) || session.Account is null
                        ? (null, "A resposta de login não trouxe uma sessão válida.")
                        : (session, null);
                }

                if ((int)response.StatusCode is >= 400 and < 500)
                    return (null, ExtractError(body, "E-mail ou senha incorretos."));
                return (null, "O serviço não concluiu o login. Tente novamente.");
            }
            catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
            {
                return (null, "O serviço demorou para responder. Tente novamente.");
            }
            catch (HttpRequestException)
            {
                return (null, "Não foi possível conectar ao serviço agora.");
            }
            catch (JsonException)
            {
                return (null, "O serviço respondeu de um jeito inesperado. Tente novamente.");
            }
        }

        return (null, "Não foi possível conectar ao serviço agora.");
    }

    public async Task<(AuthSession? Session, string? Error)> ExchangeDesktopCodeAsync(
        string code,
        string returnUri,
        string state,
        CancellationToken cancellationToken = default)
    {
        foreach (var origin in ApiOrigins.Distinct(StringComparer.OrdinalIgnoreCase))
        {
            try
            {
                using var response = await _httpClient.PostAsJsonAsync(
                    $"{origin}/api/auth/desktop/exchange",
                    new { code, return_uri = returnUri, state },
                    cancellationToken);
                var body = await response.Content.ReadAsStringAsync(cancellationToken);
                if (response.IsSuccessStatusCode)
                {
                    var session = JsonSerializer.Deserialize<AuthSession>(body, new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
                    return session is null || string.IsNullOrWhiteSpace(session.SessionToken) || session.Account is null
                        ? (null, "A resposta de login não trouxe uma sessão válida.")
                        : (session, null);
                }

                if ((int)response.StatusCode is >= 400 and < 500)
                    return (null, ExtractError(body, "O retorno do navegador expirou. Tente novamente."));
                return (null, "O serviço não concluiu o retorno do login. Tente novamente.");
            }
            catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
            {
                return (null, "O serviço demorou para responder. Tente novamente.");
            }
            catch (HttpRequestException)
            {
                return (null, "Não foi possível conectar ao serviço agora.");
            }
            catch (JsonException)
            {
                return (null, "O serviço respondeu de um jeito inesperado. Tente novamente.");
            }
        }

        return (null, "Não foi possível conectar ao serviço agora.");
    }

    public async Task<(AccountInfo? Account, string? Error)> ValidateSessionAsync(
        string sessionToken,
        CancellationToken cancellationToken = default)
    {
        foreach (var origin in ApiOrigins.Distinct(StringComparer.OrdinalIgnoreCase))
        {
            try
            {
                using var request = new HttpRequestMessage(HttpMethod.Get, $"{origin}/api/auth/me");
                request.Headers.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", sessionToken);
                using var response = await _httpClient.SendAsync(request, cancellationToken);
                var body = await response.Content.ReadAsStringAsync(cancellationToken);
                if (response.IsSuccessStatusCode)
                {
                    var result = JsonSerializer.Deserialize<AccountMeResponse>(body, new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
                    return result?.Account is null ? (null, "A sessão salva não é válida.") : (result.Account, null);
                }

                if ((int)response.StatusCode is >= 400 and < 500)
                    return (null, ExtractError(body, "A sessão salva expirou."));
                return (null, "Não foi possível verificar a sessão agora.");
            }
            catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
            {
                return (null, "O serviço demorou para responder. Tente novamente.");
            }
            catch (HttpRequestException)
            {
                return (null, "Não foi possível verificar a sessão agora.");
            }
            catch (JsonException)
            {
                return (null, "O serviço respondeu de um jeito inesperado. Tente novamente.");
            }
        }

        return (null, "Não foi possível verificar a sessão agora.");
    }

    private static string ExtractError(string body, string fallback)
    {
        try
        {
            using var document = JsonDocument.Parse(body);
            var root = document.RootElement;
            if (root.TryGetProperty("detail", out var detail) && detail.ValueKind == JsonValueKind.String)
                return detail.GetString() ?? fallback;
            if (root.TryGetProperty("message", out var message) && message.ValueKind == JsonValueKind.String)
                return message.GetString() ?? fallback;
        }
        catch (JsonException)
        {
            // Keep a short user-facing fallback for malformed upstream responses.
        }

        return fallback;
    }

    public void Dispose() => _httpClient.Dispose();
}

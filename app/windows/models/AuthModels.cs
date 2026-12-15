using System.Text.Json.Serialization;

namespace Aivyn.Windows.Models;

public sealed record AuthSession(
    [property: JsonPropertyName("session_token")] string SessionToken,
    [property: JsonPropertyName("account")] AccountInfo Account);

public sealed record AccountInfo(
    [property: JsonPropertyName("user_id")] string UserId,
    [property: JsonPropertyName("email")] string Email,
    [property: JsonPropertyName("display_name")] string DisplayName);

public sealed record AccountMeResponse(
    [property: JsonPropertyName("account")] AccountInfo Account);

public sealed record BrowserAuthResult(string Code, string State, string ReturnUri);

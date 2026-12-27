using System.Diagnostics;
using System.IO;
using System.Security;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Aivyn.Windows.Services;

/// <summary>
/// Records security-relevant client events without account identifiers, URLs,
/// credentials, file paths, file names, or user content.
/// </summary>
public static class SecurityAuditLog
{
    private static readonly object Sync = new();
    private static readonly string InstanceId = Guid.NewGuid().ToString("N");
    private static long _sequence;
    private static readonly Regex SafeValue = new("^[a-zA-Z0-9._-]{1,64}$", RegexOptions.Compiled);

    public static void Write(string eventName, string outcome)
    {
        if (!SafeValue.IsMatch(eventName) || !SafeValue.IsMatch(outcome)) return;
        var record = new AuditRecord(
            DateTimeOffset.UtcNow,
            InstanceId,
            Interlocked.Increment(ref _sequence),
            eventName,
            outcome);
        var line = JsonSerializer.Serialize(record) + "\n";
        var logDirectory = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Aivyn",
            "logs");
        var logPath = Path.Combine(logDirectory, $"security-audit-{DateTime.UtcNow:yyyyMMdd}.jsonl");

        try
        {
            lock (Sync)
            {
                Directory.CreateDirectory(logDirectory);
                using var stream = new FileStream(logPath, FileMode.Append, FileAccess.Write, FileShare.Read);
                var bytes = Encoding.UTF8.GetBytes(line);
                stream.Write(bytes, 0, bytes.Length);
                stream.Flush(flushToDisk: true);
            }
        }
        catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or SecurityException)
        {
            Debug.WriteLine($"AIvyn security audit write failed: {exception.GetType().Name}");
        }
    }

    private sealed record AuditRecord(
        DateTimeOffset TimestampUtc,
        string InstanceId,
        long Sequence,
        string Event,
        string Outcome);
}

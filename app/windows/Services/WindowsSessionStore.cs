using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Aivyn.Windows.Models;

namespace Aivyn.Windows.Services;

/// <summary>
/// Persists the account session with Windows DPAPI for the current Windows user.
/// The file contains only DPAPI-protected bytes; the bearer token is never logged
/// or written in plaintext to disk.
/// </summary>
public sealed class WindowsSessionStore
{
    private static readonly byte[] Entropy = Encoding.UTF8.GetBytes("Aivyn.Windows.AccountSession.v1");
    private readonly string _path = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "Aivyn",
        "account.session");

    public void Save(AuthSession session)
    {
        ArgumentNullException.ThrowIfNull(session);
        var directory = Path.GetDirectoryName(_path) ?? throw new InvalidOperationException("session directory unavailable");
        Directory.CreateDirectory(directory);
        var plain = JsonSerializer.SerializeToUtf8Bytes(session);
        var protectedBytes = Array.Empty<byte>();
        var tempPath = _path + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            protectedBytes = Protect(plain);
            File.WriteAllBytes(tempPath, protectedBytes);
            File.Move(tempPath, _path, overwrite: true);
        }
        finally
        {
            CryptographicOperations.ZeroMemory(plain);
            if (protectedBytes.Length > 0) CryptographicOperations.ZeroMemory(protectedBytes);
            TryDelete(tempPath);
        }
    }

    public AuthSession? Load()
    {
        try
        {
            if (!File.Exists(_path)) return null;
            var protectedBytes = File.ReadAllBytes(_path);
            var plain = Unprotect(protectedBytes);
            try
            {
                return JsonSerializer.Deserialize<AuthSession>(plain);
            }
            finally
            {
                CryptographicOperations.ZeroMemory(protectedBytes);
                CryptographicOperations.ZeroMemory(plain);
            }
        }
        catch (CryptographicException)
        {
            return null;
        }
        catch (JsonException)
        {
            return null;
        }
        catch (IOException)
        {
            return null;
        }
        catch (UnauthorizedAccessException)
        {
            return null;
        }
        catch (Win32Exception)
        {
            return null;
        }
    }

    public void Clear() => TryDelete(_path);

    private static byte[] Protect(byte[] plain)
    {
        var input = new DataBlob(plain);
        var entropy = new DataBlob(Entropy);
        var output = default(NativeDataBlob);
        try
        {
            if (!CryptProtectData(ref input.Value, "Aivyn account session", ref entropy.Value, IntPtr.Zero, IntPtr.Zero, 0, ref output))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            return CopyNativeBlob(output);
        }
        finally
        {
            input.Dispose();
            entropy.Dispose();
            LocalFree(output.pbData);
        }
    }

    private static byte[] Unprotect(byte[] protectedBytes)
    {
        var input = new DataBlob(protectedBytes);
        var entropy = new DataBlob(Entropy);
        var output = default(NativeDataBlob);
        try
        {
            if (!CryptUnprotectData(ref input.Value, IntPtr.Zero, ref entropy.Value, IntPtr.Zero, IntPtr.Zero, 0, ref output))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            return CopyNativeBlob(output);
        }
        finally
        {
            input.Dispose();
            entropy.Dispose();
            LocalFree(output.pbData);
        }
    }

    private static void TryDelete(string path)
    {
        try
        {
            if (File.Exists(path)) File.Delete(path);
        }
        catch (IOException)
        {
            // A stale protected session is safer to keep than to report as a token.
        }
    }

    private static byte[] CopyNativeBlob(NativeDataBlob blob)
    {
        if (blob.pbData == IntPtr.Zero || blob.cbData <= 0) return Array.Empty<byte>();
        var result = new byte[blob.cbData];
        Marshal.Copy(blob.pbData, result, 0, result.Length);
        return result;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct NativeDataBlob
    {
        public int cbData;
        public IntPtr pbData;
    }

    private sealed class DataBlob : IDisposable
    {
        public NativeDataBlob Value;

        public DataBlob(byte[] bytes)
        {
            Value.cbData = bytes.Length;
            Value.pbData = Marshal.AllocHGlobal(bytes.Length);
            Marshal.Copy(bytes, 0, Value.pbData, bytes.Length);
        }

        public byte[] ToArray()
        {
            if (Value.pbData == IntPtr.Zero || Value.cbData <= 0) return Array.Empty<byte>();
            var result = new byte[Value.cbData];
            Marshal.Copy(Value.pbData, result, 0, result.Length);
            return result;
        }

        public void Dispose()
        {
            if (Value.pbData != IntPtr.Zero)
            {
                Marshal.FreeHGlobal(Value.pbData);
                Value.pbData = IntPtr.Zero;
                Value.cbData = 0;
            }
        }
    }

    [DllImport("crypt32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool CryptProtectData(
        ref NativeDataBlob pDataIn,
        string? szDataDescr,
        ref NativeDataBlob pOptionalEntropy,
        IntPtr pvReserved,
        IntPtr pPromptStruct,
        int dwFlags,
        ref NativeDataBlob pDataOut);

    [DllImport("crypt32.dll", SetLastError = true)]
    private static extern bool CryptUnprotectData(
        ref NativeDataBlob pDataIn,
        IntPtr ppszDataDescr,
        ref NativeDataBlob pOptionalEntropy,
        IntPtr pvReserved,
        IntPtr pPromptStruct,
        int dwFlags,
        ref NativeDataBlob pDataOut);

    [DllImport("kernel32.dll")]
    private static extern IntPtr LocalFree(IntPtr hMem);
}

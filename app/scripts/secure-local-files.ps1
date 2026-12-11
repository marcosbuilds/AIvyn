$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $root
$backend = Join-Path $workspace 'backend'
$targets = @(
    (Join-Path $backend 'data\agent-token'),
    (Join-Path $backend 'data\nvidia-api-key'),
    (Join-Path $backend 'data\tls\orbit-local.key'),
    (Join-Path $backend 'data\orbit.db'),
    (Join-Path $backend 'data\orbit-memory.db'),
    (Join-Path $backend 'data\orbit-memory.db-wal'),
    (Join-Path $backend 'data\orbit-memory.db-shm')
)
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principals = @(
    (New-Object System.Security.Principal.NTAccount($currentUser)),
    (New-Object System.Security.Principal.SecurityIdentifier('S-1-5-18')),
    (New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544'))
)
foreach ($path in $targets) {
    if (-not (Test-Path -LiteralPath $path)) { continue }
    $acl = Get-Acl -LiteralPath $path
    $allowed = @($acl.Access | Where-Object { $_.AccessControlType -eq 'Allow' -and $_.FileSystemRights -eq 'FullControl' -and -not $_.IsInherited } | ForEach-Object { $_.IdentityReference.Value })
    $expected = @($principals | ForEach-Object { $_.Value })
    if (@($allowed | Sort-Object) -join '|' -eq @($expected | Sort-Object) -join '|') {
        continue
    }
    $acl.SetAccessRuleProtection($true, $false)
    foreach ($entry in @($acl.Access)) { [void]$acl.RemoveAccessRule($entry) }
    foreach ($principal in $principals) {
        $rule = New-Object System.Security.AccessControl.FileSystemAccessRule($principal, 'FullControl', 'Allow')
        $acl.AddAccessRule($rule)
    }
    Set-Acl -LiteralPath $path -AclObject $acl
}
Write-Host 'ACLs locais restringidos ao usuário atual, SYSTEM e Administrators.'

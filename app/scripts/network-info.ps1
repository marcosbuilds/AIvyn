$ErrorActionPreference = 'Stop'
Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.PrefixOrigin -ne 'WellKnown' } | Select-Object InterfaceAlias,IPAddress,PrefixLength | Format-Table -AutoSize
Write-Host 'Abra no celular (mesma rede Wi-Fi): https://IP_DO_PC:8765'
Write-Host 'Na primeira abertura, avance o aviso do certificado local do ORBIT.'


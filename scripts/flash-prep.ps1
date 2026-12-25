param([switch]$Restore)

$adapter = Get-NetAdapter | Where-Object { $_.InterfaceDescription -like "Realtek Gaming 2.5GbE*" } | Select-Object -First 1
if (-not $adapter) { throw "Realtek 2.5GbE adapter not found" }
$iface = $adapter.Name
$ruleName = "ZTE-F7005TV3 Flash"

if ($Restore) {
    netsh interface ipv4 set address name="$iface" source=dhcp
    Remove-NetFirewallRule -DisplayName ($ruleName + "*") -ErrorAction SilentlyContinue
    Write-Output "Restored: DHCP + firewall rules removed"
    exit 0
}

netsh interface ipv4 set address name="$iface" static 192.168.1.100 255.255.255.0
Remove-NetFirewallRule -DisplayName ($ruleName + "*") -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName ($ruleName + " HTTP9009") -Direction Inbound -Protocol TCP -LocalPort 9009 -Action Allow | Out-Null
New-NetFirewallRule -DisplayName ($ruleName + " TFTP69") -Direction Inbound -Protocol UDP -LocalPort 69 -Action Allow | Out-Null
Write-Output "Ready: static 192.168.1.100/24 + TCP 9009 / UDP 69 allowed"

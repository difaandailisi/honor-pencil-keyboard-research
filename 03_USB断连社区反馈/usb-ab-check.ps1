param(
    [ValidateSet('status', 'stop', 'restore')]
    [string] $Action = 'status'
)

# Ownership verified: hn_usbccgpfilter.sys / UpperFilters / HonorSuiteService64.exe /
# hdbtransport.exe all belong to HonorSuite (Honor PC Suite), NOT HonorLink / BasicService.
# Keep this script pure ASCII: Windows PowerShell 5.1 misreads UTF-8 without BOM.
$services = @('HonorSuiteService64.exe', 'hn_usbccgpfilter')
$baseline = Join-Path $PSScriptRoot 'usb-ab-baseline.json'
$enumKey = 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_339B&PID_107D\A8RHBB5524000004'

$cur = @{}
foreach ($n in $services) {
    $st = $null
    for ($try = 1; $try -le 3; $try++) {
        $s = Get-Service -Name $n -ErrorAction SilentlyContinue
        if ($s) {
            $st = @{ State = [string]$s.Status; StartMode = [string]$s.StartType }
            break
        }
        $s = Get-CimInstance Win32_Service -Filter "Name='$n'" -ErrorAction SilentlyContinue
        if (-not $s) {
            $s = Get-CimInstance Win32_SystemDriver -Filter "Name='$n'" -ErrorAction SilentlyContinue
        }
        if ($s) {
            $st = @{ State = [string]$s.State; StartMode = [string]$s.StartMode }
            break
        }
        Start-Sleep -Milliseconds 300
    }
    if ($st) { $cur[$n] = $st } else { $cur[$n] = $null }
}
$uf = (Get-ItemProperty -Path $enumKey -Name UpperFilters -ErrorAction SilentlyContinue).UpperFilters
$cur['UpperFilters'] = @($uf)
$cur | ConvertTo-Json -Depth 4

$missing = @()
foreach ($n in $services) {
    if (-not $cur.ContainsKey($n) -or -not $cur[$n]) { $missing += $n }
}
if ($missing.Count -gt 0) {
    Write-Output ('STATE_INCOMPLETE: ' + ($missing -join ','))
}

if ($Action -eq 'status') { exit 0 }

$isAdmin = (New-Object Security.Principal.WindowsPrincipal(
    [Security.Principal.WindowsIdentity]::GetCurrent()
)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Output 'ADMIN_REQUIRED: run this script in an elevated PowerShell.'
    exit 2
}

if ($Action -eq 'stop') {
    if ($missing.Count -gt 0) {
        Write-Output 'ABORT: baseline incomplete, refuse to stop anything.'
        exit 4
    }
    $cur | ConvertTo-Json -Depth 4 | Set-Content -Path $baseline -Encoding utf8
    Write-Output ('BASELINE_SAVED: ' + $baseline)
    foreach ($n in $services) {
        try {
            Stop-Service -Name $n -Force -ErrorAction Stop
            Write-Output ('STOPPED: ' + $n)
        } catch {
            Write-Output ('STOP_FAILED: ' + $n + ' -> ' + $_.Exception.Message)
        }
    }
    Write-Output 'NOW: unplug and replug the HONOR USB cable, check whether the connect/disconnect toast stops.'
}

if ($Action -eq 'restore') {
    if (-not (Test-Path $baseline)) { Write-Output 'NO_BASELINE'; exit 3 }
    $old = Get-Content -Path $baseline -Raw -Encoding utf8 | ConvertFrom-Json
    foreach ($n in $services) {
        if ($old.PSObject.Properties.Name -contains $n -and $old.$n) {
            $sm = $old.$n.StartMode
            try {
                Set-Service -Name $n -StartupType $sm -ErrorAction Stop
                Write-Output ('STARTMODE_RESTORED: ' + $n + ' = ' + $sm)
            } catch {
                Write-Output ('STARTMODE_FAILED: ' + $n + ' -> ' + $_.Exception.Message)
            }
            if ($old.$n.State -eq 'Running') {
                try {
                    Start-Service -Name $n -ErrorAction Stop
                    Write-Output ('STARTED: ' + $n)
                } catch {
                    Write-Output ('START_FAILED: ' + $n + ' -> ' + $_.Exception.Message)
                }
            }
        } else {
            Write-Output ('BASELINE_MISSING_ENTRY: ' + $n)
        }
    }
}

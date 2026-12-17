<#
.SYNOPSIS
  Mount the NAS disk (Linux ext4) READ-ONLY in WSL2, so the Windows dev setup can read the media.

.DESCRIPTION
  Dual-boot setup: the Ubuntu server uses this disk for /var/www/media. From Windows it is attached
  to the WSL2 virtual machine and mounted with "ro,noload":
    - ro     : read-only mount
    - noload : do not replay the ext4 journal (plain "ro" may still write to the disk to replay it)
  The block device is then also locked read-only in the Linux kernel (blockdev --setro).

  Result, readable from Windows:  \\wsl.localhost\<Distro>\mnt\wsl\cinematech-nas\{movies,series}

  Attaching a disk to WSL needs administrator rights: the script asks for them (UAC) only for that
  step. Run it again after every Windows restart. Safe to run several times.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File deploy\windows\nas-mount.ps1
#>
param(
    # Disk model as shown by Get-Disk (wildcards allowed)
    [string]$DiskName = 'WDC WD40EFPX*',
    [string]$Distro = 'Ubuntu',
    [string]$MountName = 'cinematech-nas',
    # Internal: set when the script relaunches itself elevated
    [string]$ElevatedDrive = '',
    [string]$ElevatedLog = ''
)

$ErrorActionPreference = 'Stop'
$env:WSL_UTF8 = '1'

$mountPoint = "/mnt/wsl/$MountName"
$windowsRoot = "\\wsl.localhost\$Distro\mnt\wsl\$MountName"

function Invoke-Wsl([string[]]$Arguments, [int]$TimeoutSeconds = 120) {
    # Runs wsl.exe and decodes its output as UTF-8 (WSL_UTF8=1) whatever the console code page:
    # piping a native command in Windows PowerShell decodes with the console code page (cp850 here).
    # Output is read asynchronously and never awaited past the process exit: when wsl.exe starts the
    # VM, a background WSL process can inherit the pipes and keep them open, so waiting for the end
    # of the stream would hang forever.
    $psi = New-Object System.Diagnostics.ProcessStartInfo 'wsl.exe'
    $psi.Arguments = ($Arguments | ForEach-Object { if ($_ -match '\s') { "`"$_`"" } else { $_ } }) -join ' '
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = New-Object System.Text.UTF8Encoding $false
    $psi.StandardErrorEncoding = New-Object System.Text.UTF8Encoding $false
    $p = [System.Diagnostics.Process]::Start($psi)
    $stdout = $p.StandardOutput.ReadToEndAsync()
    $stderr = $p.StandardError.ReadToEndAsync()
    if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
        $p.Kill()
        return [pscustomobject]@{ Out = ''; Err = "wsl.exe timed out after $TimeoutSeconds s"; ExitCode = -1 }
    }
    # Give the readers a moment to drain what was written, then take whatever is there.
    [void][System.Threading.Tasks.Task]::WaitAll(@($stdout, $stderr), 3000)
    $out = if ($stdout.IsCompleted) { $stdout.Result } else { '' }
    $err = if ($stderr.IsCompleted) { $stderr.Result } else { '' }
    [pscustomobject]@{ Out = $out.Trim(); Err = $err.Trim(); ExitCode = $p.ExitCode }
}

function Get-NasMount {
    # "SOURCE OPTIONS" when mounted, $null otherwise
    $r = Invoke-Wsl @('-d', $Distro, '-u', 'root', '--', 'findmnt', '-n', '-o', 'SOURCE,OPTIONS', $mountPoint)
    if ($r.ExitCode -eq 0 -and $r.Out) { return ($r.Out -split "`n")[0].Trim() }
    return $null
}

# --- Elevated part: only the "wsl --mount" call -------------------------------------------------
if ($ElevatedDrive) {
    $log = @("start $(Get-Date -Format s)")
    # The disk may already be attached (bare, or mounted with other options): detach it first.
    # A failure here only means it was not attached.
    $r = Invoke-Wsl @('--unmount', $ElevatedDrive)
    $log += "unmount: exit=$($r.ExitCode)"
    $r = Invoke-Wsl @('--mount', $ElevatedDrive, '--type', 'ext4', '--options', 'ro,noload', '--name', $MountName)
    $log += "mount: exit=$($r.ExitCode)"
    $log += ($r.Out, $r.Err | Where-Object { $_ })
    $log += "seen by the administrator session: $(Get-NasMount)"
    $log | Out-File -FilePath $ElevatedLog -Encoding utf8
    exit $r.ExitCode
}

$disk = Get-Disk | Where-Object { $_.FriendlyName -like $DiskName }
if (-not $disk) { throw "No disk matching '$DiskName'. Check with: Get-Disk" }
if (@($disk).Count -gt 1) { throw "Several disks match '$DiskName'. Use a more precise -DiskName." }
$drive = "\\.\PHYSICALDRIVE$($disk.Number)"

$mounted = Get-NasMount
if ($mounted -and ($mounted -split '\s+')[1] -notmatch '(^|,)ro(,|$)') {
    throw "$mountPoint is mounted READ-WRITE ($mounted). Run nas-unmount.ps1 first."
}

if (-not $mounted) {
    Write-Host "Attaching $drive ($($disk.FriendlyName)) to WSL, read-only. Accept the administrator prompt."
    $log = Join-Path $env:TEMP 'cinematech-nas-mount.log'
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
                 '-MountName', $MountName, '-ElevatedDrive', $drive, '-ElevatedLog', "`"$log`"")
    try {
        Start-Process powershell.exe -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList $argList
    } catch {
        throw "Administrator prompt refused or closed: nothing was mounted."
    }
    if (Test-Path $log) { Get-Content $log -Encoding UTF8 | Where-Object { $_ -and $_ -notmatch '^start ' } | Write-Host }
    # The mount reaches the distribution through /mnt/wsl; give it a few seconds.
    for ($i = 0; $i -lt 10 -and -not $mounted; $i++) {
        $mounted = Get-NasMount
        if (-not $mounted) { Start-Sleep -Seconds 1 }
    }
    if (-not $mounted) {
        throw ("WSL reports the disk as mounted, but $mountPoint is not visible from the '$Distro' " +
               "distribution. Diagnose with: wsl --version ; wsl -l -v ; " +
               "wsl -d $Distro -u root -- findmnt $mountPoint ; wsl -d $Distro -u root -- lsblk -f")
    }
}

$source, $options = $mounted -split '\s+', 2
if ($options -notmatch '(^|,)ro(,|$)') { throw "$mountPoint is not read-only ($options): stopping." }

# Second lock, in the kernel: the block device itself refuses writes.
$null = Invoke-Wsl @('-d', $Distro, '-u', 'root', '--', 'blockdev', '--setro', $source)
$deviceRo = (Invoke-Wsl @('-d', $Distro, '-u', 'root', '--', 'blockdev', '--getro', $source)).Out

Write-Host ""
Write-Host "NAS mounted read-only: $source -> $mountPoint ($options, device ro=$deviceRo)"
Write-Host "  Movies : $windowsRoot\movies"
Write-Host "  Series : $windowsRoot\series"

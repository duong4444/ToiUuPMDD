[CmdletBinding()]
param(
    [ValidateSet('Start','HoldDiagnosis','RestoreDiagnosis')]
    [string] $Action = 'Start',
    [switch] $Headless
)

$ErrorActionPreference = 'Stop'
$sdk = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { $env:ANDROID_SDK_ROOT }
if (-not $sdk) { throw 'Đặt ANDROID_HOME hoặc ANDROID_SDK_ROOT đến Android SDK.' }
$adb = Join-Path $sdk 'platform-tools\adb.exe'
$emulator = Join-Path $sdk 'emulator\emulator.exe'
$avdManager = Join-Path $sdk 'cmdline-tools\latest\bin\avdmanager.bat'
$avd = 'Nhom9_API37'
$package = 'vn.nhom9.baotri'
$env:ANDROID_AVD_HOME = Join-Path ([IO.Path]::GetPathRoot($PSScriptRoot)) 'tmp\nhom9-android17-avd'

function Find-DemoSerial {
    foreach ($line in (& $adb devices)) {
        if ($line -match '^(emulator-\d+)\s+device\b') {
            $serial = $Matches[1]
            if ((& $adb -s $serial emu avd name) -contains $avd) { return $serial }
        }
    }
}

Push-Location -LiteralPath $PSScriptRoot
try {
    & $adb start-server
    $serial = Find-DemoSerial
    if ($Action -eq 'Start' -and -not $serial) {
        [void](New-Item -ItemType Directory -Path $env:ANDROID_AVD_HOME -Force)
        if ((& $emulator -list-avds) -notcontains $avd) {
            'no' | & $avdManager create avd -n $avd -k 'system-images;android-37.0;google_apis_playstore_ps16k;x86_64' -d pixel_9
            if ($LASTEXITCODE -ne 0) { throw 'Không tạo được AVD Android 17 cho Nhóm 9.' }
        }
        $arguments = @('-avd',$avd,'-no-snapshot','-no-audio','-no-boot-anim','-gpu','swiftshader_indirect','-memory','4096','-cores','2')
        if ($Headless) {
            Start-Process -FilePath $emulator -ArgumentList ($arguments + '-no-window') -WindowStyle Hidden
        } else {
            Start-Process -FilePath $emulator -ArgumentList $arguments -WindowStyle Normal
        }
        $deadline = (Get-Date).AddMinutes(4)
        do {
            Start-Sleep -Seconds 3
            $serial = Find-DemoSerial
            if ($serial -and ((& $adb -s $serial shell getprop sys.boot_completed) -contains '1')) { break }
            if ((Get-Date) -gt $deadline) { throw 'AVD Nhóm 9 chưa khởi động xong.' }
        } while ($true)
    }
    if (-not $serial) { throw 'Hãy khởi động AVD Nhom9_API37 trước.' }
    $api = (& $adb -s $serial shell getprop ro.build.version.sdk | Out-String).Trim()
    $version = (& $adb -s $serial shell getprop ro.build.version.release | Out-String).Trim()
    if ($api -ne '37' -or $version -ne '17') { throw 'Thiết bị demo phải chạy Android 17, API 37.' }

    if ($Action -eq 'Start') {
        $jar = 'artifacts/pilot/bundletool-all-1.18.3.jar'
        $apkSet = 'artifacts/presentation/P001/local.apks'
        if (-not (Test-Path -LiteralPath $apkSet)) { throw 'Thiếu APK set P001 của bản trình diễn.' }
        if ((& $adb -s $serial shell pm list packages $package) -contains "package:$package") {
            & $adb -s $serial uninstall $package
            if ($LASTEXITCODE -ne 0) { throw 'Không đặt lại được bản demo Nhóm 9.' }
        }
        & java -jar $jar install-apks "--apks=$apkSet" "--adb=$adb" "--device-id=$serial"
        if ($LASTEXITCODE -ne 0) { throw 'Cài APK set trình diễn thất bại.' }
        & $adb -s $serial shell am start -W -n "$package/.MainActivity"
        if ($LASTEXITCODE -ne 0) { throw 'Không mở được Sổ bảo trì.' }
        $deadline = (Get-Date).AddSeconds(45)
        do {
            $focused = & $adb -s $serial shell dumpsys window displays | Where-Object { $_ -match 'mCurrentFocus' }
            if ($focused -match 'vn\.nhom9\.baotri[/]') { break }
            if ((Get-Date) -gt $deadline) { throw 'AVD chưa đưa Sổ bảo trì ra trước màn hình.' }
            Start-Sleep -Seconds 2
        } while ($true)
        Write-Output "Nhóm 9 · Android $version / API $api · $avd ($serial)"
    } else {
        $split = "/sdcard/Android/data/$package/files/local_testing/diagnosis-master.apk"
        if ($Action -eq 'HoldDiagnosis') {
            & $adb -s $serial shell mv $split "$split.demo"
        } else {
            & $adb -s $serial shell mv "$split.demo" $split
        }
        if ($LASTEXITCODE -ne 0) { throw 'Không đổi được trạng thái split chẩn đoán của bản demo.' }
        Write-Output "Nhóm 9 · $Action"
    }
} finally {
    Pop-Location
}

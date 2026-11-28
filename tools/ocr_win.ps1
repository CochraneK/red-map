param(
    [Parameter(Mandatory=$true)][string]$ImagePath,
    [string]$OutPath = ""
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime

[Windows.Storage.StorageFile,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Foundation.AsyncStatus,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null

function Wait-WinRT($op) {
    while ($op.Status -eq [Windows.Foundation.AsyncStatus]::Started) {
        Start-Sleep -Milliseconds 10
    }
    if ($op.Status -ne [Windows.Foundation.AsyncStatus]::Completed) {
        throw ("WinRT operation failed: " + $op.Status + " / " + $op.ErrorCode)
    }
    return $op.GetResults()
}

$full = [System.IO.Path]::GetFullPath($ImagePath)
$file = Wait-WinRT ([Windows.Storage.StorageFile]::GetFileFromPathAsync($full))
$stream = Wait-WinRT ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read))
try {
    $decoder = Wait-WinRT ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream))
    $bmp = Wait-WinRT ($decoder.GetSoftwareBitmapAsync())
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage(
        [Windows.Globalization.Language]::new('zh-Hans-CN'))
    if (-not $engine) { throw 'Chinese OCR engine unavailable' }
    $result = Wait-WinRT ($engine.RecognizeAsync($bmp))
    $text = $result.Text
    if ($OutPath) {
        [System.IO.File]::WriteAllText($OutPath, $text, [System.Text.Encoding]::UTF8)
        Write-Output ("OCR written: " + $OutPath + " (" + $text.Length + " chars)")
    } else {
        Write-Output $text
    }
} finally {
    $stream.Dispose()
}

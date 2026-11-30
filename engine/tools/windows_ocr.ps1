$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime] | Out-Null
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Await-Result($Operation, [Type]$ResultType) {
    $task = $asTask.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    if (-not $task.Wait(20000)) { throw 'OCR operation timed out.' }
    return $task.GetAwaiter().GetResult()
}
$inputPixels = [System.IO.MemoryStream]::new()
$stdinStream = [Console]::OpenStandardInput()
$buffer = [byte[]]::new(65536)
while (($count = $stdinStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
    if ($inputPixels.Length + $count -gt 16MB) { throw 'OCR input exceeds its byte limit.' }
    $inputPixels.Write($buffer, 0, $count)
}
$inputPixels.Position = 0
$stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($inputPixels)
try {
    $decoder = Await-Result ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await-Result ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $converted = [Windows.Graphics.Imaging.SoftwareBitmap]::Convert($bitmap, [Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Ignore)
    try {
        $candidates = @()
        foreach ($tag in @('ar-SA', 'en-US')) {
            $language = [Windows.Globalization.Language]::new($tag)
            $ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($language)
            if ($null -eq $ocr) { continue }
            $result = Await-Result ($ocr.RecognizeAsync($converted)) ([Windows.Media.Ocr.OcrResult])
            $lines = @($result.Lines | ForEach-Object {
                $line = $_
                $arabicCount = [regex]::Matches($line.Text, '[\u0600-\u06ff]').Count
                $latinCount = [regex]::Matches($line.Text, '[A-Za-z]').Count
                if ($arabicCount -gt $latinCount) {
                    # WinRT can enumerate Arabic words in visual left-to-right order.
                    $words = @($line.Words | Sort-Object { $_.BoundingRect.X } -Descending | ForEach-Object { $_.Text })
                    $words -join ' '
                } else { $line.Text }
            })
            $candidates += @{ language = $tag; text = ($lines -join "`n") }
        }
        @{ candidates = $candidates } | ConvertTo-Json -Depth 5 -Compress
    } finally { $converted.Dispose(); $bitmap.Dispose() }
} finally { $stream.Dispose(); $inputPixels.Dispose() }

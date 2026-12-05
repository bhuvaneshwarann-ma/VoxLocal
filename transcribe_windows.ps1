param([string]$Clip)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech

if (-not $Clip) {
    $Clip = Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'recordings') -Filter '*.wav' |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $Clip) { throw 'Record a clip with Ctrl+Shift+B first, then run this task again.' }

$recognizer = [System.Speech.Recognition.SpeechRecognitionEngine]::new([cultureinfo]'en-US')
try {
    $recognizer.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    $recognizer.SetInputToWaveFile((Resolve-Path -LiteralPath $Clip).Path)
    Write-Host ('Transcribing ' + [IO.Path]::GetFileName($Clip))
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $words = while ($true) {
        try { $phrase = $recognizer.Recognize() }
        catch [System.InvalidOperationException] {
            # Windows detaches the WAV input after reaching its end.
            if ($recognizer.AudioState -eq 'Stopped' -and $_.Exception.GetBaseException().Message -like 'No audio input*') { break }
            throw
        }
        if ($null -eq $phrase) { break }
        $phrase.Text
    }
    if ($words) { Write-Output ($words -join ' ') } else { Write-Output '(No speech recognized.)' }
    Write-Output ('Recognition time: {0:F2} seconds' -f $timer.Elapsed.TotalSeconds)
} finally {
    $recognizer.Dispose()
}

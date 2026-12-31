$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$root = Split-Path -Parent $PSScriptRoot
$buildDir = Join-Path $root '.presentation-build'
New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
$output = Join-Path $buildDir 'voiceover.wav'
$text = @'
CreditPulse Sentinel is a post-lending monitoring prototype from Team DTA for the Hong Kong AI Agent Challenge. The offline Control Room contains 25 synthetic events, 10 hypothetical borrowers, and no real loan records. Current mock agents use keyword heuristics. Deterministic tools calculate exposure, and people own every decision.

The guided demo follows three fictional cases. E07 compares upbeat company text with hard market signals. E12 keeps an unconfirmed rumour at weak evidence. E17 traces a supplier failure through the synthetic relationship graph.

Triage shows evidence quotes, source timestamps and hard signals beside approve, edit and reject controls. Rejecting requires a reason. Reviewer actions remain in this browser session and can be downloaded.

The heatmap compares risk levels across the portfolio. What-if recalculates exposure, covenant headroom and graph effects when a supplier outage or share-price shock changes. Those results use illustrative assumptions and are not a regulatory capital calculation.

Notifications lists pushed cases. The security shield flags prompt injection in outside text and shows the sanitised result. Audit verifies a hash-chained log. Time travel replays a borrower view using information available on the selected date.

The interface switches all navigation and controls between English and Simplified Chinese. Participant reference AC-BF-1060 belongs to Team DTA in the Business and Finance challenge track. This workflow demo uses synthetic data, makes no lending decisions and claims no real-world detection accuracy.

The safety design sanitises outside text, restricts tool calls and lets deterministic policy set severity. A shadow pilot can measure provenance and review time. Those targets are proposals, not results. Thank you.
'@
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $synth.SelectVoice('Microsoft Zira Desktop')
    $synth.Rate = 1
    $synth.Volume = 90
    $synth.SetOutputToWaveFile($output)
    $synth.Speak($text)
} finally {
    $synth.Dispose()
}
Write-Output $output

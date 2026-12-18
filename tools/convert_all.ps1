$ErrorActionPreference = "Continue"
$out = "E:\PLAY"
New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem $out -File -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

$i = 0
$fail = @()
$files = @()
$files += Get-ChildItem 'E:\wav' -File | Sort-Object Name
$files += Get-ChildItem 'E:\MP3' -File | Sort-Object Name
$total = $files.Count

foreach ($f in $files) {
    $i++
    $name = "track{0:D3}.wav" -f $i
    $dest = Join-Path $out $name
    & ffmpeg -y -loglevel error -i $f.FullName -ac 1 -ar 16000 -acodec pcm_s16le $dest 2>> "$env:TEMP\k10_ffmpeg_err.log"
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $dest)) {
        $fail += $f.Name
        Write-Output "[$i/$total] FAIL $($f.Name)"
    } else {
        Write-Output "[$i/$total] OK $name <- $($f.Name)"
    }
}

Write-Output "DONE total=$total fail=$($fail.Count)"
foreach ($x in $fail) { Write-Output "FAILED $x" }

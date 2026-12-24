param(
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Destination
)
$ErrorActionPreference = "Stop"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Source, $false, $true)
    # 16 = wdFormatXMLDocument (.docx)
    $doc.SaveAs2($Destination, 16)
    $doc.Close(0)
    Write-Output "OK $Destination"
}
finally {
    try { $word.Quit() } catch { Write-Output "QUIT_WARN $($_.Exception.Message)" }
}

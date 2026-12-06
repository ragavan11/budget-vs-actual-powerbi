<#
.SYNOPSIS
  Run a DAX query against the model that is open in Power BI Desktop.

.DESCRIPTION
  Power BI Desktop runs a local Analysis Services engine while a report is
  open. This script finds that engine's port, connects with the ADOMD.NET
  client that ships with Power BI Desktop, runs a DAX query and prints the
  result (or saves it as CSV). Used to verify the measures against
  data/processed/expected_results.csv.

.EXAMPLE
  .\scripts\query_model.ps1 -Query "EVALUATE ROW(""Actual"", [Actual Sales])"
  .\scripts\query_model.ps1 -File sql\verify_queries.dax -OutCsv data\processed\pbi_results.csv
#>
param(
    [string]$Query,
    [string]$File,
    [string]$OutCsv,
    [string]$Role       # optional: run the query as an RLS role, e.g. RM_Europe
)

$ErrorActionPreference = 'Stop'
if ($File) { $Query = Get-Content -Raw -Path $File }
if (-not $Query) { throw 'Give -Query or -File.' }

# ADOMD.NET client shipped inside Power BI Desktop (Store or MSI install)
$pbiBin = (Get-AppxPackage -Name Microsoft.MicrosoftPowerBIDesktop | Select-Object -First 1).InstallLocation
if ($pbiBin) { $pbiBin = Join-Path $pbiBin 'bin' } else { $pbiBin = 'C:\Program Files\Microsoft Power BI Desktop\bin' }
# LoadFrom (not Add-Type): some optional types in this DLL need assemblies we don't use
[void][System.Reflection.Assembly]::LoadFrom((Join-Path $pbiBin 'Microsoft.PowerBI.AdomdClient.dll'))

# Port of the local engine: the newest msmdsrv process = the report opened last
$engine = Get-Process msmdsrv -ErrorAction SilentlyContinue | Sort-Object StartTime -Descending | Select-Object -First 1
if (-not $engine) { throw 'No open Power BI Desktop model found. Open the report first.' }
$port = (Get-NetTCPConnection -OwningProcess $engine.Id -State Listen | Select-Object -First 1).LocalPort

$connStr = "Data Source=localhost:$port"
if ($Role) { $connStr += ";Roles=$Role" }
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection $connStr
$conn.Open()
# Single database in a Desktop instance
$cmd = $conn.CreateCommand()
$cmd.CommandText = $Query
$adapter = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdDataAdapter $cmd
$table = New-Object System.Data.DataTable
[void]$adapter.Fill($table)
$conn.Close()

# Friendlier column names: 'Table'[Column] / [Measure] -> Column / Measure
foreach ($c in $table.Columns) { $c.ColumnName = ($c.ColumnName -replace '^.*\[(.*)\]$', '$1') }

if ($OutCsv) {
    $table | Export-Csv -Path $OutCsv -NoTypeInformation -Encoding UTF8
    Write-Host "Saved $($table.Rows.Count) rows to $OutCsv"
} else {
    $table | Format-Table -AutoSize | Out-String -Width 250
}

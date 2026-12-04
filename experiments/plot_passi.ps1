# Render the poster figure from the recorded games using the Windows chart library.
param([string] $Results = (Join-Path $PSScriptRoot '../results/passi_v1'))
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms.DataVisualization
$games = Get-Content -LiteralPath (Join-Path $Results 'games.jsonl') -Encoding UTF8 |
    ForEach-Object { ConvertFrom-Json $_ }
$labels = [ordered]@{ nearest = 'Base vicina'; greedy = 'Greedy'; queue = 'Coda visibile';
    random = 'Casuale'; mcts = 'MCTS' }
$conditions = [ordered]@{ initial = 'F in C6'; greedy_optimum = 'F in C4' }
$chart = New-Object System.Windows.Forms.DataVisualization.Charting.Chart
try {
    $chart.Width = 1800
    $chart.Height = 940
    $chart.BackColor = 'White'
    $chart.TextAntiAliasingQuality = 'High'
    $area = $chart.ChartAreas.Add('Policies')
    $title = $chart.Titles.Add('Quante pattuglie concludono entro 20 minuti?')
    $title.Font = New-Object Drawing.Font('Segoe UI', 30, [Drawing.FontStyle]::Bold)
    $subtitle = $chart.Titles.Add('I Passi  |  Quattro pattuglie, A in C5 e B in C8')
    $subtitle.Font = New-Object Drawing.Font('Segoe UI', 18)
    $area.AxisY.Minimum = 0
    $area.AxisY.Maximum = 4
    $area.AxisY.Interval = 1
    $area.AxisY.Title = 'Pattuglie concluse per partita (media)'
    $area.AxisY.TitleFont = New-Object Drawing.Font('Segoe UI', 18)
    $area.AxisY.LabelStyle.Font = New-Object Drawing.Font('Segoe UI', 16)
    $area.AxisY.MajorGrid.LineColor = [Drawing.Color]::Gainsboro
    $area.AxisX.MajorGrid.Enabled = $false
    $area.AxisX.Interval = 1
    $area.AxisX.LabelStyle.Font = New-Object Drawing.Font('Segoe UI', 19)
    $legend = $chart.Legends.Add('Final site')
    $legend.Docking = 'Bottom'
    $legend.Alignment = 'Center'
    $legend.Font = New-Object Drawing.Font('Segoe UI', 18)
    $note = $chart.Titles.Add('Casuale e MCTS: 20 semi per disposizione. Altre politiche: una partita deterministica ciascuna.')
    $note.Docking = 'Bottom'
    $note.Font = New-Object Drawing.Font('Segoe UI', 15)
    foreach ($condition in $conditions.Keys) {
        $series = $chart.Series.Add($conditions[$condition])
        $series.ChartType = 'Column'
        $series.Color = if ($condition -eq 'initial') { '#46536A' } else { '#007F78' }
        $series.Font = New-Object Drawing.Font('Segoe UI', 16, [Drawing.FontStyle]::Bold)
        foreach ($policy in $labels.Keys) {
            $runs = @($games | Where-Object { $_.condition -eq $condition -and $_.policy -eq $policy })
            $mean = ($runs | Measure-Object -Property completed_patrols -Average).Average
            $index = $series.Points.AddY([double]$mean)
            $series.Points[$index].AxisLabel = $labels[$policy]
            $series.Points[$index].Label = $mean.ToString('0.#', [CultureInfo]::GetCultureInfo('it-IT'))
        }
    }
    $chart.SaveImage((Join-Path (Resolve-Path $Results) 'politiche-poster.png'), 'Png')
} finally {
    $chart.Dispose()
}

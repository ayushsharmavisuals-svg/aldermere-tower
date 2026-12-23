# Used by START_SITE.bat when Node.js is not installed. Shows the site; viewing requests then stay in the browser.
$root = Join-Path $PSScriptRoot 'site'; $types = @{ '.html'='text/html; charset=utf-8'; '.js'='text/javascript'; '.css'='text/css'; '.json'='application/json'; '.webp'='image/webp'; '.glb'='model/gltf-binary'; '.woff2'='font/woff2'; '.woff'='font/woff' }
$l = $null; foreach ($port in 5280..5299) { try { $l = New-Object Net.HttpListener; $l.Prefixes.Add("http://localhost:$port/"); $l.Start(); break } catch { $l = $null } }
if (-not $l) { Write-Host 'No free port was found.'; exit 1 }
Write-Host "`n  Aldermere is running at http://localhost:$port/`n  Keep this window open while you use the site. Close it to stop.`n"
if ($args -notcontains 'noopen') {
  $b = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($b) { Start-Process $b -ArgumentList '--force_high_performance_gpu', "--user-data-dir=`"$env:TEMP\aldermere-view`"", '--no-first-run', '--no-default-browser-check', '--start-maximized', "http://localhost:$port/" } else { Start-Process "http://localhost:$port/" }
}
$pool = [RunspaceFactory]::CreateRunspacePool(1, 8); $pool.Open()
$work = { param($c, $root, $types) try { $p = [Uri]::UnescapeDataString($c.Request.Url.AbsolutePath); if ($p -eq '/') { $p = '/index.html' }; $f = [IO.Path]::GetFullPath((Join-Path $root $p.TrimStart('/')))
  if ($f.StartsWith($root + '\') -and [IO.File]::Exists($f)) { $b = [IO.File]::ReadAllBytes($f); $t = $types[[IO.Path]::GetExtension($f)]; if (-not $t) { $t = 'application/octet-stream' }; $c.Response.ContentType = $t; $c.Response.ContentLength64 = $b.Length; $c.Response.OutputStream.Write($b, 0, $b.Length) } elseif ($p -eq '/api/slots') { $c.Response.StatusCode = 204 } else { $c.Response.StatusCode = 404 } } catch {} finally { try { $c.Response.Close() } catch {} } }
while ($l.IsListening) { $c = $l.GetContext(); $ps = [PowerShell]::Create(); $ps.RunspacePool = $pool; [void]$ps.AddScript($work).AddArgument($c).AddArgument($root).AddArgument($types).BeginInvoke() }

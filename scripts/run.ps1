. "$PSScriptRoot/env.ps1"
& $PyExe -m src @args
if($LASTEXITCODE){throw 'command failed'}

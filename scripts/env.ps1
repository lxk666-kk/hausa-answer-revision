$ErrorActionPreference="Stop"
$AppRoot = Split-Path $PSScriptRoot
$ProjectRoot = Split-Path $AppRoot
$LocalDir = Join-Path $ProjectRoot local
for ($dir=Get-Item -LiteralPath $PSScriptRoot; $dir; $dir=$dir.Parent) {
 if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unsafe path $dir" }
}
foreach ($folder in 'app','local','data','runs') {
 $path=Join-Path $ProjectRoot $folder
 if(Test-Path -LiteralPath $path){
  if(((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -or
    (Get-ChildItem -LiteralPath $path -Recurse -Force -Attributes ReparsePoint | Select-Object -First 1)) {throw "Link in $path"}
 }
}
$dirs=@{TEMP='tmp';TMP='tmp';TMPDIR='tmp';PIP_CACHE_DIR='cache/pip';PYTHONPYCACHEPREFIX='cache/py';MPLCONFIGDIR='cache/mpl';XDG_CACHE_HOME='cache';HF_HOME='models/hf';TORCH_HOME='models/torch';PYTHONUSERBASE='cache/user';JOBLIB_TEMP_FOLDER='tmp';XDG_CONFIG_HOME='profiles'}
foreach ($name in $dirs.Keys) {
 $path=Join-Path $LocalDir $dirs[$name]
 [IO.Directory]::CreateDirectory($path)|Out-Null
 [Environment]::SetEnvironmentVariable($name,$path,'Process')
}
$env:PYTHONNOUSERSITE=$env:PIP_DISABLE_PIP_VERSION_CHECK=$env:PYTHONUTF8='1'
$env:PYTHONPATH=$null
$env:PIP_CONFIG_FILE='NUL'
$env:PIP_TARGET=$env:PIP_PREFIX=$env:PIP_USER=$null
$env:OMP_NUM_THREADS=$env:OPENBLAS_NUM_THREADS=$env:MKL_NUM_THREADS='1'
$PyExe=Join-Path $LocalDir 'venv/Scripts/python.exe'
Set-Location -LiteralPath $AppRoot

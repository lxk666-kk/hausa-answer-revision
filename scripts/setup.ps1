. "$PSScriptRoot/env.ps1"
python -c "import tempfile,sys,os;print(sys.version,sys.executable,tempfile.gettempdir(),sys.pycache_prefix);assert sys.version_info[:2]==(3,11) and os.path.samefile(tempfile.gettempdir(),os.environ['TMP'])"
if($LASTEXITCODE){throw 'Need Python 3.11 and project temp'}
if(!(Test-Path $PyExe)){python -m venv "$LocalDir/venv"}
& $PyExe -c "import sys,site,pathlib;print(sys.prefix,site.getsitepackages()); assert pathlib.Path(sys.prefix).resolve()==pathlib.Path('../local/venv').resolve() and not site.ENABLE_USER_SITE"
if($LASTEXITCODE){throw 'venv path'}
& $PyExe -m pip install --only-binary=:all: -r requirements.lock @args
if($LASTEXITCODE){throw 'pip failed'}

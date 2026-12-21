$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 main.py @args
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python main.py @args
} else {
    throw "Python 3.12 or newer is required."
}
exit $LASTEXITCODE

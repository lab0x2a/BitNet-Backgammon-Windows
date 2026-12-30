param([switch]$DistOnly)
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python='.build\.venv\Scripts\python.exe'
    $files=@('.build/BitNet/LICENSE','.build/BitNet/3rdparty/llama.cpp/LICENSE',
    '.build/BitNet/3rdparty/llama.cpp/licenses/LICENSE-jsonhpp','.build/llvm-*/LICENSE.TXT',
    '.build/python/cpython*/LICENSE.txt','.build/python/cpython*/tcl/tk*/license.terms',
    '.build/.venv/Lib/site-packages/pyinstaller-*.dist-info/licenses/COPYING.txt')
    $(foreach($path in $files){
        $file=Get-Item $path
        if(!$file){throw "Missing $path"}
        "----- $path -----"
        Get-Content -LiteralPath $file.FullName
    }) | Set-Content -Encoding utf8 THIRD_PARTY.txt
    & $python -m PyInstaller -y --noconfirm --onefile --windowed --name BitNet-Backgammon --add-binary '.build/out/runtime/opponent.dll;.' --add-data 'board.html;.' --add-data 'THIRD_PARTY.txt;.' app.py
    if ($LASTEXITCODE) {throw 'Packaging failed'}
    if (!$DistOnly) { Copy-Item dist/BitNet-Backgammon.exe . -Force }
} finally {
    Pop-Location
}

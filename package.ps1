param([switch]$DistOnly)
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $coreHash='4a79ca2edee1cb653e419b53846bef8ab499be4cf5b6b11a13a0e8471bff5ffc'
    if ((Get-FileHash -LiteralPath bitnet_backgammon_core.py -Algorithm SHA256).Hash -ne $coreHash) {
        throw 'BitNet Backgammon Core v0.2.2 checksum mismatch'
    }
    $python='.build\.venv\Scripts\python.exe'
    $files=@('.build/BitNet/LICENSE','.build/BitNet/3rdparty/llama.cpp/LICENSE',
    '.build/BitNet/3rdparty/llama.cpp/licenses/LICENSE-jsonhpp','.build/llvm-*/LICENSE.TXT',
    '.build/python/cpython*/LICENSE.txt','.build/python/cpython*/tcl/tk*/license.terms',
    '.build/.venv/Lib/site-packages/pyinstaller-*.dist-info/licenses/COPYING.txt')
    $files+='LICENSE'
    $(
    'BitNet Backgammon Core v0.2.2 (GPLv3)'
    'https://github.com/lab0x2a/BitNet-Backgammon-Core/releases/tag/v0.2.2'
    foreach($path in $files){
        $file=Get-Item $path
        if(!$file){throw "Missing $path"}
        "----- $path -----"
        Get-Content -LiteralPath $file.FullName
    }) | Set-Content -Encoding utf8 THIRD_PARTY.txt
    & $python -m PyInstaller -y --noconfirm --onefile --windowed --exclude-module bitnet_backgammon_trainer --name BitNet-Backgammon --add-binary '.build/out/runtime/opponent.dll;.' --add-data 'board.html;.' --add-data 'THIRD_PARTY.txt;.' app.py
    if ($LASTEXITCODE) {throw 'Packaging failed'}
    if (!$DistOnly) { Copy-Item dist/BitNet-Backgammon.exe . -Force }
} finally {
    Pop-Location
}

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
    $version = [regex]::Match((Get-Content app.py -Raw), "root\.title\('BitNet Backgammon (\d+\.\d+\.\d+)'\)").Groups[1].Value
    if (!$version) { throw 'Missing product version' }
    $numbers = $version.Replace('.', ',') + ',0'
    @"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($numbers), prodvers=($numbers), mask=63, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('ProductName', 'BitNet Backgammon'),
    StringStruct('ProductVersion', '$version'),
    StringStruct('FileVersion', '$version'),
    StringStruct('FileDescription', 'BitNet Backgammon for Windows'),
    StringStruct('OriginalFilename', 'BitNet-Backgammon.exe')
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])
"@ | Set-Content -Encoding utf8 .build/version-info.txt
    & $python -m PyInstaller --version-file .build/version-info.txt -y --noconfirm --onefile --windowed --exclude-module bitnet_backgammon_trainer --name BitNet-Backgammon --add-binary '.build/out/runtime/opponent.dll;.' --add-data 'board.html;.' --add-data 'THIRD_PARTY.txt;.' app.py
    if ($LASTEXITCODE) {throw 'Packaging failed'}
    if (!$DistOnly) { Copy-Item dist/BitNet-Backgammon.exe . -Force }
} finally {
    Pop-Location
}

# Run in a clean Windows checkout on the GitHub-hosted runner.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$version = [regex]::Match((Get-Content app.py -Raw), "root\.title\('BitNet Backgammon (\d+\.\d+\.\d+)'\)").Groups[1].Value
if (!$version -or !(Select-String -Quiet -SimpleMatch "<title>BitNet Backgammon $version</title>" board.html)) {
    throw 'Desktop and board versions must match'
}
git clone --no-checkout https://github.com/microsoft/BitNet.git .build/BitNet
git -C .build/BitNet checkout 0b341e582afbf9e1011f24744b554c96a3477eb5
git -C .build/BitNet submodule update --init --recursive
if ((git -C .build/BitNet/3rdparty/llama.cpp rev-parse HEAD) -ne '390c307752ab78fd8189f359d6954c9ba1be74af') {
    throw 'Unexpected llama.cpp revision'
}
curl.exe --fail --location --retry 3 --silent --show-error https://github.com/mstorsjo/llvm-mingw/releases/download/20250114/llvm-mingw-20250114-ucrt-x86_64.zip -o .build/llvm.zip
if ((Get-FileHash .build/llvm.zip).Hash -ne '9395d95c089611e6cd728c9a07219ffc5ac706e0c719833a2f7e64a706a81541') {
    throw 'Compiler checksum mismatch'
}
tar.exe -xf .build/llvm.zip -C .build
./setup-build.ps1
./native.ps1
./package.ps1 -DistOnly
$info = (Get-Item dist/BitNet-Backgammon.exe).VersionInfo
if ($info.ProductVersion -ne $version -or $info.ProductName -ne 'BitNet Backgammon') {
    throw 'Missing or incorrect Windows version metadata'
}
"tag=v$version" >> $env:GITHUB_OUTPUT

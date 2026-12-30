$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
$previousPath=$env:Path
try {
    # The pinned fork shares the older SiLU graph with b1.58. Microsoft's 2B4T
    # config specifies relu2. Limit the fix to b1.58 and leave GGUF bytes intact.
    $graph='.build/BitNet/3rdparty/llama.cpp/src/models/bitnet.cpp'
    $source=Get-Content -LiteralPath $graph -Raw
    $original='LLM_FFN_SILU, LLM_FFN_PAR, il);'
    $corrected='model.arch == LLM_ARCH_BITNET_B158 ? LLM_FFN_RELU_SQR : LLM_FFN_SILU, LLM_FFN_PAR, il);'
    if (!$source.Contains($corrected)) {
        if (!$source.Contains($original)) {throw 'Check the pinned BitNet graph before building.'}
        $source.Replace($original,$corrected) | Set-Content -LiteralPath $graph -NoNewline -Encoding utf8NoBOM
    }
    $env:Path="$pwd\.build\.venv\Scripts;$pwd\.build\llvm-mingw-20250114-ucrt-x86_64\bin;$env:Path"
    # CMake embeds its source directory. Ignore a cache copied from another checkout.
    $cache='.build/out/CMakeCache.txt'
    $configure=@()
    if (Test-Path -LiteralPath $cache) {
        $homeLine="CMAKE_HOME_DIRECTORY:INTERNAL=$($PSScriptRoot.Replace('\','/'))"
        if ((Get-Content -LiteralPath $cache) -notcontains $homeLine) { $configure+='--fresh' }
    }
    cmake @configure -S . -B .build/out -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DGGML_OPENMP=OFF -DGGML_CCACHE=OFF -DLLAMA_CURL=OFF
    if ($LASTEXITCODE) {throw 'Configuration failed'}
    cmake --build .build/out --target opponent -j 6
    if ($LASTEXITCODE) {throw 'Build failed'}
} finally {
    $env:Path=$previousPath
    Pop-Location
}

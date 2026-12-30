$ErrorActionPreference='Stop'
$env:Path="$pwd\.build\.venv\Scripts;$pwd\.build\llvm-mingw-20250114-ucrt-x86_64\bin;$env:Path"
cmake -S . -B .build/out -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DGGML_OPENMP=OFF -DGGML_CCACHE=OFF -DLLAMA_CURL=OFF
if ($LASTEXITCODE) {throw 'Configuration failed'}
cmake --build .build/out --target opponent -j 6
if ($LASTEXITCODE) {throw 'Build failed'}

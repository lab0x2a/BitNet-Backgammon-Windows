# BitNet Backgammon V1

Single games against Microsoft BitNet b1.58 2B4T on Windows. No cube, match scoring, model training, online opponent or account.

## Install and play

The GitHub release currently provides the weights and their license. Build the Windows executable from source below or use an existing local build.

1. Use Windows 11 x64 on an Intel or AMD processor supporting AVX2, FMA, F16C and BMI2. Allow at least 2 GB free disk space and several GB of available RAM. The desktop table uses Microsoft Edge in app mode. A default modern browser can also open the local table.
2. Put **BitNet-Backgammon.exe** in a writable, preferably unsynced folder. For offline use, put [weights.dat](https://github.com/lab0x2a/BitNet-Backgammon/releases/download/weights-v1/weights.dat) alongside it. The executable contains Python, SQLite, the CPU runtime, native launcher, board and notices. No installation of development tools is needed. This local build is unsigned.
3. Double-click the executable. Leave the launcher open. It checks the file on every start. If missing, it downloads the pinned GitHub asset to a temporary file and verifies length and SHA-256 before renaming. A mismatched existing file stops startup. Move it aside and restart to fetch the correct version. The application needs no outbound connection with valid weights present. The table listens only on a random loopback port with a random URL. Use **Open in browser** for the same table. Quit from the launcher.
4. Enter a new name or select a saved player. The first use creates `name.db` beside the executable. Use one instance per folder and one active table. To transfer or back up profiles, quit first, then copy the database files. A synced folder such as OneDrive may upload files independently of the application.
5. White moves from 24 to 1. Each player rolls one opening die. Ties are rerolled and the higher roller uses both dice. Select a highlighted checker and its destination for each step. Click the lower **OFF** tray to bear off. **Undo** reverses unsubmitted steps. **Play turn** enables when all required steps are complete, including when two dice orders give the same visible path. Use **Pass turn** when blocked. Black passes automatically. Rolls use Python's OS-backed secrets module.
6. Drag **History** or use its arrows to inspect this game. Move to the right end or click **Back to game** to resume with unsubmitted moves intact. **Replay** opens the last completed game.
7. **Table talk** generates free-form replies with the recent conversation and game state. Opt into **Taunts** to let BitNet select an event-specific written line or stay silent after a hit, re-entry, double, pass, bear-off or win. The app excludes lines already used in the session and waits at least three turns between remarks. Chat can be inaccurate and never controls the board.

## Experiments

Experience mode is fixed per game. The checkbox applies to a new player, and **New game** offers another choice after a result. Reopening a profile restores any unfinished game including the pending dice. Scores are shown as human wins and losses overall and separately for each mode. Replay steps through the last completed game, or the current game if none has finished. It validates each saved sequence and uses the original dice without inference.

When enabled, up to two of the closest matching past black positions with the same dice and model are included with their actual moves and final outcomes. The search uses absolute checker-count differences across the latest 2,000 eligible black turns. Both modes record results. Disabled games do not read experience. Reset excludes all games through the current game from future retrieval and keeps scores and history. The weights never change. Improvement is an experimental question.

The game record shows mean milliseconds per move-selection call and invalid counts for this game. A turn can require several calls. SQLite tables:

- `games` records model digest, mode, opening, retrieval eligibility and winner (+1 human, -1 BitNet).
- `turns` records position, side, roll, zero-based complete sequence ID, steps and following roll.
- `calls` records ply, kind, latency, raw reply or error and validity. Chat replies are local. The visible chat clears when reopening a profile.

## Implementation

- `engine.py` generates legal paths in both orders and takes the maximum usable dice, with higher-die priority for a single play. Signed counts represent 24 points plus two bars. There is no positional evaluator.
- `inference.py` and `bridge.cpp` use the official GGUF chat format and bitnet.cpp CPU logits. Choice decoding masks tokens to the displayed letter IDs. Up to 26 complete sequences are presented at once. Larger sets are partitioned by legal step prefixes chosen by BitNet until a complete-turn menu fits. No branches are pruned by strength. Choice order follows generation order and letter bias is possible. Invalid replies get two corrective retries and then an explicit failure. A runtime error stops selection immediately. Retry preserves the roll. A forced pass is a rules action.
- `history.py` owns SQLite and replay. `game.py` coordinates turns. `app.py` serves `board.html` and starts the desktop launcher.

## Model and licensing

[Microsoft's original I2_S GGUF](https://huggingface.co/microsoft/bitnet-b1.58-2B-4T-gguf/blob/main/ggml-model-i2_s.gguf) is unchanged except for its filename. It is 1,187,801,280 bytes. SHA-256:

```
4221b252fdd5fd25e15847adfeb5ee88886506ba50b8a34548374492884c2162
```

[Weights release and MIT license](https://github.com/lab0x2a/BitNet-Backgammon/releases/tag/weights-v1). Distribute as a release asset only. The executable's Licenses button opens THIRD_PARTY.txt. See [Microsoft BitNet](https://github.com/microsoft/BitNet/tree/0b341e582afbf9e1011f24744b554c96a3477eb5) and its pinned llama.cpp fork.

## Build from source

Run in PowerShell 7 from the project directory with Git, uv and curl.exe available. Build tools require internet for initial setup.

```powershell
git clone https://github.com/microsoft/BitNet.git .build/BitNet
git -C .build/BitNet checkout 0b341e582afbf9e1011f24744b554c96a3477eb5
git -C .build/BitNet submodule update --init --recursive
curl.exe -fLsS https://github.com/mstorsjo/llvm-mingw/releases/download/20250114/llvm-mingw-20250114-ucrt-x86_64.zip -o .build/llvm.zip
tar.exe -xf .build/llvm.zip -C .build
$env:UV_PYTHON_INSTALL_DIR="$pwd\.build\python"
uv venv .build/.venv --python 3.12.11
uv pip install --python .build/.venv/Scripts/python.exe pyinstaller==6.22.3 cmake==3.31.6 ninja==1.13.2
.\native.ps1
.\.build\.venv\Scripts\python.exe -m unittest -v
.\package.ps1
```

Packaging copies the EXE to the project root. The dist folder contains the executable alone. For source execution use `.\.build\.venv\Scripts\python.exe app.py`. Use the source script with `--server` for a printed browser URL without the launcher.

## Integration test

For the board regression tests run `node --test test_board.js` with a current Node.js installation. Node is only needed for these tests. The Python tests above also check both die orders and the contextual taunt options.

```powershell
Start-Process -FilePath .\BitNet-Backgammon.exe -ArgumentList '--test-game' -WindowStyle Hidden -Wait
Get-Content test-game.log -Tail 3
```

This opt-in diagnostic runs real black inference against simulated white inputs in a temporary database and validates the final replay. It overwrites test-game.log. White's diagnostic input generator is isolated in smoke.py and is never a gameplay fallback. Actual rolls vary. Unit tests use deterministic fixtures and need no model or network.

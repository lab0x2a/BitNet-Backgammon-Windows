# BitNet Backgammon · Version 1

Play backgammon against Microsoft BitNet b1.58 2B4T on your Windows CPU. The game, opponent and table talk run locally. No account, cloud API, GPU or separate Python installation is required.

**Windows v1.3.1** is our first public Windows release signed by **Lab 0x2A, LLC**. It updates the native build to CMake 4.5.2. The game rules, dice source and model weights are unchanged. For positions with more than 26 legal first steps, BitNet chooses the starting die first so every legal sequence remains selectable. The optional trainer is excluded. The Windows app does not export training data or change model weights.

The v1.3.1 build includes [BitNet Backgammon Core v0.2.4](https://github.com/lab0x2a/BitNet-Backgammon-Core/releases/tag/v0.2.4). Choose a fixed number of games or race to a points target. The scoreboard shows the game count or the points each player still needs.

**Upgrading from an earlier version?** Quit the launcher and back up your player databases. Replace only **BitNet-Backgammon.exe** in the same folder. Keep your existing **weights.dat** and player profiles.

## Download for Windows · latest public version v1.3.1

**Verified publisher — Lab 0x2A, LLC.** The v1.3.1 executable is signed through Azure Artifact Signing and timestamped by Microsoft. To check it before running, right-click the downloaded EXE and open **Properties → Digital Signatures → Details**. Windows should report that the signature is valid.

[**Download BitNet-Backgammon.exe**](https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases/download/v1.3.1/BitNet-Backgammon.exe) · 15.4 MB

[**Download weights.dat**](https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases/download/v1.3.1/weights.dat) · 1.19 GB

[Version 1.3.1 release notes and license](https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases/tag/v1.3.1) · [SHA256SUMS.txt](https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases/download/v1.3.1/SHA256SUMS.txt)

**Requirements** — Windows 11 x64, an Intel or AMD CPU with AVX2, FMA, F16C and BMI2, at least 2 GB of free disk space and several GB of available RAM. The desktop table uses Microsoft Edge in app mode. You can also use a modern default browser.

## Install and launch

1. Create a writable folder such as `%LOCALAPPDATA%\BitNet-Backgammon`. Save **BitNet-Backgammon.exe** there. The executable is portable.
2. **For automatic setup**, run the executable while online. It downloads the model once and checks its size and SHA-256. **For offline setup**, download both files above on a connected computer and copy them into the same folder on the computer where you want to play. Keep the filenames unchanged.
3. Double-click **BitNet-Backgammon.exe** and leave the launcher open. Once the model loads, the game opens in its own window. If needed, select **Open in browser**. Use **Quit** in the launcher to close the local server.

With verified weights in place, the game works offline. The server listens only on your computer. If verification fails, close the launcher, move the incorrect `weights.dat` aside and download a fresh copy. Automatic setup uses the original `weights-v1` download address, which serves the same file as Version 1.

The optional **Donate** button beside the title opens Bluevine in a new tab only when clicked.

<details>
<summary>Verify the publisher, timestamp and downloads with PowerShell</summary>

Open PowerShell in the game folder. Check for status `Valid`, publisher `Lab 0x2A, LLC` and a Microsoft timestamp authority. Compare both hashes with the values below. If any check fails, stop before launching and follow the [security policy](SECURITY.md).

```powershell
$sig = Get-AuthenticodeSignature -LiteralPath .\BitNet-Backgammon.exe
$sig.Status
$sig.SignerCertificate.GetNameInfo("SimpleName", $false)
$sig.TimeStamperCertificate.GetNameInfo("SimpleName", $false)
Get-FileHash -Algorithm SHA256 -LiteralPath .\BitNet-Backgammon.exe, .\weights.dat | Format-List Path, Hash
```

| File | SHA-256 |
| --- | --- |
| BitNet-Backgammon.exe | `7fdc1757c90fe651f8a7c203c312c41261023a3e5e86ebf63d0a313ecdb34094` |
| weights.dat | `4221b252fdd5fd25e15847adfeb5ee88886506ba50b8a34548374492884c2162` |

</details>

## Play your first match

1. Enter a new name or select a saved player. The first use creates `name.db` beside the executable. Use one instance per folder and one active table. To transfer or back up profiles, quit first, then copy the database files. A synced folder such as OneDrive may upload files independently of the application.
2. For a new player, choose **Games per match** or **Points per match** and a positive whole-number target. The default is 3 games. An existing match resumes with its saved format and target. **Next game** continues the match and **New match** lets you change settings after the last game.
3. White moves from 24 to 1. Opening ties are rerolled and the higher roller uses both dice. Select a highlighted checker, then a highlighted point, point number or the lower **OFF** tray. Clicking an invalid destination clears the selection. The whole destination is clickable, including stacked checkers and the count. A legal landing always takes priority. Clicking a playable point outside the destinations switches your selection. Click the gap between the rows to deselect. Right-click the board to cancel a selection or reverse an unsubmitted step.
4. **Play turn** enables once every required step is complete. **Auto Play** submits the completed turn immediately and passes when blocked. It never chooses a checker for you. The dice animation shows the engine's OS-generated roll. Black's checkers move in sequence, including bar entries, hits and bear-offs. The browser's reduced-motion setting skips animations.
5. Drag **History** or use its arrows to inspect this game. Move to the right end or click **Back to game** to resume with unsubmitted moves intact. **Replay** opens the last completed game.
6. **Table talk** uses free-form text generation for messages and optional taunts. BitNet gets recent dialogue, the latest game event and relevant match context. Hits, re-entry, doubles, passes, bearing off and wins can prompt an original line. The app limits taunt frequency. You can type while BitNet thinks. Send becomes available when it finishes. Direct replies can be short. If BitNet echoes a message, it gets a fresh prompt and a second echo is suppressed. No scripted response replaces a failed generation. Chat can be inaccurate and never controls the board.

**End match** opens the next match settings. **Cancel** keeps your current position. **End and start new match** starts a fresh score and keeps completed games in your history. You cannot resume the old match. Unfinished games award no points and do not contribute to experience.

## Scoring

The winner earns points based on the losing side's position when the last checker comes off. These are [undoubled backgammon scores](https://www.bkgm.com/rules.html).

| Result | Points | Losing position |
| --- | ---: | --- |
| Single | 1 | At least one checker borne off |
| Gammon | 2 | None borne off, none on the bar or in the winner's home board |
| Backgammon | 3 | None borne off and at least one on the bar or in the winner's home board |

**Games per match** accepts even and odd game counts. Play every scheduled game. The higher total wins and equal points produce a draw. **Points per match** ends when either side reaches or exceeds the target. A gammon or backgammon counts in full, even if it takes the winner past the target. There is no doubling cube. Back up profiles before upgrading. Saved matches retain their format, target and scores when opened in v1.3.1. Use v1.1.2 or later for points matches because earlier versions interpret the target as a game count. The app replays finished games to calculate historical points and preserves pending rolls.

## Experiments

Experience mode is fixed for a match. The Windows scoreboard shows the current score and either the scheduled game count or the points target. In points matches it also shows how many points each side still needs. Experience totals remain in the local history. Replay validates each saved sequence and uses the original dice without inference.

In v1.3.1, Core looks for completed games with the same model and dice. When experience is enabled, it summarizes outcomes for moves on identical boards or events on similar boards. It uses up to 32 nearby board and move groups. BitNet still selects the move independently. Both modes record results. Disabled games do not read experience. Reset excludes all games through the current game from future retrieval and keeps scores and history. The weights never change. Improvement is an experimental question.

The game record shows mean milliseconds per move-selection call and invalid counts for this game. A turn can require several calls. SQLite tables:

- `games` records match ID, length, points, model digest, mode, opening, retrieval eligibility and winner (+1 human, -1 BitNet).
- `turns` records position, side, roll, zero-based complete sequence ID, steps and following roll.
- `retrievals` records whether a lookup supplied experience for a black turn. Existing games keep their saved results and default to training contributions off.
- `calls` records ply, kind, latency, raw reply or error and validity. Chat replies are local. The visible chat clears when reopening a profile.

## Implementation

- Windows v1.3.1 uses [BitNet Backgammon Core v0.2.4](https://github.com/lab0x2a/BitNet-Backgammon-Core/releases/tag/v0.2.4) for rules, decisions, chat prompts, match scoring, experience, replay and SQLite. The unmodified standalone `bitnet_backgammon_core.py` includes its GPLv3 license. The release comes from [Core commit 0cb1cff](https://github.com/lab0x2a/BitNet-Backgammon-Core/commit/0cb1cffa5d5c0bfea6819decb6ced29d334768bb5e3ed48e48c189b3dd0941c1). Packaging verifies SHA-256 `2883fb02bd0e107154cdbcd52e82210c4183793d51db83193ecbb09d393197c4`. No separate installation, server or network access is needed for Core.
- Core generates legal paths in both orders and takes the maximum usable dice, with higher-die priority for a single play. Signed counts represent 24 points plus two bars. There is no positional evaluator.
- `inference.py` and `bridge.cpp` use bitnet.cpp CPU logits. The bridge supplies the missing Llama 3 pre-tokenizer metadata in memory and uses the [Microsoft tokenizer's User and Assistant roles and end-of-turn separator](https://huggingface.co/microsoft/bitnet-b1.58-2B-4T/blob/main/tokenizer_config.json). Text generation uses temperature, top-k, top-p and repetition penalties. Only move selection masks tokens to legal IDs.
- Each prompt offers at most 26 choices. For larger sets BitNet selects a legal step or, if there are too many distinct first steps, a starting die. Core narrows the remaining sequences until a complete-turn menu fits. The Windows regression test checks every ID in a position with 28 first steps and 367 legal turns, including ID 366 (15/17 17/18). No branches are pruned by strength. Choice order follows generation order and letter bias is possible. Invalid replies get two corrective retries and then an explicit failure. A runtime error stops selection immediately. Retry preserves the roll. A forced pass is a rules action.
- `native.ps1` patches the pinned fork's shared feed-forward graph in the build directory to use [Microsoft's squared ReLU activation](https://huggingface.co/microsoft/bitnet-b1.58-2B-4T/blob/main/config.json) for b1.58. It leaves the downloaded model unchanged. Rebuild the DLL before packaging.
- `game.py` validates player paths, routes browser actions to Core and checks turn versions. `app.py` serves `board.html`, starts the desktop launcher and serializes requests on one worker so each SQLite connection stays on its creating thread. Existing Windows profiles use the same model identifier and database format.

## Model and licensing

[Microsoft's original I2_S GGUF](https://huggingface.co/microsoft/bitnet-b1.58-2B-4T-gguf/blob/main/ggml-model-i2_s.gguf) is unchanged except for its filename. It is 1,187,801,280 bytes. SHA-256:

```
4221b252fdd5fd25e15847adfeb5ee88886506ba50b8a34548374492884c2162
```

[Weights release and MIT license](https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases/tag/weights-v1). Distribute as a release asset only. The executable's Licenses button opens THIRD_PARTY.txt. See [Microsoft BitNet](https://github.com/microsoft/BitNet/tree/0b341e582afbf9e1011f24744b554c96a3477eb5) and its pinned llama.cpp fork.

## Code signing policy

See the [Windows release and signing guide](SIGNING.md) for the automated checks, how to verify GitHub build provenance and how signed drafts are prepared. The official v1.3.1 executable carries a Windows Authenticode signature from Lab 0x2A, LLC. Earlier public releases and standard local builds are unsigned.

## Build from source

Run in PowerShell 7 from the project directory with Git, uv and curl.exe available. Build tools require internet for initial setup.

```powershell
git clone https://github.com/microsoft/BitNet.git .build/BitNet
git -C .build/BitNet checkout 0b341e582afbf9e1011f24744b554c96a3477eb5
git -C .build/BitNet submodule update --init --recursive
curl.exe -fLsS https://github.com/mstorsjo/llvm-mingw/releases/download/20250114/llvm-mingw-20250114-ucrt-x86_64.zip -o .build/llvm.zip
tar.exe -xf .build/llvm.zip -C .build
.\setup-build.ps1
.\native.ps1
.\.build\.venv\Scripts\python.exe -m unittest -v
.\package.ps1
```

The PowerShell scripts resolve project paths from their own directory. After moving a checkout with its `.build` directory, run `setup-build.ps1` to refresh Python's generated Windows paths, then `native.ps1` to rebuild the CMake cache. Setup prefers `.build/uv.exe` when present. With Python and packages cached, set `$env:UV_OFFLINE='1'` for offline setup.

Packaging writes `dist/BitNet-Backgammon.exe` and copies it to the project root. Use `package.ps1 -DistOnly` to keep the existing root executable. The installed game always reads weights and player databases beside its executable. For source execution use `.\.build\.venv\Scripts\python.exe app.py`. Use the source script with `--server` for a printed browser URL without the launcher.

## Integration test

For the board regression tests run `node --test test_board.js` with a current Node.js installation. Node is only needed for these tests. The Python tests above also check both die orders and the contextual taunt options.

```powershell
Start-Process -FilePath .\BitNet-Backgammon.exe -ArgumentList '--test-game' -WindowStyle Hidden -Wait
Get-Content test-game.log -Tail 3
```

This opt-in diagnostic runs real black inference against simulated white inputs in a temporary database and validates the final replay. It overwrites test-game.log. White's diagnostic input generator is isolated in smoke.py and is never a gameplay fallback. Actual rolls vary. Unit tests use deterministic fixtures and need no model or network.

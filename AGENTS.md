# Repository Guidelines

本文档面向协作者与 AI Agent，规定 `Tyranor-Next-MAGES` 的架构边界、上游补丁规范、安全契约、验收标准与按改动范围检查流程。对话回复、代码注释和文档默认使用简体中文，代码标识符、命令行与 API 名保持英文原名。

相关文档：[README](README.md) · [游戏适配与排查指南](docs/porting-guide.md) · [补丁维护](engine/impacto/patches/README.md) · [宿主工程](engine/impacto/host-apk/README.md) · [调试模式](docs/debug-mode.md)

## 1. 仓库定位与边界

本仓库是 [Tyranor Next](https://github.com/SIRENA-Core/Tyranor-Next)（TYN）的 **MAGES. 引擎外置宿主**：构建输入 = 锁定的上游 [CommitteeOfZero/impacto](https://github.com/CommitteeOfZero/impacto) 提交 + 本仓库的补丁系列，产物为独立 Android APK。

| 内容 | 维护位置 |
| --- | --- |
| Intent 协议、路径与签名校验、`userconfig.toml` 合并、屏幕按键、Gradle 打包 | [`engine/impacto/host-apk/`](engine/impacto/host-apk/README.md) |
| 依赖锁定与构建配方 | `engine/impacto/source-lock.json`、`engine/impacto/host-build/` |
| 游戏配置清单与 TYN 识别规则 | `engine/impacto/profiles.json` |
| 引擎 C++ 源码、`profiles/`、`gamedefinitions.lua`、着色器与资源的兼容性改动 | [`engine/impacto/patches/`](engine/impacto/patches/README.md)（补丁系列） |
| 扫描界面、游戏库、引擎设置界面与内置兜底目录 | TYN 主仓库（本仓只读对照，不拷入主 App 源码） |

- **严禁拷入上游源码**：上游仅通过 `engine/impacto/source-lock.json` 中的 `impacto.revision` 固定提交引入，不得把上游源码副本或修改过的上游文件直接提交进本仓库。
- **宿主自有代码可直接修改**：`engine/impacto/host-apk/`、`engine/impacto/host-build/`、`engine/impacto/profiles.json`、`tools/impacto/`、`docs/`、`.github/workflows/`、`README.md`、`CHANGELOG.md` 等。能仅在宿主侧完成的需求，不轻易扩大上游补丁面。
- **数据与敏感物红线**：除文档必要截图外，不得提交游戏本体、封包、脚本、素材、存档、解包或反编译产物、私钥、keystore 或本机个人路径。

## 2. 上游补丁与同步规则

### 补丁维护与导出

1. 所有引擎兼容性改动（C++、`profiles/`、`gamedefinitions.lua`、着色器、资源）都只能存在于 [`engine/impacto/patches/`](engine/impacto/patches/README.md)。
2. 补丁在外部上游检出的线性分支（`tyn`）上以提交维护，再运行 `python -I tools/impacto/export-patches.py --source <PATCH_TREE> --branch tyn` 导出。**严禁手改** `*.patch`、`series` 或 `source-lock.json` 中的补丁 SHA-256；三者不一致时构建与 Gradle 会直接失败。
3. 构建脚本、Gradle 与 CI 强制校验上游检出恰好等于「固定提交 + 补丁系列」，多一个字节即失败，不得绕过、放宽或关闭校验。
4. 补丁不得修改 SDL3 的 Java 层（`org.libsdl.app`）与 SDL 的 JNI 命名空间（候选库检查会拒绝私有命名空间）。

### 让补丁易于跟随上游

- **优先新增文件**：新的界面类、profile、指令集放入新文件（如 `src/games/<代号>/`、`src/profile/games/<代号>/`、`profiles/<profile>/`），对上游已有文件仅做最小挂接（枚举值、`switch` 分支、`CMakeLists.txt` 列表）。
- **通用改动必须向后兼容**：新增 profile 字段设为可选且默认值保持上游原行为；按指令集或 profile 条件分支，不改变其他游戏的行为。
- 不夹带无关重构、格式化、重命名或依赖升级；构建脚本与依赖版本不放进补丁。
- **一个提交 = 一个补丁 = 一类改动**：标题使用 `tyn: <ASCII 描述>`（生成补丁文件名）。通用修复（可向上游提 PR）与仅 TYN 内容（profile 数据、`gamedefinitions.lua` 注册）分开提交，在提交正文注明「可向上游提交」或「仅 TYN」。按依赖排序：通用修复与开关 → 指令集 → profile 数据与注册。
- 提交正文写清改了什么、为什么、数据或行为来源，以及在什么设备上验证了什么。上游吸收通用修复后，在下次同步时移除对应补丁。

### 同步上游

定期把补丁系列跟到上游新提交（详细流程见 [`engine/impacto/patches/README.md`](engine/impacto/patches/README.md#同步上游升级固定提交)）：

1. 在补丁分支上 `git rebase --onto <新提交> <旧 revision> tyn` 解决冲突，丢弃上游已吸收的补丁；不为了省事改动上游逻辑来迁就旧补丁。
2. 导出前先更新 `source-lock.json` 中的 `impacto.revision`，核对 `libatrac9`、`imgui`、`magic_enum`、vcpkg、NDK 等固定项是否需同步更新。
3. 重新导出补丁系列，执行 `test-patch-series.py`、`verify-upstream.py --series-only`、`apply-patches.py`、`verify-upstream.py --patched` 与 `test-profiles.py --source`，再构建。
4. 有游戏数据的 profile 在设备上回归（标题、进游戏、存读档）；无数据的依靠下文「不依赖游戏数据的回归」。编译通过不等于兼容。
5. 同步单独成一次提交，说明新上游提交及丢弃或调整的补丁。

### 不依赖游戏数据的回归

已适配游戏的数据在本地不一定长期保留，改动共用代码时靠以下三层兜底：

- **profile 快照**：`tools/impacto/profile-snapshots/<id>.txt` 记录引擎自带 `minilua` 加载各 profile 后的顶层配置段哈希。`test-profiles.py --source <补丁后检出>`（CI 同跑）逐项比对，误伤共享 `profiles/common/*.lua` 或其他游戏布局时会立即报错。用 `python -I tools/impacto/profile-snapshot.py --source <检出> --diff-against <旧检出>` 查看具体差异；确属有意修改或新增 profile 时用 `--update` 更新快照并随补丁提交说明。
- **识别规则无歧义**：`test-profiles.py` 校验任意两个不同游戏的 `detect` 不会同时命中同一目录；新目录与已有规则重合时，为已有规则补充可选 `noneOf`。
- **C++ 行为靠结构隔离**：通用逻辑的新行为一律挂在默认保持原行为的可选 profile 字段或独立指令集分支后。确实影响全部游戏的通用改动，必须在提交正文说明受影响 profile 及理由，能测的仍须在设备上实测。

## 3. 宿主契约与安全边界

### Android 入口与沙盒

- `AndroidManifest.xml` 与编译产物严禁声明 `LAUNCHER`、`LEANBACK_LAUNCHER` 或 `MAIN` 桌面入口。
- 唯一导出入口为 `ImpactoLaunchActivity`（`exported="true"`），游戏运行窗口 `TyranorImpactoActivity` 保持 `exported="false"`、独立进程 `:game`，并在退出时终止进程，避免 SDL 进程级状态残留。
- 所有 Intent 字段按不可信输入校验：`PROFILE` 须在 `ImpactoRequest.PROFILES` 白名单内；`GAME_DIR` 须为共享存储（`/storage/`、`/sdcard/`）下的规范化路径，拒绝 `.`、`..`、NUL 及其他应用的 `Android/data`、`Android/obb`；`GAME_KEY` 由宿主按 `SHA-256(profile + NUL + dir)` 前 12 字节重算，不符即拒绝；`TITLE` 限 200 字符、`SETTINGS` 限 2048 字符，未知或非法设置字段忽略。
- 数据根固定在内部私有目录 `files/games/<gameKey>/`（外部存储为 FUSE 不支持符号链接），其中创建指向游戏目录的 `gamedata/<profile>` 符号链接（遇真实文件/目录时拒绝替换）和指向存档目录的 `saves/<profile>` 符号链接（旧的真实目录先迁移）；`:game` 运行期间不改写 `userconfig.toml`。
- 存档默认写入 `<游戏根目录>/savedata/MAGES/<profile>/`（`ImpactoSaveDir`），不得改写该目录以外的原版存档；路径经符号链接跳出游戏目录时拒绝使用。迁移只在 `:game` 进程启动引擎之前执行，只补缺失文件、校验后才换链接，旧数据改名留作备份；写不了时回退到私有目录并提示用户。新增 profile 的存档路径必须位于 `RootSavesDir/<profile>/` 下，否则同步更新 `ImpactoSaveDir.engineSaveDir`。

### 与 Tyranor Next 的契约：`profiles.json`

`engine/impacto/profiles.json` 同时充当宿主白名单与 TYN 扫描规则，打包时原样写入 `assets/tyn/profiles.json`（`stageImpactoAssets`，发布工作流校验逐字节一致）：

- **新增 profile 同步写 `detect`**：`allOf` 按引擎实际打开路径写、**精确大小写**、相对游戏根目录、最多一层子目录、不含 `.`／`..`／空段；语言变体用 `variantOf` 归组并在 `textArchive` 指定必存文本包；同步更新 `ImpactoRequest.PROFILES`。
- **`unsupportedLayouts`**：列「像 MAGES. 但未完整命中任何 profile」的目录（不区分大小写），每条至少两个档案（避免单个通用 CRI 档名误收其他引擎游戏），第二层条目必须是文件；`tryProfile` 须指向同代引擎、同封装格式中最接近的已有 profile。
- **严格向后兼容**：已发布 TYN 会读取该文件，遇到不合格式的内容会整份丢弃并退回内置目录表。只加可选字段，不改既有字段的含义与类型。
- 改动后运行 `python -I tools/impacto/test-profiles.py`；主应用仓库的 `tools/impacto/check-game-catalog.py --host-profiles` 用于核对主应用内置目录表中的 Windows／Steam 条目。

### 编码与换行

- 全仓库文本使用 UTF-8（无 BOM）和 LF 行尾（见 `.gitattributes`）；`engine/impacto/patches/` 关闭换行转换（`-text`），禁止规范化补丁字节。

## 4. 兼容性与验收原则

适配、修复与验收实操步骤见 [`docs/porting-guide.md`](docs/porting-guide.md)。

### 验收要求

1. **确认游戏版本**：分别记录发行渠道、平台、版本或构建号、语言、汉化组与补丁版本、可执行文件哈希及关键档案。仅加载资源、跑通 Lua 或进入标题画面，只证明对应步骤可用；未在宿主上实测的版本与上游 profile 一律标为「未验证」。
2. **列出原版适用功能**：从标题与各级菜单起，逐项列出对话、日志、系统菜单、设置、帮助、百科、确认框、存读档、鉴赏及剧情专属玩法（含对分支和结局的影响）；原版没有的功能标为「不适用」。
3. **逐项对照原版**：使用同版本游戏数据按相同顺序操作，核对图集取图、布局、遮罩、层序、字体与字宽换行、译文、动画/音效/视频时机、热区内外边界、焦点与返回，以及脚本变量与标志位变化。
4. **验证保存与恢复**：通过游戏菜单存档，彻底结束进程并冷重启后读档，核对剧情进度、专属玩法状态、设置与解锁保留；另行测试并记录原版存档能否导入。
5. **记录证据与双布局验证**：记录原版、宿主与 TYN 版本、设备/系统、模拟器或真机、手机与平板布局及复现步骤、截图/录像、日志和待测范围。自动检查用于防回归，适配等级必须以设备上**关闭调试模式**后的正常游玩结果为依据。

### 复用、例外与判定词

- 复用上游或其他游戏实现前，先核对目标版本的图集、脚本指令参数、输入与状态变化，优先查素材、脚本和原版录像，无法解释时再分析原程序，并在 profile 或补丁中注明关键数值来源。
- 单项结论统一使用五词：**`一致`** / **`平台例外`**（Android 不适用项，如固定窗口模式，须说明原因与玩家影响） / **`缺陷`**（缺素材、替代菜单、热区偏移、动画缺失、触屏返回失效等，须附复现步骤） / **`未验证`**（注明待测范围） / **`不适用`**。

### 适配等级（四级定义）

与 [`README.md`](README.md#支持的游戏) 保持完全一致：

- **未验证**：缺少该版本在 Android 宿主上的运行与实测记录（上游自带配置或仅桌面端通过均属此类）。
- **实验**：仅在 Android 宿主上验证了识别、资源加载、启动或进入标题画面。
- **部分**：可以重复完成已记录的游戏内游玩流程，但仍有适用组件、路线、语言形态、机型或操作缺失、与原版不符或未验证。
- **完整**：在声明的版本、语言和设备范围内，所有适用组件均已逐项对照原版并关闭调试模式验证通过，包含影响结局的专属玩法与冷重启读档恢复；须列明平台例外、测试设备与语言范围。

历史文档中的「已适配」以当时的测试记录为准，不倒改历史记录，也不在缺乏新证据时越级抬高当前支持等级。

### 调试模式要点

适配与排查时启用 `SETTINGS` 中的 `"debugMode": true`（补丁 0053，三指同按打开菜单，详见 [`docs/debug-mode.md`](docs/debug-mode.md)），用加速、强制快进、按句回退、跨启动保存状态、`debug-cmd.txt` 自动命令与「Debug Editer」快速定位问题。注意：调试快照不含音效与正在播放的语音；改动 `Sc3VmThread` 大小后旧 `debug-states.bin` 会被忽略；**提交与定级前必须在关闭调试模式的正常流程中复测确认**。

## 5. 仓库导航

- `engine/impacto/source-lock.json`：上游固定提交、补丁 SHA-256 及依赖/工具链版本锁定。
- `engine/impacto/patches/`：补丁系列与维护流程（见 [`patches/README.md`](engine/impacto/patches/README.md)）。
- `engine/impacto/host-apk/`：宿主 APK 源码、资源、Gradle 与 JVM 单测（见 [`host-apk/README.md`](engine/impacto/host-apk/README.md)）。
- `engine/impacto/host-build/`：上游构建与依赖锁定 CMake 配置。
- `engine/impacto/profiles.json`：可启动 profile 清单与 TYN 识别规则（打入 `assets/tyn/profiles.json`）。
- `tools/impacto/`：补丁导出/应用、上游校验、`test-*.py`、profile 快照、开发/正式构建脚本；`tools/impacto/sg0/` 存放 S;G0 原版界面 Ghidra 反编译机械翻译脚本与修正表（生成文件不手改，修正写入 `phone_fixes.py`）；`tools/impacto/noah/` 存放 CHAOS;HEAD NOAH 的脚本检查与界面机械翻译工具（修正写入 `ui_fixes.py`）；`tools/impacto/mo6tw-pc/` 与 `tools/impacto/sghd/` 存放对应游戏工具。
- `docs/`：活跃指南（`porting-guide.md`、`debug-mode.md`）与单作适配记录（`steins-gate-steam-sghd.md`、`steins-gate-0-steam.md`、`chaos-head-noah-steam.md`）。
- `.github/workflows/`：`impacto-host-tools.yml`（工具/补丁/快照 CI）、`impacto-host-release.yml`（正式签名发布）。

## 6. 按改动范围检查与交付

所有命令在仓库根目录执行，退出码均须为 `0`，未运行的检查须说明原因。

| 改动范围 | 必做检查 |
| --- | --- |
| 仅改文档 | 核对相对路径、标题锚点与示例参数，运行 `git diff --check` 与 `git diff --cached --check` |
| 只改 `profiles.json` 识别规则 | `python -I tools/impacto/test-profiles.py`；在设备上用 TYN 扫描目标目录与易混淆目录并启动验证 |
| 改宿主 Java / 清单 / 资源（`host-apk/`） | `check-host-manifest.py`、`test-check-host-manifest.py`、Gradle JVM 单测（`-PimpactoHostOnly=true`）；涉及运行行为时构建 APK 并在设备上验证 |
| 改 `tools/impacto/` 或工作流 | 运行全套 Python 工具测试、Shell 语法检查与 CMake 依赖锁定检查（对齐 `impacto-host-tools.yml`） |
| 改补丁系列或同步上游 | 导出补丁 → 全套静态与补丁测试 → 干净检出应用补丁并校验 → `test-profiles.py --source`（含快照比对）→ 构建 APK 并在设备上做手机/平板回归 |

### 标准校验命令

```bash
# 1. 静态、Manifest、补丁系列与工具测试（无需上游克隆）
python -I tools/impacto/check-host-manifest.py
python -I tools/impacto/test-check-host-manifest.py
python -I tools/impacto/test-upstream-integrity.py
python -I tools/impacto/test-patch-series.py
python -I tools/impacto/test-git-environment.py
python -I tools/impacto/test-build-preflight.py
python -I tools/impacto/test-stage-upstream.py
python -I tools/impacto/verify-upstream.py --series-only
python -I tools/impacto/test-profiles.py

# 2. 干净上游检出上的补丁重放与 profile 快照比对
python -I tools/impacto/apply-patches.py --source "$VERIFY_TREE"
python -I tools/impacto/verify-upstream.py --patched --source "$VERIFY_TREE"
python -I tools/impacto/test-profiles.py --source "$VERIFY_TREE"

# 3. 宿主 JVM 单测（无需编译 libimpacto.so）
./gradlew -p engine/impacto/host-apk :app:testDebugUnitTest \
  -PimpactoSource="$VERIFY_TREE" -PimpactoHostOnly=true
```

### 提交与交付规则

- 提交信息使用小写英文类型前缀（`feat:`、`fix:`、`docs:`、`build:`、`chore:` 等），一次提交聚焦一类改动。
- 功能或兼容性变更同步更新 `CHANGELOG.md`、相关 `docs/` 与 `profiles.json`；`README.md` 只保留玩家入口、契约与当前支持结论，验证过程与细节写入 `CHANGELOG.md` 或 `docs/`。
- 交付汇报写明改动内容、依据、已跑检查与结果、未验证范围及遗留风险。
- 除用户明确授权外，不得擅自 `git push`、提 PR、合并或发版；正式发布统一走 `impacto-host-release.yml` 并始终使用同一把签名密钥。

# MAGES. 游戏适配与排查指南

[README 支持范围](../README.md#支持的游戏) · [仓库规范](../AGENTS.md#4-兼容性与验收原则) · [补丁维护](../engine/impacto/patches/README.md) · [宿主工程](../engine/impacto/host-apk/README.md) · [调试模式](debug-mode.md)

## 按改动选择步骤

动手前先确认游戏版本和目标操作，并在 [`profiles.json`](../engine/impacto/profiles.json)、`engine/impacto/patches/series` 与已应用补丁的 impacto 源码中查找既有实现。先用最少的操作复现问题，记录原版与宿主首次出现差异的位置，再按改动类型选择步骤；涉及多类改动时合并检查项，共用同一份构建产物与验收记录。

| 改动类型 | 必做步骤 | 可省略的工作 |
| --- | --- | --- |
| 只改已有配置的目录识别规则 | 按第 3 节检查目录规则，按第 4 节打包并在 TYN 中验证目标目录与易混淆目录、启动目标游戏 | 不改引擎时无需导出补丁、更新配置快照或重新编译相同的引擎库 |
| 小幅修正已有 profile 的布局或文字 | 按第 1 节对照出错位置，按第 3 节导出并检查补丁，按第 4 节验证该界面及受影响的入口和返回操作 | 已有图集和脚本足以确定差异时，无需重新解包或反编译 |
| 补充原版组件 | 按第 1、2 节核对入口、绘制、操作和状态，再按第 3、4 节检查补丁和相关流程 | 仅在现有实现无法解释差异时分析原程序；未改生成逻辑或输入时无需重新生成 |
| 新增游戏 | 从第 1 节列出全部适用功能，按第 2 节判断可复用范围，完成第 3 节补丁、注册与快照检查，再按第 4 节逐项验收 | 无需运行其他游戏专用的生成脚本 |
| 同步上游或修宿主契约 | 按第 3 节跑通补丁重放、快照与单测，按第 4 节构建并回归受影响流程 | 不改引擎补丁时无需重新导出 `patches/` |

各类改动均须执行[`AGENTS.md`](../AGENTS.md#6-按改动范围检查与交付)中对应范围的检查。局部验证只能说明本次改动的效果，不能据此提高整部游戏的适配等级。

## 1. 确认游戏版本与原版表现

记录发行渠道、平台、版本或构建号、语言、汉化组名与补丁版本、可执行文件的 SHA-256 以及主要资源包名称；原版和汉化版分别记录，查不到版本号或汉化组时保留哈希并写明「未登记」。游戏本体、解包结果、存档和反编译输出仅保存在本地，不得提交。

在原版和宿主中使用同一版本的游戏数据，按相同操作顺序打开目标界面（新游戏尚未启动时先记录原版表现，宿主可运行后再对照）：

1. 记录起始存档、路线、剧本标签和输入顺序。按[验收要求](../AGENTS.md#验收要求)列出全部适用项目，包含剧情触发的视频、分歧及返回和退出流程；原版没有的功能标为「不适用」。
2. 等画面稳定后截图；动画从进入到结束连续录制，标明播放条件和起止帧。记录界面何时出现、何时响应输入，并核对脚本指令、变量和标志位。
3. 在游戏缩放前的逻辑画布坐标系中，记录素材在图集中的取图范围、画布目标位置、裁切范围和遮罩顺序。点击热区内外与边缘，检查焦点、禁用态和返回后的界面，确认一次点击只生效一次且剧情按预期分支推进。

### 按需提取资源

先检查已有素材和脚本，仅在缺少对应数据时提取条目。以下命令从宿主仓库根目录在 WSL 或 Linux shell 运行；将 `GAME` 设为游戏目录，`WORK` 设为仓库外的本地可写目录。以下示例适用于 MPK v2 格式：先列出资源包条目，再将 `ENTRY` 设为完整条目名执行第三条命令。

```sh
python -I tools/impacto/sghd/mpk_tool.py ls "$GAME/USRDIR/system.mpk"
python -I tools/impacto/sghd/mpk_tool.py ls "$GAME/USRDIR/script.mpk"
python -I tools/impacto/sghd/mpk_tool.py x "$GAME/USRDIR/system.mpk" "$ENTRY" "$WORK/asset.bin"
```

检查 `$WORK/asset.bin` 是否为目标素材；提取剧本时将第三条命令的资源包改为 `script.mpk` 并更换条目名与输出文件名。其他封装格式须先确认结构。排版问题需同时核对字体图集和脚本，参见 [SG 字宽生成工具](steins-gate-steam-sghd.md#复现工具)和 [MO6TW PC 的 CPK、字体及菜单生成说明](../tools/impacto/mo6tw-pc/README.md)。

## 2. 区分层次与对照原版实现

动手前先判断问题落在哪一层，避免改错位置：

| 层次 | 所在位置 | 负责内容 | 修改原则 |
| --- | --- | --- | --- |
| 上游 impacto 核心 | 锁定上游（不在本仓直接改） | 通用渲染、VM、音频、上游自带 profile | 通用问题优先向上游提 PR，必要时在补丁分支以向后兼容方式修复 |
| 引擎补丁系列 | `engine/impacto/patches/` | 新指令集、原版 UI 类、游戏 profile、调试模式、通用兼容修复 | 优先新增文件、最小挂接；通用修复与仅 TYN 数据分开提交 |
| 宿主 APK | `engine/impacto/host-apk/` | Intent 校验、权限、内部数据根与符号链接、`userconfig.toml` 合并、屏幕按键 | 仅做启动桥接、设置注入与通用输入叠加层，不写单游戏特例 |
| TYN 识别与入口 | `engine/impacto/profiles.json`（及 TYN 主仓） | 目录规则、`unsupportedLayouts`、主应用扫描与卡片启动 | 只做向后兼容变更；主应用侧规则问题记录后交主仓处理 |

检查固定版本的上游源码和现有补丁是否已支持目标指令、菜单、存档格式和绘制方式，逐项比较输入和状态变化；若调整配置已与原版一致，直接进入第 3 节。

- *STEINS;GATE*（SG）Steam 版的脚本变量和菜单流程与 MO6TW 匹配，可复用其系统菜单类，仍须按 SG 原版补充滑入动画、焦点文字动画、图集和热区。
- MO6TW PC 部分菜单由 PS3 布局放大 1.5 倍生成；若 PC 图集重新排列过，应从 PC 版重新测量取图位置。
- *STEINS;GATE 0*（SG0）与 SG 同代引擎，但手机功能改为 RINE 与 Amadeus，须重新核对指令、输入和状态。

### 实操案例：验证 SG0 序章中真由理的 RINE 对话

以下地址和生成脚本仅适用于本例所用的 Steam 版 `Game.exe`，使用同版本 `USRDIR/system.mpk` 与 `USRDIR/script.mpk`。先从 `engine/impacto/patches/series` 找到手机和存档补丁；回复逻辑手写在 `src/games/sg0/phonerine.cpp`，输入、绘制、排版和标志位在同目录的 `phoneshim.cpp`。

1. **打开手机**：剧本通过 `10:37` 控制手机，`01:0D MesMain` 在等待玩家输入时置位标志 `1611`。分别在等待前后点击按钮内外，并测试鼠标中键。原版消息窗输入函数 `0x489d40` 使用 `0x475860` 的 6／10 号热区，点击按钮或按中键对应 `PADcustom[22]`。核对 `1920×1080` 逻辑画布中的按钮和热区，再对照缩放后的触摸位置。
2. **选择并发送回复**：核对 `10:37` 的 `0A` 模式给出的会话标签。原版函数 `0x477040` 读取候选回复，`0x476d50` 在确认后推进一条消息。对照剧本载入的手机图集和点击区域表，检查箭头、候选文字、发送、滚动和返回；逐帧比较开始等待、打开手机、切换回复、发送和关闭时机。操作手机时背景剧情应保持等待，关闭后能继续下一句。
3. **验证状态恢复**：等待回复时保存调试状态便于复测，再通过游戏菜单执行 SAVE／LOAD，核对正式存档中额外写入的 `0x3ee0` 字节手机状态。彻底退出并重启游戏，从标题读取同一存档槽，确认对话位置与手机状态均已恢复；另行记录原版存档能否导入。

### 按需重新生成 SG0 手机模块

若差异仅在手写逻辑中，直接修正对应文件。只有素材、脚本和运行记录无法解释行为时，才用 Ghidra 检查同版程序（手机模块地址范围 `0x46b600..0x478000`）。需要修正生成结果时，先按第 3 节准备 `PATCH_TREE` 并确认存在 `src/games/sg0`。

在 Ghidra 导入分析该 EXE，将 `tools/impacto/sg0/ghidra` 设为脚本目录，按[重新生成步骤](../tools/impacto/sg0/README.md#重新生成)中的完整地址范围运行 `DumpRange.java` 和 `DumpData.java`，把 `all.c` 与 `data.txt` 输出到 `$WORK`（同版分析未变时可复用）。安装 Capstone 后，依次生成访问宽度 `access.txt` 并按 `phone_skip.txt` 排除项翻译为 C++：

```sh
python tools/impacto/sg0/access_sizes.py "$GAME/Game.exe" "$WORK/all.c" "$WORK/access.txt"
python tools/impacto/sg0/translate_phone.py "$WORK/all.c" "$WORK/data.txt" \
  "$GAME/Game.exe" "$PATCH_TREE/src/games/sg0/phonecode.cpp" \
  $(cat tools/impacto/sg0/phone_skip.txt)
```

核对生成的 `src/games/sg0/phonecode.cpp` 与 `phoneglobals.h`。若访问宽度、类型或表达式有误，对照原指令将修正写入 `phone_fixes.py`（不手改生成文件），修改修正表后重跑翻译命令即可。检查差异后随改动一起编译。更多函数和已知限制见 [SG0 适配记录](steins-gate-0-steam.md)。

## 3. 检查识别规则、补丁导出与无设备回归

### 注册配置与检查目录规则

新增游戏时，在 [`profiles.json`](../engine/impacto/profiles.json) 和 [`ImpactoRequest.PROFILES`](../engine/impacto/host-apk/app/src/main/java/com/tyranor/next/impacto/ImpactoRequest.java) 中登记同一 ID；只调整已有 ID 识别条件时仅改对应目录规则。

1. 将游戏实际需要的文件或目录写入 `detect.allOf`（相对游戏根目录、**精确大小写**、最多一层子目录）。语言变体用 `variantOf` 归组，并在 `textArchive` 指定该语言的文本资源包。
2. 检查易混淆目录：例如 SG0 比 SG 多 `USRDIR/mpk_bg.lst`，因此在 `sg-pc` 的 `noneOf` 中排除该文件。按[`AGENTS.md`](../AGENTS.md#与-tyranor-next-的契约profilesjson)设置 `unsupportedLayouts` 与 `tryProfile`（仅作暂不支持提示与试运行入口）。
3. 只改识别规则时运行 `python -I tools/impacto/test-profiles.py` 检查格式、路径和跨游戏冲突；同步改引擎补丁时直接运行下文带 `--source` 的命令。静态检查通过后，仍须按第 4 节确认 TYN 实际选中的配置。

### 导出并核验补丁

从 `engine/impacto/source-lock.json` 读取 `impacto.revision`，准备两个**位于本仓库之外**的独立 impacto 目录：

- `PATCH_TREE`：开发目录，维护基于固定提交的线性 `tyn` 分支（首次准备时从固定提交建分支并按 `series` 顺序 `git am`）。新增游戏时添加 `profiles/<id>/game.lua` 并在 `gamedefinitions.lua` 注册；每类改动单独提交，标题为 `tyn: <ASCII 描述>`。
- `VERIFY_TREE`：干净的固定提交副本（或恰好等于本次补丁系列的检出），仅用于验证导出与重放，不在其中开发。

从宿主仓库根目录依次运行，任何一步失败立即停止并修复：

```sh
python -I tools/impacto/export-patches.py --source "$PATCH_TREE" --branch tyn
python -I tools/impacto/test-patch-series.py
python -I tools/impacto/verify-upstream.py --series-only
python -I tools/impacto/apply-patches.py --source "$VERIFY_TREE"
python -I tools/impacto/verify-upstream.py --patched --source "$VERIFY_TREE"
```

### 比对配置快照与宿主单测

配置快照用引擎自带 `minilua` 记录各配置段哈希，需要可用 C 编译器（`cc`、`gcc` 或 `clang`）。已有配置有意改动时，先用 `--diff-against "$OLD_TREE"` 核对差异，确认无误再 `--update` 并随补丁提交；预期配置不变时只执行第二条命令：

```sh
python -I tools/impacto/profile-snapshot.py --source "$VERIFY_TREE" --diff-against "$OLD_TREE" "$PROFILE_ID"
python -I tools/impacto/profile-snapshot.py --source "$VERIFY_TREE" --update "$PROFILE_ID"
python -I tools/impacto/test-profiles.py --source "$VERIFY_TREE"
```

新增配置或修改宿主契约时，运行宿主 JVM 单测（无需编译引擎库），核对 `ImpactoRequest.PROFILES`、设置合并与路径规则：

```sh
./gradlew -p engine/impacto/host-apk :app:testDebugUnitTest \
  -PimpactoSource="$VERIFY_TREE" -PimpactoHostOnly=true
```

确认注册和快照测试确实执行且通过（缺 `--source` 会跳过源码检查，缺 C 编译器会跳过快照检查）。快照无法覆盖 C++ 运行行为，须按[无游戏数据回归规则](../AGENTS.md#不依赖游戏数据的回归)审查受影响路径，并跑完 [`AGENTS.md`](../AGENTS.md#6-按改动范围检查与交付) 中与改动相关的 `tools/impacto/test-*.py`。

## 4. 构建宿主并在 TYN 中验收

### 构建调试版宿主

按[宿主构建说明](../engine/impacto/host-apk/README.md#构建)准备 Python 3、JDK 17、Android SDK（compileSdk 36）和与 `source-lock.json` 匹配的 Linux NDK。在 Linux 或 WSL 中导出 `ANDROID_NDK_HOME`、`IMPACTO_DEV_ROOT`（独立开发构建根）和 `IMPACTO_DEV_SEED`（已有源码与依赖缓存），**切勿将开发分支放在 `IMPACTO_DEV_ROOT` 内**（脚本会重置不匹配的源码）。

引擎有改动或尚无匹配引擎库时先跑 `dev-build.sh`；已有与当前补丁和工具链匹配的开发产物时只需跑 Gradle（开发产物必须加 `-PimpactoDevCandidate=true`）：

```sh
bash tools/impacto/dev-build.sh
./gradlew -p engine/impacto/host-apk :app:assembleDebug \
  -PimpactoSource="$IMPACTO_DEV_ROOT/source" \
  -PimpactoCandidate="$IMPACTO_DEV_ROOT/candidate" \
  -PimpactoDevCandidate=true -PimpactoNdk="$ANDROID_NDK_HOME"
```

从生成的调试 APK 中提取 `assets/tyn/profiles.json`，与仓库的 `engine/impacto/profiles.json` 逐字节比对一致后再安装。仅切换调试模式或复测场景时无需重新打包。

### 在 TYN 中扫描、定位和验收

1. **TYN 扫描与启动**：在 TYN 中添加目标目录并扫描，确认仅命中预期游戏与语言配置；同时扫描易混淆目录确认无误识别。从扫描卡片启动游戏，首次启动授予「所有文件访问」权限，确认进入标题和游戏。
2. **手机与平板双布局验证**：在 MuMu 模拟器（或指定设备）上分别验证手机与平板两种布局（单实例测试时临时调整 `wm size` / `wm density`，测完务必执行 `wm size reset` 与 `wm density reset` 复原），分别留证确认显示缩放、黑边、屏幕按键与热区均无偏移。
3. **借助调试模式快速定位**：按[调试模式说明](debug-mode.md)开启 `debugMode`，用快进、回退、保存状态、剧本跳转或 `debug-cmd.txt` 快速到达目标场景。到达后关掉强制快进并将速度调回 x1，暂停逐帧检查动画起止、遮罩与输入时机，记录剧本名、检查点、指令与标志位（SG0 可查 `SG0 phone:` 日志）。
4. **关闭调试模式正常复测**：关闭 `debugMode` 后从 TYN 重新启动，用正常输入完整复现目标操作，按第 1 节原版记录逐项核对；涉及存档时通过游戏菜单保存、彻底结束 `:game` 进程并冷重启读档。确认无误后填写第 6 节证据清单，再更新 `README.md`、`CHANGELOG.md` 与对应单作适配记录。

直接发送 Intent 仅用于隔离 TYN 扫描问题与宿主启动问题，**不能替代从 TYN 扫描卡片启动的验收**（传多字段 JSON 时在设备端套单引号，防止 shell 花括号展开）：

```sh
adb -s <serial> shell am start \
  -n com.tyranor.next.impacto/.ImpactoLaunchActivity \
  -a com.tyranor.next.impacto.action.RUN \
  --es com.tyranor.next.impacto.extra.GAME_DIR /storage/emulated/0/Games/SG0 \
  --es com.tyranor.next.impacto.extra.PROFILE sg0-pc \
  --es com.tyranor.next.impacto.extra.GAME_KEY <24位小写hex> \
  --es com.tyranor.next.impacto.extra.SETTINGS "'{\"debugMode\":true}'"
```

## 5. 常见问题定位顺序与停止条件

按表从左到右逐项排查，找到第一处差异后先修正并复测。

| 现象 | 依次检查 |
| --- | --- |
| 扫描未识别或误识别 | 核对根目录路径与文件名**精确大小写**；检查 `detect.allOf`、语言包 `textArchive`、`noneOf` 及跨游戏冲突；比对已安装 APK 内的 `assets/tyn/profiles.json` 与 TYN 是否支持对应字段（SG0 需要 `noneOf`）。 |
| 已识别但启动失败 | 核对 `GAME_DIR`（共享存储规范路径、非其他应用 `Android/data` / `obb`）、`PROFILE` 白名单、`GAME_KEY` 重算与「所有文件访问」权限；查 logcat 中首次失败的资源挂载或 Lua 加载操作，再检查对应文件。 |
| 触控位置偏移或热区失效 | 在画面中心与四角分别点击，核对显示区域、黑边与缩放比例并换算到逻辑画布；区分是屏幕按键面板遮挡还是游戏内单按钮绘制位置、热区与上层遮罩错误。 |
| 画面纹理异常或视频/音频异常 | 核对 `GL_RENDERER` / `GL_MAX_TEXTURE_SIZE` 日志与着色器精度；Bink 1/2 问题对比 `videoPlayback` 开关与 `SW_MOVIEFRAME` / `SF_MOVIEPLAY` 标志。 |
| 读档后状态丢失 | 确认使用同一 profile 与存档槽；依次对比保存前、立即读档后与彻底结束进程冷重启读档后的状态；检查写入字段、读取顺序、读档后初始化逻辑及后台落盘时机。调试快照恢复不能替代正式读档。 |

### 停止条件

- 原问题消失、受影响流程（关闭调试模式）与规定回归检查全部通过后，停止扩大排查范围。
- 缺少同版本游戏数据、原版对照条件或设备时停止对应测试，明确标为「未验证」并注明缺少的条件，不凭猜测填补结论或越级定级。
- 同一原因连续失败两次时停止重复尝试，整理首个错误日志、已试办法与可选方案。

## 6. 验收证据清单

每组游戏版本与测试环境填写一份；复用既有记录时注明出处，仅补充本次操作与结果。

```markdown
### 版本与环境
- 游戏版本：（中文 / 英文 / 日文三语名、发行渠道／平台／版本、语言或汉化组与补丁版本、EXE SHA-256、关键档案）
- 测试环境：（TYN 版本、宿主版本与提交、上游提交、设备型号／Android 版本、MuMu 模拟器或真机、手机／平板布局尺寸与输入方式）
- 扫描与启动：（目录规则、命中 profile、易混淆目录结果、从 TYN 扫描卡片进游戏的证据）

### 逐项对照
| 组件与操作 | 原版来源与复现步骤 | 宿主实测与证据位置 | 结论与影响 |
| --- | --- | --- | --- |
| （标题／对话框／系统菜单／设置／存档／专属玩法／音视频等） | （图集、脚本、函数或帧区间） | （剧本／检查点、手机与平板截图／录像或日志） | （一致 / 平台例外 / 缺陷 / 未验证 / 不适用） |

### 持久化、回归与结论
- 持久化：（保存槽、立即读档与冷重启读档、路线／玩法状态、设置、解锁、原版存档导入范围）
- 无设备回归：（补丁完整性、profile 快照变化、宿主单测、APK `assets/tyn/profiles.json` 核对）
- 关闭调试后的正常流程：（实际操作顺序与结果）
- 最终适配等级：（未验证 / 实验 / 部分 / 完整；列明适用版本、平台例外、缺陷与未测范围）
```

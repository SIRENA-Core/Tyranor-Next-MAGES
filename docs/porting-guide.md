# MAGES. 游戏适配指南

[README 的支持范围](../README.md#支持的游戏) · [仓库规范](../AGENTS.md#兼容性工作的原则) · [补丁维护](../engine/impacto/patches/README.md) · [调试模式](debug-mode.md)

## 按改动选择步骤

先确认游戏版本和要验证的操作。在 [游戏配置列表](../engine/impacto/profiles.json)、`engine/impacto/patches/series` 和已应用补丁的 impacto 源码中查找现有实现。游戏配置（profile）决定引擎如何加载和运行游戏。先用最少的操作复现问题，记录原版与宿主首次出现差异的位置，再选择下表中的步骤。涉及多类改动时，合并检查项，共用同一份构建产物和测试记录。

| 改动 | 必做步骤 | 可省略的工作 |
| --- | --- | --- |
| 只改已有配置的目录识别规则 | 按第 3 节检查目录规则，按第 4 节打包并在 TYN 中验证目标目录和易混淆目录，启动目标游戏 | 不改引擎时无需导出补丁、更新配置快照或重新编译相同的引擎库 |
| 小幅修正已有 profile 的布局或文字 | 按第 1 节对照出错位置，按第 3 节导出并检查补丁，按第 4 节验证该界面及受影响的入口和返回操作 | 已有图集和脚本足以确定差异时，无需重新解包或反编译 |
| 补充原版组件 | 按第 1、2 节核对入口、绘制、操作和状态，再按第 3、4 节检查补丁和相关流程 | 仅在现有实现无法解释差异时分析原程序。未改生成逻辑或输入时无需重新生成 |
| 新增游戏 | 从第 1 节列出全部适用功能，按第 2 节判断可复用范围，完成第 3 节的补丁、注册和快照检查，再按第 4 节逐项验收 | 无需运行其他游戏专用的生成脚本 |

各类改动均须执行[仓库规定的检查](../AGENTS.md#检查与提交)。局部验证只能说明本次改动的效果，不能据此提高整部游戏的适配等级。

## 1. 确认游戏版本，记录原版表现

记录发行渠道、平台、版本或构建号、语言、汉化补丁版本、可执行文件的 SHA-256 和主要资源包名称。原版和汉化版分别记录。查不到版本号时，保留哈希和已确认的信息。游戏文件、解包结果、存档和反编译输出仅保存在本地。

在原版和宿主中使用同一版本的游戏数据，按相同的操作顺序打开目标界面。新游戏尚未启动时，先记录原版表现，宿主可运行后再对照。

1. 记录起始存档、路线、剧本标签和输入顺序。按[验收要求](../AGENTS.md#验收要求)列出适用项目，包含剧情触发的视频、分歧及返回和退出流程。
2. 等画面稳定后截图。动画从进入到结束连续录制，标明播放条件和起止帧。记录界面何时出现、何时开始响应输入，并核对脚本指令、变量和标志位。
3. 在游戏缩放前的坐标系（逻辑画布）中，记录素材在图集中的取图范围、画布上的目标位置、裁切范围和遮罩顺序。点击热区内外及边缘，检查焦点、禁用状态和返回后的界面。确认输入只生效一次，剧情按预期分支继续。

### 按需提取资源

先检查已有素材和脚本。只有缺少对应数据时才提取相关条目。下列命令均从宿主仓库根目录运行，使用 WSL 或 Linux shell。将 `GAME` 设为游戏目录，`WORK` 设为可写的本地工作目录。以下示例适用于 MPK v2 格式。先列出所需资源包的内容，再将 `ENTRY` 设为列表中的完整条目名，执行第三条命令。

```sh
python -I tools/impacto/sghd/mpk_tool.py ls "$GAME/USRDIR/system.mpk"
python -I tools/impacto/sghd/mpk_tool.py ls "$GAME/USRDIR/script.mpk"
python -I tools/impacto/sghd/mpk_tool.py x "$GAME/USRDIR/system.mpk" "$ENTRY" "$WORK/asset.bin"
```

检查 `$WORK/asset.bin` 是否为目标素材。提取剧本时，将第三条命令中的资源包改为 `script.mpk`，同时更换条目名和输出文件名。其他格式须先确认封装方式。排版问题需同时核对字体图集和脚本。参见 [SG 字宽生成工具](steins-gate-steam-sghd.md#复现工具)和 [MO6TW PC 的 CPK、字体及菜单生成说明](../tools/impacto/mo6tw-pc/README.md)。

## 2. 对照原版，确定需要修改的功能

检查固定版本的上游源码和现有补丁是否已支持目标指令、菜单、存档格式和绘制方式。逐项比较输入和状态变化。若调整配置后已与原版一致，直接进入第 3 节。修改共用逻辑时，使用默认保持原行为的可选字段，或按指令集区分。通用改动与特定版本的数据分开提交。

- STEINS;GATE（SG）Steam 版的脚本变量和菜单流程与 MO6TW 匹配，可复用其系统菜单类。仍须按 SG 原版补充滑入动画、焦点文字动画、图集和热区。
- MO6TW PC 部分菜单由 PS3 布局放大 1.5 倍生成。若 PC 图集重新排列过，应从 PC 版重新测量取图位置。
- STEINS;GATE 0（SG0）与 SG 使用同一代引擎，但手机功能改为 RINE 和 Amadeus，须重新核对指令、输入和状态。

### 示例：验证 SG0 序章中真由理的 RINE 对话

以下地址和生成脚本仅适用于本例所用的 Steam 版 `Game.exe`。使用同版本的 `USRDIR/system.mpk` 和 `USRDIR/script.mpk`。先从补丁目录的 `series` 找到手机和存档补丁。回复逻辑在 `src/games/sg0/phonerine.cpp` 中手写实现，输入、绘制、排版和标志位由同目录的 `phoneshim.cpp` 处理。

1. **打开手机。** 剧本通过 `10:37` 控制手机。`01:0D MesMain` 在等待玩家输入时设置标志位 `1611`。分别在等待前后点击按钮内外，并测试鼠标中键。原版消息窗输入函数 `0x489d40` 使用 `0x475860` 的 6／10 号热区。点击按钮或按中键对应 `PADcustom[22]`。核对 1920×1080 逻辑画布中的按钮和热区，再对照缩放后的触摸位置。
2. **选择并发送回复。** 核对 `10:37` 的 `0A` 模式给出的会话标签。原版函数 `0x477040` 读取候选回复，`0x476d50` 在确认后推进一条消息。对照剧本载入的手机图集和点击区域表，检查箭头、候选文字、发送、滚动和返回。逐帧比较开始等待、打开手机、切换回复、发送和关闭的时机。操作手机时，背景剧情应保持等待，关闭后应能继续下一句。
3. **验证状态恢复。** 等待回复时保存调试状态，用于重复测试。再通过游戏菜单执行 SAVE／LOAD，核对正式存档中额外保存的 `0x3ee0` 字节手机状态。重启游戏，从标题读取同一存档槽，确认对话位置和手机状态均已恢复。另行记录原版存档能否导入。

### 仅在需要时重新生成 SG0 手机模块

若差异仅在手写逻辑中，直接修正对应文件。只有素材、脚本和运行记录无法解释行为时，才用 Ghidra 检查同版程序。手机模块的地址范围是 `0x46b600..0x478000`。若需修正生成结果，先按第 3 节准备 `PATCH_TREE`，确认其中已有 `src/games/sg0`。

在 Ghidra 中导入并分析该 EXE，注册 `tools/impacto/sg0/ghidra` 为脚本目录。按[重新生成步骤](../tools/impacto/sg0/README.md#重新生成)中的完整地址范围运行 `DumpRange.java` 和 `DumpData.java`，将 `all.c` 和 `data.txt` 放入 `$WORK`。已有同版导出文件且分析结果未变时可复用。安装 Capstone 后，先生成记录访问宽度的 `access.txt`，再按 `phone_skip.txt` 指定的排除项生成 C++ 文件。

```sh
python tools/impacto/sg0/access_sizes.py "$GAME/Game.exe" "$WORK/all.c" "$WORK/access.txt"
python tools/impacto/sg0/translate_phone.py "$WORK/all.c" "$WORK/data.txt" \
  "$GAME/Game.exe" "$PATCH_TREE/src/games/sg0/phonecode.cpp" \
  $(cat tools/impacto/sg0/phone_skip.txt)
```

核对生成的 `src/games/sg0/phonecode.cpp` 和同目录的 `phoneglobals.h`。若访问宽度、类型或表达式有误，对照原指令，将修正写入 `phone_fixes.py`。仅修改修正表时，重新运行翻译命令即可。检查差异后随本次改动一起编译。更多函数和已知限制见 [SG0 适配记录](steins-gate-0-steam.md)。

## 3. 检查识别规则和引擎补丁

### 注册配置与检查目录规则

新增游戏时，在 [profiles.json](../engine/impacto/profiles.json) 和 [`ImpactoRequest.PROFILES`](../engine/impacto/host-apk/app/src/main/java/com/tyranor/next/impacto/ImpactoRequest.java) 中登记同一 ID。只调整已有 ID 的识别条件时，仅改对应的目录规则。

1. 将游戏实际需要的文件或目录写入 `detect.allOf`。路径相对游戏根目录，大小写须与实际文件一致，最多包含一层子目录。语言变体用 `variantOf` 归组，在 `textArchive` 中指定该语言的文本资源包。
2. 比较容易混淆的目录。例如 SG0 比 SG 多出 `USRDIR/mpk_bg.lst`，因此在 SG 的 `noneOf` 中排除该文件。参照[识别规则](../AGENTS.md#与-tyranor-next-的契约profilesjson)设置 `unsupportedLayouts` 和 `tryProfile`。它们只用于提示暂不支持的目录和提供试运行入口。
3. 只改识别规则时，运行 `python -I tools/impacto/test-profiles.py`。确认格式、路径和不同游戏之间的规则冲突检查通过。同步修改引擎补丁时，直接运行下文带 `--source` 的检查即可。静态检查通过后，仍须用第 4 节的方法确认 TYN 实际选择的配置。

### 导出并核验补丁

从 `engine/impacto/source-lock.json` 读取 `impacto.revision`，将以下两个变量设为不同的 impacto 源码目录。

- `PATCH_TREE` 用于开发。优先复用已包含当前补丁的线性 `tyn` 分支。首次准备时，从固定提交创建该分支，按 `series` 顺序逐个执行 `git am`。新增游戏时，在该分支添加 `profiles/<id>/game.lua` 并在 `gamedefinitions.lua` 注册。每类改动单独提交，标题为 `tyn: <ASCII 描述>`。
- `VERIFY_TREE` 用于检查导出结果。使用固定提交的干净副本，或与本次补丁系列完全一致的源码。不要在此目录开发。

从宿主仓库根目录执行以下命令。第一条命令导出补丁，随后两条命令检查补丁系列，最后两条命令应用补丁并确认源码与固定提交加补丁后的结果一致。任何一步失败都应先修正，再继续构建。

```sh
python -I tools/impacto/export-patches.py --source "$PATCH_TREE" --branch tyn
python -I tools/impacto/test-patch-series.py
python -I tools/impacto/verify-upstream.py --series-only
python -I tools/impacto/apply-patches.py --source "$VERIFY_TREE"
python -I tools/impacto/verify-upstream.py --patched --source "$VERIFY_TREE"
```

### 比对配置快照

配置快照记录引擎加载 Lua 后各配置段的哈希。准备 `cc`、`gcc` 或 `clang`，测试工具会用源码自带的 minilua 构建执行程序。

新增配置或有意修改配置时，将 `PROFILE_ID` 设为对应 ID。已有配置可先运行 `python -I tools/impacto/profile-snapshot.py --source "$VERIFY_TREE" --diff-against "$OLD_TREE" "$PROFILE_ID"`，其中 `OLD_TREE` 是应用旧补丁系列的源码目录。核对差异后才执行第一条更新命令，并将快照随补丁提交。预期配置不变时仅执行第二条命令。

```sh
python -I tools/impacto/profile-snapshot.py --source "$VERIFY_TREE" --update "$PROFILE_ID"
python -I tools/impacto/test-profiles.py --source "$VERIFY_TREE"
```

新增配置时，运行 `./gradlew -p engine/impacto/host-apk :app:testDebugUnitTest -PimpactoSource="$VERIFY_TREE" -PimpactoHostOnly=true`，核对宿主允许的 ID 与配置列表是否一致。此项检查无需编译引擎库。

确认注册和快照测试均已执行且通过。未提供 `--source` 或 `IMPACTO_PATCHED_SOURCE` 时会跳过源码检查，缺少 C 编译器时会跳过快照检查。遇到意外变化时先检查共用配置和引用文件，不要直接覆盖快照。快照无法验证 C++ 运行行为。按[回归规范](../AGENTS.md#不依赖游戏数据的回归)检查受影响的代码路径，并运行与改动相关的 `tools/impacto/test-*.py`。

## 4. 构建宿主并在 TYN 中验证

### 构建调试版宿主

按[宿主构建说明](../engine/impacto/host-apk/README.md#构建)准备 Python 3、JDK 17、compileSdk 36 和与 `source-lock.json` 匹配的 Linux NDK。以下命令在 Linux 或 WSL 中执行。将 `ANDROID_NDK_HOME` 设为 NDK 目录，`IMPACTO_DEV_ROOT` 设为独立的开发构建目录，`IMPACTO_DEV_SEED` 设为已有源码和依赖缓存的目录。导出这些环境变量。构建脚本会重置不匹配的源码，切勿将开发分支放在构建目录内。

引擎改动后或尚无可用引擎库时运行第一条命令。若已有与当前源码、补丁和工具链匹配的开发产物，只需执行 Gradle 命令。使用同次构建的 `source` 和 `candidate`，后者包含供 APK 打包的引擎库。开发产物必须传入 `-PimpactoDevCandidate=true`。

```sh
bash tools/impacto/dev-build.sh
./gradlew -p engine/impacto/host-apk :app:assembleDebug \
  -PimpactoSource="$IMPACTO_DEV_ROOT/source" \
  -PimpactoCandidate="$IMPACTO_DEV_ROOT/candidate" \
  -PimpactoDevCandidate=true -PimpactoNdk="$ANDROID_NDK_HOME"
```

从生成的调试 APK 中读取 `assets/tyn/profiles.json`，与仓库的 `engine/impacto/profiles.json` 逐字节比较。一致后安装该 APK。仅切换调试模式或重复验证场景时，无需重新打包。

### 扫描、定位和验收

1. 在 Tyranor Next（TYN）添加目标目录并扫描。确认只识别出预期游戏，语言配置正确。再扫描易混淆的目录，确认没有误识别。从扫描结果启动游戏，首次启动按提示授予「所有文件访问」权限。确认能进入标题和游戏。直接发送 Intent 仅用于排查启动问题。
2. 适配和排查时按[调试模式说明](debug-mode.md)启用 `debugMode`。用快进、回退、恢复状态或跳转剧本标签到达目标场景。关闭强制快进，将速度调回 x1。暂停并逐帧检查动画起止、遮罩和输入生效时间。记录剧本名、检查点、指令和标志位。SG0 可查看 `SG0 phone:` 日志。需要重复操作时可使用存档目录中的 `debug-cmd.txt`。
3. 关闭调试模式，从 TYN 重新启动。使用正常输入重复目标操作，按第 1 节的原版记录逐项核对，确保动画完整播放、相关分支可达。涉及存档时，通过游戏菜单保存并重启读档。将结果填入下表，再更新 README、变更记录和对应游戏的适配记录。

### 常见问题的定位顺序

按顺序检查，发现第一处差异后先修正并复测。原问题消失且相关流程通过后，停止深入排查，完成规定的回归检查。无法验证的项目注明原因和范围。

| 现象 | 依次检查 |
| --- | --- |
| 扫描未识别 | 确认所选根目录和文件名大小写。核对必需文件、语言资源包、排除项及跨游戏冲突。再比对已安装宿主的配置和 TYN 支持的字段。SG0 需要 TYN 支持 `noneOf`。 |
| 已识别但启动失败 | 核对 TYN 传入的目录、配置 ID 和文件访问权限。检查宿主允许的 ID 与引擎注册项。查看启动日志中首次失败的资源挂载或 Lua 加载操作，再检查对应文件。 |
| 触控位置偏移 | 在画面中心和边缘分别点击。核对显示区域、黑边和缩放比例，将触点换算到逻辑画布。若只有单个按钮异常，再核对该按钮的绘制位置、热区和上层遮罩。 |
| 读档后状态丢失 | 确认使用同一配置和存档槽。对比保存前、立即读档后和重启读档后的状态。检查写入字段、读取顺序和读档后的初始化逻辑。调试快照恢复成功不能替代正式读档验证。 |

## 验收证据清单

版本和环境每组测试填写一次。复用已有记录时注明位置，表中只补充本次操作及结果。

- 游戏版本：`____`（发行版／平台／语言或汉化／版本、EXE SHA-256、关键档案）
- 环境：`____`（TYN、宿主版本与提交、设备／系统、模拟器或真机、布局与输入方式）
- 扫描与启动：`____`（目录规则、命中 profile、易混淆目录的识别结果、从扫描结果进游戏的证据）

每个组件按入口、状态和操作逐项记录。

| 组件与操作 | 原版来源与复现步骤 | 宿主实测与证据位置 | 结果及影响 |
| --- | --- | --- | --- |
| `____` | `____`（图集、脚本、函数或帧区间） | `____`（剧本／检查点，截图／录像或日志） | `____`（一致／平台例外／缺陷／未验证／不适用） |

- 持久化：`____`（保存槽、重启读档、路线／玩法状态、设置、解锁、原版存档导入范围）
- 回归：`____`（补丁完整性、profile 快照变化、构建与 APK 资产核对）
- 关闭调试后的正常流程：`____`（实际操作顺序和结果）
- 支持程度：`____`（实验／部分／完整；列适用版本、平台例外、缺陷和未验证范围）

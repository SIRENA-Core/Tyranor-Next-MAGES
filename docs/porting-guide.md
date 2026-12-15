# MAGES. 游戏适配实操

[README 的支持范围](../README.md#支持的游戏) · [仓库规范](../AGENTS.md#兼容性工作的原则) · [补丁维护](../engine/impacto/patches/README.md) · [调试模式](debug-mode.md)

## 1. 锁定样本并取得原版证据

先记录发行渠道、平台、版本或构建号、语言／汉化版本、可执行文件 SHA-256 和主要档案名。原版和汉化分别记录，版本号查不到时保留哈希和可确认的版本信息。原版取证、宿主对照各用一份同版数据，记录用于触发界面的存档、路线和输入顺序。样本、解包数据、存档、反编译输出留在本地。

从标题按实际入口列出组件，补上剧情触发的玩法、视频、返回和退出流程。每项留一张稳定画面，动画留从进入到结束的连续画面，输入记录命中边缘、焦点、禁用态和退出后回到哪一层。同步记下原版逻辑画布、图集源矩形、画布目标矩形、裁切层级和点击区；测量时间时记起止帧及条件。把脚本指令、标签、变量或标志和画面对应起来，避免把过早出现的 UI、被吞掉的输入或跳过的分歧当成成功。

从宿主仓库根目录使用 MPK v2 工具列出或解包自己的样本。下面以 WSL/Linux shell 为例，先设置 `GAME` 为目标游戏目录、`WORK` 为可写的本地工作目录，`ENTRY` 为列表中查到的精确条目名：

```sh
python -I tools/impacto/sghd/mpk_tool.py ls "$GAME/USRDIR/system.mpk"
python -I tools/impacto/sghd/mpk_tool.py ls "$GAME/USRDIR/script.mpk"
python -I tools/impacto/sghd/mpk_tool.py x "$GAME/USRDIR/system.mpk" "$ENTRY" "$WORK/asset.bin"
```

也可以对 `script.mpk` 用相同的 `x` 命令提取剧本条目。遇到其他档案格式先确认目标版本的实际封装。文字排版要同时查字体图集和脚本，SG 系列的字宽生成见 [SG 工具说明](steins-gate-steam-sghd.md#复现工具)，MO6TW PC 的 CPK、字体与菜单近似来源见 [生成工具说明](../tools/impacto/mo6tw-pc/README.md)。

## 2. 对照原版复用或补齐，以 SG0 的 RINE 为例

先检查锁定上游和现有补丁是否已有目标指令、菜单类、存档协议或绘制入口。SG Steam 的系统菜单能复用 MO6TW 类，是因为脚本变量和流程匹配，仍要补原版的滑入、聚焦文字动画、图集和热区。MO6TW PC 部分菜单由 PS3 布局按 1.5 倍生成，图集重排的部位要回到 PC 原版重新取证。SG0 与 SG 同代引擎，但手机从邮件玩法换成 RINE 和 Amadeus，须实测自己的指令、输入和状态。

以 SG0 Steam 原版 `Game.exe` 和同一份样本的 `USRDIR/system.mpk`、`USRDIR/script.mpk` 为起点，用序章真由理的 RINE 做对照场景：

1. **定位入口。** 在原版记录可打开手机的对话时刻，以及按钮内外、鼠标中键和关闭行为。剧本经 `10:37` 驱动手机，`01:0D MesMain` 在等待玩家时置位旗标 `1611`。原版消息窗输入例程 `0x489d40` 使用 `0x475860` 的 6／10 号热区，点击或鼠标中键对应 `PADcustom[22]`。以 1920×1080 的游戏画布记录屏幕缩放前的绘制和命中坐标，另外对照缩放后的触摸位置。以等待态开始、手机打开、回复切换、发送及关闭为时序节点逐帧比对，检查手机输入有没有漏到剧情层。
2. **跟到实际回复。** 确认剧本通过 `10:37` 的 `0A` 模式给出会话标签，原版 `0x477040` 读取回复候选，`0x476d50` 在确定后推进一条消息。对照箭头区域、候选文字、发送、滚动、返回及下一句的输入状态。手机图集由剧本载入，图集切片和点击表一起核对。现有实现手写在 `src/games/sg0/phonerine.cpp`，输入、绘制、排版与旗标桥接在 `phoneshim.cpp`，可从 `engine/impacto/patches/series` 找到手机与存档补丁。
3. **按需查原程序并生成。** 界面大且取证不够时再用 Ghidra。RINE 所在的手机模块 `0x46b600..0x478000` 用已分析的同版 `Game.exe`，通过仓库的 `ghidra/DumpRange.java`、`ghidra/DumpData.java` 导出 `all.c`、`data.txt`，`access_sizes.py`（依赖 Capstone）补出 `access.txt`。再用 `translate_phone.py` 和 `phone_skip.txt` 生成补丁树的 `src/games/sg0/phonecode.cpp`、`phoneglobals.h`。完整参数及地址范围见 [SG0 工具的重新生成步骤](../tools/impacto/sg0/README.md#重新生成)。反编译误判的访问宽度、类型或表达式回查原指令，修正放 `phone_fixes.py`，重跑生成器，核对输出差异并编译。手写桥接单独维护。
4. **验状态。** 从候选回复切换到会话完成，关闭手机后原剧本能继续；在回复等待中取调试状态重放，并通过游戏菜单正式 SAVE／LOAD 验证。SG0 正式存档的额外数据保存 `0x3ee0` 字节手机状态，读档后应恢复到同一段对话与手机状态。再从标题读同一槽，确认状态在重启后仍恢复。原版和宿主的存档文件格式兼容性另记。

重新生成时，在 Ghidra 导入并分析同一份 EXE，注册 `tools/impacto/sg0/ghidra` 为脚本目录，按上述工具文档的参数导出。把 `all.c`、`data.txt` 放在 `$WORK`，并确认 `$PATCH_TREE/src/games/sg0` 已存在，再从宿主根目录运行：

```sh
python tools/impacto/sg0/access_sizes.py "$GAME/Game.exe" "$WORK/all.c" "$WORK/access.txt"
python tools/impacto/sg0/translate_phone.py "$WORK/all.c" "$WORK/data.txt" \
  "$GAME/Game.exe" "$PATCH_TREE/src/games/sg0/phonecode.cpp" \
  $(cat tools/impacto/sg0/phone_skip.txt)
```

更多原版函数与现有限制见 [SG0 适配记录](steins-gate-0-steam.md)。改通用逻辑时用默认保持旧行为的可选字段或指令集分支；将目标版数据和通用改动分开提交。

## 3. 导出补丁并验证扫描契约

从 `engine/impacto/source-lock.json` 读 `impacto.revision`。准备两个上游检出：`PATCH_TREE` 的线性 `tyn` 分支以该提交为基点并已按 `series` 顺序恢复当前补丁提交（从头恢复时在基点上逐个 `git am`）；`VERIFY_TREE` 起初是该提交的干净检出。改动在 `PATCH_TREE` 提交，一个 `tyn: <ASCII 描述>` 提交对应一类补丁。新增 profile 在这棵树里补 `profiles/<id>/game.lua` 和 `gamedefinitions.lua`。从宿主根目录运行：

```sh
python -I tools/impacto/export-patches.py --source "$PATCH_TREE" --branch tyn
python -I tools/impacto/test-patch-series.py
python -I tools/impacto/verify-upstream.py --series-only
python -I tools/impacto/apply-patches.py --source "$VERIFY_TREE"
python -I tools/impacto/verify-upstream.py --patched --source "$VERIFY_TREE"
```

在宿主侧同步 [profiles.json](../engine/impacto/profiles.json) 和 [`ImpactoRequest.PROFILES`](../engine/impacto/host-apk/app/src/main/java/com/tyranor/next/impacto/ImpactoRequest.java)。`detect.allOf` 用实际必需、大小写准确的相对路径，最多一层子目录；语言变体用 `variantOf` 和实际 `textArchive`。检查重叠与误识别，现有例子是 SG0 比 SG 多 `USRDIR/mpk_bg.lst`，SG 用 `noneOf` 排除。`unsupportedLayouts` 和 `tryProfile` 只提供未支持目录的识别与试运行入口。已支持所用字段的 TYN 从新宿主 APK 的 `assets/tyn/profiles.json` 读取，新增 profile 无需同步发布主应用。

用 `test-profiles.py --source` 检查注册、扫描规则和快照。快照需要补丁后检出及 `cc`、`gcc` 或 `clang`，工具会用检出自带的 minilua 构建 runner。新增或有意修改 profile 时，先比对变化（已有 profile 可用 `--diff-against` 指向另一份已应用旧系列的检出），只更新有意变化的 ID。下面以 `PROFILE_ID` 为本次改动的 profile ID：

```sh
python -I tools/impacto/profile-snapshot.py --source "$VERIFY_TREE" --update "$PROFILE_ID"
python -I tools/impacto/test-profiles.py --source "$VERIFY_TREE"
```

确认全部 profile 的快照用例确实运行，检查非目标 profile 的意外变化。快照覆盖配置与 Lua 加载，共用 C++ 的行为回归还要按 [仓库规范](../AGENTS.md#不依赖游戏数据的回归) 检查隔离条件和受影响的路径。

## 4. 用 TYN 启动并验收正常流程

按 [宿主构建说明](../engine/impacto/host-apk/README.md#构建) 准备 Python 3、JDK 17、compileSdk 36；引擎候选库用 Linux／WSL 与 `source-lock.json` 对应的 NDK 构建。迭代时可用 `bash tools/impacto/dev-build.sh`，按需设置独立 `IMPACTO_DEV_ROOT` 和可用的 `IMPACTO_DEV_SEED`。用同次构建的 `source` 和 `candidate` 打 `:app:assembleDebug`，开发候选须传 `-PimpactoDevCandidate=true`。核对 APK 内的资产与仓库 `profiles.json` 一致。

1. 安装待验宿主，在 TYN 添加样本目录并扫描，核对实际命中唯一预期 profile；对存在交叉布局的样本验证排除规则。点扫描结果从 TYN 启动，首次按需授予「所有文件访问」，确认正常进入标题和游戏。直接由 Intent 起宿主可用于排查启动故障，扫描结论以 TYN 流程为准。
2. 开发中打开 `debugMode`，用快进、回退、保存的状态或跳剧本标签到目标场景。到达后关强制快进、回到 x1，对照原版。动画用暂停逐帧查起止、遮罩和输入生效帧；记录剧本名、检查点、相关指令、标志或日志。SG0 的手机可结合 `SG0 phone:` 日志观察等待和输入状态。存档目录可用的 `debug-cmd.txt` 命令见 [调试模式](debug-mode.md)。
3. 关闭调试模式并重新从 TYN 启动。用普通输入重走关键场景，测进入／返回、热区内外、禁用与焦点、动画完整播放、专属分歧可达、正式存读档和重启后的游戏状态。记录触屏与其他已测输入方式、设备和布局；平台例外、近似、缺陷和未验证项分别列出，再更新 README、变更记录和适配记录。

## 验收证据清单

- 样本：`____`（发行版／平台／语言或汉化／版本、EXE SHA-256、关键档案）
- 环境：`____`（TYN、宿主版本与提交、设备／系统、模拟器或真机、布局与输入方式）
- 扫描与启动：`____`（目录规则、命中 profile、排除样本、从扫描结果进游戏的证据）
- 组件逐项填表；每个入口、状态和操作可分别记录。

| 组件与操作 | 原版来源与复现步骤 | 宿主实测与证据位置 | 结果及影响 |
| --- | --- | --- | --- |
| `____` | `____`（图集、脚本、函数或帧区间） | `____`（剧本／检查点，截图／录像或日志） | `____`（一致／平台例外／缺陷／未验／不适用） |

- 持久化：`____`（保存槽、重启读档、路线／玩法状态、设置、解锁、原版存档导入范围）
- 回归：`____`（补丁完整性、profile 快照变化、构建与 APK 资产核对）
- 关闭调试后的正常流程：`____`（实际重走的序列和结果）
- 支持程度：`____`（实验／部分／完整；列适用版本、平台例外、缺陷和未验范围）

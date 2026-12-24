# Tyranor Next · MAGES.

[Tyranor Next](https://github.com/SIRENA-Core/Tyranor-Next)（TYN）的 **MAGES.（前 5pb.）引擎外置宿主**：独立的 Android APK，由 TYN 通过 Intent 显式启动，运行基于 MAGES. 引擎的视觉小说。

引擎核心来自开源项目 [CommitteeOfZero/impacto](https://github.com/CommitteeOfZero/impacto)（MAGES. 引擎的重新实现，ISC 许可）。构建输入 = 锁定的上游提交 + 本仓库经审计的补丁系列（[`engine/impacto/patches/`](engine/impacto/patches/README.md)）+ 宿主工程（[`engine/impacto/host-apk/`](engine/impacto/host-apk/README.md)）。

| 项 | 说明 |
| --- | --- |
| 下载 | [`Tyranor-Next-MAGES.apk`](https://github.com/SIRENA-Core/Tyranor-Next-MAGES/releases/latest/download/Tyranor-Next-MAGES.apk)（固定地址，TYN 直接使用）；历史版本与校验文件见 [Releases](https://github.com/SIRENA-Core/Tyranor-Next-MAGES/releases)（标签 `impacto-host-<版本>`） |
| 系统要求 | Android 11（API 30）及以上，`arm64-v8a`，支持 OpenGL ES 3.0 |
| 引擎来源 | 锁定上游提交 + 补丁系列，详见 [`source-lock.json`](engine/impacto/source-lock.json) |
| 变更记录 | [`CHANGELOG.md`](CHANGELOG.md) |

玩家可只看[安装与启动](#安装与启动)到[常见问题](#常见问题)。协作者与开发者请先读[仓库规范](AGENTS.md)和[游戏适配与排查指南](docs/porting-guide.md)。

## 安装与启动

1. 在 Tyranor Next 的引擎页点 MAGES. 跳转下载，或直接下载上方 `Tyranor-Next-MAGES.apk` 覆盖安装。宿主**没有桌面图标**，必须从 TYN 启动。
2. 将合法取得的完整游戏目录放入手机共享存储（不要放在其他应用的 `Android/data` 或 `Android/obb` 中），保持原有目录结构与文件名大小写。
3. 在 TYN 中添加游戏目录并扫描，点击识别出的 MAGES. 游戏启动。
4. 首次启动按提示授予「所有文件访问」权限，返回后继续启动。

### 游戏目录要求

TYN 从已安装宿主的 [`profiles.json`](engine/impacto/profiles.json) 读取目录识别规则，按**精确大小写**检查游戏根目录（最多一层子目录）。例如 Steam 版 *STEINS;GATE 0*（`sg0-pc`）：

```text
STEINS;GATE 0/
├── Game.exe
└── USRDIR/
    ├── script.mpk
    ├── system.mpk
    ├── mpk_bg.lst              # 用于与前作 sg-pc 区分
    ├── bg.mpk / chara.mpk / ...
    └── movie/1920x1080/*.bk2   # Bink 2 视频，由内置 libbink2 直接播放
```

`Game.exe` 仅用于目录识别，宿主不会执行 Windows 程序。

### 触控、屏幕按键与虚拟鼠标

impacto 原生触摸手势较少，纯触屏够不到强制快进、快速存档、方向键、F 键或特定快捷键。宿主在游戏画面上叠了一层半透明按键面板（纯宿主 Java，不改引擎，所有 profile 通用）：

- **悬浮球与按键条**：可拖动、闲置后自动淡出；按键直接显示键位名（`Enter`、`Bksp`、`E`、`Q`、`F8`、`Z` 等），并分页提供方向键、F1–F12、字母数字与修饰键。
- **虚拟鼠标**：轻点＝左键，长按＝右键（双指点击也可触发右键返回）。
- **外观调整**：透明度、大小与展开方向在面板「设置」中调整；也可通过 TYN 下发 `touchControls: false` 关闭面板。

## 中文支持与存档

### 中文与汉化版本说明

宿主不附带游戏本体或汉化补丁，不修改游戏目录中的原有文件，只在其中新建 `savedata/MAGES/` 存放存档。不同作品的中文形态取决于目标游戏与对应 profile：

- **独立语言变体**：如《秋之回忆 6 ～三角波澜～》PC 版按文本封包区分 `mo6tw-pc`（日文）、`mo6tw-pc-zhs`（简体中文）、`mo6tw-pc-zht`（繁体中文），由 TYN 根据目录内实际存在的文本包自动匹配。
- **替换脚本／资源包汉化**：如《命运石之门》（`sg-pc`，2018 简体汉化补丁替换 `script.mpk`、`system.mpk`、`bg.mpk`、`manual.mpk`）与《命运石之门 0》（`sg0-pc`，Steam PC 版加简体中文脚本），引擎直接读取覆盖后的档案与字库图集（同尺寸 PNG 伪装 `.DDS` 也可按内容识别）。
- **依赖 Windows DLL Hook 的外挂汉化**：DLL 本身不能在 Android 上运行。《混沌头脑 NOAH》Steam 版的简体中文补丁 1.0.2（`chn-pc-zhs`）由宿主读取补丁自带的配置和资源并等价实现；其他此类汉化不保证可用。

### 存档与数据位置

存档默认放在**游戏目录**里，用文件管理器就能找到、备份和迁移：

```text
<游戏根目录>/savedata/MAGES/<profile>/   # 存档、系统数据与调试状态
```

单独放在 `MAGES/` 子目录，不会碰到 Steam 原版的存档。引擎配置等运行数据仍在宿主的**内部私有目录**下，每个游戏一份：

```text
<宿主私有 files 目录>/games/<gameKey>/
├── gamedata/<profile>   # 指向共享存储游戏目录的符号链接（不复制也不修改游戏文件）
├── patches/
├── saves/<profile>      # 指向上述存档目录的符号链接（`mo6tw` 的链接在 files/resources/mo6tw/savedata）
├── saves-fallback/      # 仅当游戏目录写不了时，存档暂存在这里
├── saves-backup/        # 迁移前的旧存档备份
└── userconfig.toml      # 引擎配置（由宿主在启动前合并 TYN 下发设置）
```

- **备份与迁移**：退出游戏后，复制整个 `savedata/MAGES/` 即可备份；移动或改名游戏目录时存档跟着走，换手机时连同游戏目录一起复制，也可以只把 `savedata/MAGES/` 放进新设备的游戏目录。
- **从 0.4.9 及更早版本升级**：请直接覆盖安装，不要先卸载。每个游戏更新后第一次启动时，内部的旧存档会自动复制到游戏目录，只补缺少的文件，不覆盖已有存档；内容不同的同名旧存档会以 `<文件名>.private-<校验码>` 另存在旁边。旧数据保留在 `saves-backup/`，以后不再读取，删掉的存档不会恢复回来。
- **游戏目录写不了时**（如只读存储），宿主会弹出提示并把存档暂存在内部，恢复可写后的下一次启动自动移回；期间游戏目录里的存档若被改过，两份都保留。
- 共享存储为 FUSE，Android 不允许在其中建立符号链接，因此数据根仍位于内部存储。
- 清除宿主数据或卸载宿主会删除引擎设置、旧存档备份和尚未移回的暂存存档，游戏目录里的存档不受影响；删除游戏目录会连同存档一起删掉。移动游戏目录会改变 `gameKey`，引擎设置会重新生成。
- 宿主使用引擎自有存档格式，**无法直接读取 Steam 原版存档**。如需将 Steam 版 *STEINS;GATE* 的 `SAVEDATA.DAT` 系统数据（已读标记、CG／BGM／TIPS 解锁、通关标志）并入 `sg-pc` 存档，可使用 PC 端工具 `tools/impacto/sghd/import_steam_save.py`。

## 支持的游戏

TYN 根据游戏目录中的文件选择配置（profile），完整清单与识别规则见 [`profiles.json`](engine/impacto/profiles.json)。可识别、可启动和已适配是不同结论，下表结论仅适用于列出的发行版本与实测范围，严格区分**宿主实测**与**上游自带配置**：

- **未验证**：缺少该版本在 Android 宿主上的运行与实测记录（上游自带配置或仅桌面端可用均属此类）。
- **实验**：仅在 Android 宿主上验证了识别、资源加载、启动或进入标题画面。
- **部分**：已在 Android 宿主上验证游戏内实际游玩流程，但仍有适用组件、路线、语言形态、机型或存读档未覆盖，或存在已知缺陷。
- **完整**：在声明的发行版、语言与设备范围内，原版全部适用组件（UI、文字动画、热区与输入、专属玩法、音视频、存读档及冷重启恢复）均已逐项对照原版并关闭调试模式验证通过。

### 宿主实测

| 作品（中文 / 英文 / 日文）与实测版本 | 配置标识 | 宿主实测等级 | 已验证范围 | 已知限制与未测项目 |
| --- | --- | --- | --- | --- |
| 秋之回忆 6 ～三角波澜～ / Memories Off 6 ~T-Wave~ / メモリーズオフ6 ～T-wave～<br>Windows／Steam PC 版（日文、简体中文、繁体中文；简体汉化来源未登记） | `mo6tw-pc`<br>`mo6tw-pc-zhs`<br>`mo6tw-pc-zht` | **部分** | 简体中文版在真机（初期验证）与 MuMu 模拟器上验证了对话与存读档；宿主 0.4.8 测试的 PC 版在 MuMu 上可进入标题画面。 | 0.4.8 在 MuMu 上开场视频报不支持的编码；部分菜单沿用 PS3 布局与 PC 原版有差异；选项、百科和返回标题确认框缺原生界面，部分附加内容为占位项；无法直接读取 Steam 存档。详见 [`CHANGELOG.md`](CHANGELOG.md)。 |
| 命运石之门 / STEINS;GATE / シュタインズ・ゲート<br>Steam PC 英文原版（AppID 412830）、2018 简体中文汉化补丁（汉化组名未登记） | `sg-pc` | **部分** | 在 MuMu 模拟器（Android 15）上验证真结局、手机邮件选词回复与电话分歧、时间跳跃翻牌钟、系统界面、存读档及 EXTRA（宿主 0.4.3 起可直接播放原版 Bink 1／2 视频）。 | 存档界面细节与原版有差异，标题子菜单触屏返回有缺陷，标题与菜单缺系统音效（`sysse`）；未测试真机。详见 [SG 适配记录](docs/steins-gate-steam-sghd.md)。 |
| 命运石之门 0 / STEINS;GATE 0 / シュタインズ・ゲート ゼロ<br>Steam PC 版＋简体中文脚本（汉化组名与补丁版本未登记；宿主 0.4.4 起） | `sg0-pc` | **部分** | 在 MuMu 模拟器（Android 15）上验证主要系统界面、EXTRA、RINE、Amadeus 来电、手机状态保存与冷重启恢复、TYN 扫描启动及 B 线结局；可直接播放原版 Bink 2 视频。 | TYN 扫描需支持 `noneOf` 排除规则；标题旋转装饰、菜单系统音效（`sysse`）和标题子菜单触屏返回仍与原版有差异；未测试全部路线与真机。详见 [SG0 适配记录](docs/steins-gate-0-steam.md)。 |
| 混沌头脑 NOAH / CHAOS;HEAD NOAH / カオスヘッド ノア<br>Steam PC 版＋简体中文补丁 1.0.2（呕吐蛙汉化组）；日文原版（宿主 0.4.9 起） | `chn-pc-zhs`<br>`chn-pc` | **部分** | 中文版在 MuMu 模拟器（Android 15）上验证从标题到结局、妄想触发、系统菜单各页、EXTRA、正式存读档与冷重启读档；4 个结局从新游戏自然走到，其余 5 个从该线开头跳入；手机与平板布局均检查。日文版验证到对话、主要菜单和冷重启读档。 | PC 原版无法启动，未做逐项画面对照；PC 存档导入未验证；声音只做测量、未实听；真机未测。详见 [NOAH 适配记录](docs/chaos-head-noah-steam.md)。 |

### 上游自带配置（未验证）

上游 impacto 附带的以下配置已随宿主注册，但**宿主尚未逐一在 Android 上实测**，一律标为 **未验证**：

| 配置标识 | 上游对应配置 | Android 宿主状态 |
| --- | --- | --- |
| `chlcc`、`cclcc`、`cclcc-switch`、`mo6tw`、`darling`、`dash`、`rne` | 上游 `CommitteeOfZero/impacto` 内置 profile | **未验证**（缺少宿主运行记录；具体作品版本待实测后逐项登记） |

## 常见问题

| 现象 | 处理方法 |
| --- | --- |
| 安装后桌面找不到图标 | 预期行为。宿主没有桌面启动入口，请从 Tyranor Next 扫描并启动游戏。 |
| TYN 扫描不到或误识别为其他作品 | 确认添加的是游戏根目录，文件名与子目录**大小写**与 [`profiles.json`](engine/impacto/profiles.json) 一致，且未放在其他应用的 `Android/data` 或 `Android/obb` 中。识别 `sg0-pc` 需要支持 `noneOf` 的 TYN 版本。 |
| 点击启动提示权限或无法读取目录 | 在系统设置中为宿主授予「所有文件访问」权限，确认游戏目录位于共享存储且文件完整。 |
| 移动游戏目录或卸载重装后存档消失 | 确认游戏目录里的 `savedata/MAGES/<profile>/` 还在并随目录一起移动。0.4.9 及更早版本的存档在宿主内部：先覆盖安装新版，并在**原路径**启动一次游戏完成迁移，再移动目录；卸载旧版会丢失尚未迁移的存档。 |
| 提示无法写入游戏目录 | 存档暂存在宿主内部，此时不要卸载宿主。检查存储是否只读或已满，以及 `savedata` 是否被同名文件占用；恢复后再启动一次即自动移回。 |
| 画面纹理缺失或高分辨率字库错位 | 升级至宿主 0.4.6 及以上版本（已修复 GLES 片段着色器精度与 `GL_MAX_TEXTURE_SIZE` 超限纹理降采样）。 |
| Bink 2 视频无画面或声音异常 | 升级至宿主 0.4.5 及以上版本（0.4.3 起内置 `libbink2`，0.4.5 修复了 Bink 2 音轨解码）；若需排查视频本身，可在 TYN 设置中临时关闭 `videoPlayback`。 |
| 屏幕按键遮挡画面或误触 | 点悬浮球打开面板「设置」调整大小、透明度或收起；也可在 TYN 引擎设置中关闭 `touchControls`。 |

反馈问题时，请提供宿主与 TYN 版本、设备型号与 Android 版本、游戏发行版与汉化信息、复现步骤以及相关 logcat 日志（不要上传游戏本体、存档或个人路径）。

## 与 Tyranor Next 的约定

TYN 从已安装宿主的 APK 资产 `assets/tyn/profiles.json` 读取游戏配置与识别规则。只要 TYN 已支持规则所用字段，更新宿主即可识别新增游戏。入口 `ImpactoLaunchActivity` 对外导出，所有参数按不可信输入校验，通过后在独立 `:game` 进程启动不导出的 `TyranorImpactoActivity`（详见 [`engine/impacto/host-apk/README.md`](engine/impacto/host-apk/README.md)）。

### 基础组件与版本门槛

| 项 | 约定值 / 说明 |
| --- | --- |
| 包名 / `applicationId` | `com.tyranor.next.impacto` |
| 启动 Activity（`exported=true`） | `com.tyranor.next.impacto.ImpactoLaunchActivity`（`excludeFromRecents=true`，无 `MAIN`/`LAUNCHER`） |
| 运行 Activity（`exported=false`） | `com.tyranor.next.impacto.TyranorImpactoActivity`（`process=":game"`，`singleTask`，横屏） |
| Intent Action | `com.tyranor.next.impacto.action.RUN` |
| 识别清单 | APK 资产 `tyn/profiles.json`，与 [`engine/impacto/profiles.json`](engine/impacto/profiles.json) 逐字节一致；`detect` 按精确大小写识别，`unsupportedLayouts`（不区分大小写，至少两项）列「暂不支持」目录并以 `tryProfile` 尝试运行 |
| 最低宿主版本门槛 | TYN 基础要求 `versionCode` ≥ 3；`mo6tw-pc*` ≥ 4；`sg-pc` ≥ 5（手机与视频 ≥ 7，选词回复与真结局 ≥ 8，EXTRA ≥ 9，内置 Bink 2 ≥ 10）；`sg0-pc` ≥ 11；`chn-pc`、`chn-pc-zhs` ≥ 16（0.4.9）。期望值不得高于最新发布（当前版本见 [`build.gradle.kts`](engine/impacto/host-apk/app/build.gradle.kts)） |

### 启动 Extra 字段

以下键均以 `com.tyranor.next.impacto.extra.` 为前缀：

| Extra | 类型 | 说明 |
| --- | --- | --- |
| `GAME_DIR` | string | 必填，共享存储（`/storage/`、`/sdcard/`）下的规范化路径，拒绝 `.`、`..`、NUL 及其他应用的 `Android/data`、`Android/obb` |
| `PROFILE` | string | 必填，须在 `profiles.json` 的 `profiles[].id` 与 `ImpactoRequest.PROFILES` 白名单内 |
| `GAME_KEY` | string | 必填，24 位小写十六进制：`SHA-256(profile + NUL + 规范化目录)` 前 12 字节；宿主重算，不符即拒绝。校验向量：`/storage/emulated/0/Games/mo6tw` + `mo6tw` → `853382f8b09761cd5c6e475c` |
| `TITLE` | string | 可选，最长 200 字符（超出截断） |
| `SETTINGS` | string | 可选，UTF-8 扁平 JSON（上限 2048 字符，见下表） |

### 用户设置（`SETTINGS`）

宿主在引擎启动前将下列值合并进该游戏的 `userconfig.toml`：只改受管键，其余内容与注释保留；遇到无法安全逐行编辑或会产生重复键的布局时，先备份为 `userconfig.toml.bak` 再写入干净文件；`:game` 进程运行时不修改。未知键或类型不符的字段忽略。

| 字段（JSON） | 类型与可选值 | `userconfig.toml` 键 / 宿主行为 |
| --- | --- | --- |
| `swapConfirmCancel` | bool | `[CommonSettings]` `SwapConfirmCancelButtons` |
| `vsync` | bool | `[GameSettings.<profile>]` `UseVSync` |
| `videoPlayback` | bool | `[AdvancedSettings]` `VideoPlayer`（`FFmpeg` / `None`） |
| `subtitles` | `"all"` / `"translation"` / `"karaoke"` | `[EnhancementsSettings]` `SubtitleConfig`（`"Karaoke\|Translation"` / `"Translation"` / `"Karaoke"`） |
| `closeBacklogAtEnd` | bool | `[EnhancementsSettings]` `CloseBacklogWhenReachedEnd` |
| `delusionMouse` | bool | `[EnhancementsSettings.CHLCC]` / `.CCLCC` `DelusionMousePatch`（仅对 `chlcc`、`cclcc` 生效） |
| `logLevel` | `"off"` / `"fatal"` / `"error"` / `"warning"` / `"info"` / `"debug"` / `"trace"` | `[CommonSettings]` `LogLvl` |
| `touchControls` | bool | 宿主自用：是否显示屏幕按键面板，缺省显示 |
| `debugMode` | bool | `[CommonSettings]` `DebugMode`：适配用调试模式，三指同按打开，见 [`docs/debug-mode.md`](docs/debug-mode.md) |

## 仓库边界与开发入口

本仓库采用**上游固定提交 + 补丁系列**架构：不拷入、也不直接修改上游 impacto 源码，所有引擎改动均以线性补丁分支导出维护；宿主 Java 层、工具脚本与文档在本仓库直接维护。完整开发规范、适配流程与专题入口如下：

- [仓库规范（`AGENTS.md`）](AGENTS.md)：补丁规则、无游戏数据回归、`profiles.json` 契约、验收原则与按改动范围检查表。
- [游戏适配与排查指南（`docs/porting-guide.md`）](docs/porting-guide.md)：资源提取、原版对照、SG0 RINE 示例、补丁导出、构建与设备验收清单。
- [补丁维护说明](engine/impacto/patches/README.md) · [宿主 APK 说明](engine/impacto/host-apk/README.md) · [调试模式（适配工具）](docs/debug-mode.md)
- 单作记录：[SG 适配记录](docs/steins-gate-steam-sghd.md) · [SG0 适配记录](docs/steins-gate-0-steam.md) · [MO6TW PC 工具](tools/impacto/mo6tw-pc/README.md) · [SG0 生成工具](tools/impacto/sg0/README.md)

## 构建与发布

- **本地构建**：前置工具链与完整命令见 [`engine/impacto/host-apk/README.md`](engine/impacto/host-apk/README.md#构建) 与 [`docs/porting-guide.md`](docs/porting-guide.md#4-构建宿主并在-tyn-中验收)。上游原生库须在 Linux／WSL 构建，宿主 APK 可在 Windows 上打包；日常补丁迭代使用 `tools/impacto/dev-build.sh`（产物标为 `-dev`，不得发布）。
- **完整性校验**：每个补丁的 SHA-256 记录在 [`source-lock.json`](engine/impacto/source-lock.json)，构建脚本、Gradle 与 CI 均校验检出恰好等于「锁定提交 + 补丁系列」。
- **同步上游**：按 [`engine/impacto/patches/README.md`](engine/impacto/patches/README.md#同步上游升级固定提交) 在外部补丁分支变基并重新导出。
- **正式发布**：手动触发 [`impacto-host-release`](.github/workflows/impacto-host-release.yml)（需签名 secrets），**始终使用同一把签名密钥**；同名标签已存在时拒绝覆盖，升级须递增 `versionCode` 与 `versionName`。

## 许可

本仓库自有代码采用 [GPL-2.0](LICENSE)；APK 内含的上游 impacto（ISC）、静态链接的 FFmpeg、libmspack 与 libbink2（LGPL）等第三方组件许可见 [`NOTICE.md`](NOTICE.md)，每次发布均附带许可证文本包。

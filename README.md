# Tyranor Next · MAGES.

[Tyranor Next](https://github.com/Weiss-UltimateSavior/Tyranor-Next) 的 **MAGES. 引擎外置宿主**：独立的 Android APK，由 Tyranor Next 通过 Intent 启动，运行 MAGES.（前 5pb.）的视觉小说。

引擎是开源项目 [CommitteeOfZero/impacto](https://github.com/CommitteeOfZero/impacto)（MAGES. 引擎的重新实现，ISC 许可）。构建输入 = 固定的上游提交 + 本仓库的补丁系列（[`engine/impacto/patches/`](engine/impacto/patches/README.md)）。

| | |
| --- | --- |
| 下载 | [`Tyranor-Next-MAGES.apk`](../../releases/latest/download/Tyranor-Next-MAGES.apk)（固定地址，Tyranor Next 直接用它）；历史版本见 [Releases](../../releases)（标签 `impacto-host-<版本>`） |
| 系统要求 | arm64-v8a，Android 11 及以上 |
| 引擎来源 | 上游固定提交 + 补丁系列，见 [`source-lock.json`](engine/impacto/source-lock.json) |
| 变更记录 | [`CHANGELOG.md`](CHANGELOG.md) |

## 仓库规则

- **上游代码只能以补丁形式修改**：本仓库不包含、也不直接改上游源码；兼容性改动只存在于补丁系列，由补丁分支导出，不手改。
- **补丁要能跟随上游**：优先新增文件，对上游文件只做最小挂接，改通用行为必须向后兼容；定期同步上游，冲突在补丁分支上解决。
- 宿主自己的代码（`engine/impacto/host-apk/`、`tools/impacto/`、文档）可以直接修改。
- 适配按原版逐项对照界面、动画、文字、输入、存档和专属玩法。换挂载、能加载 Lua 或能到标题属于基础验证。

完整规范见 [`AGENTS.md`](AGENTS.md)。

## 使用

1. 在 Tyranor Next 的引擎页点 MAGES. 跳转下载，或直接下载上面的 APK 安装。
2. 在 Tyranor Next 里添加游戏目录并扫描，点 MAGES. 游戏启动。宿主**没有桌面图标**；首次启动按提示开启「所有文件访问」。

每个游戏有独立的数据根（存档、`userconfig.toml`），在宿主的私有目录里；游戏文件不会被复制或修改。

## 支持的游戏

可启动的 profile 及其目录识别规则见 [`engine/impacto/profiles.json`](engine/impacto/profiles.json)。

**实验**表示只验证了启动或初步运行。**部分**表示已验证游戏内流程，仍有缺口或待验。**完整**表示在所列版本和范围内，原版组件和正常游玩流程均已对照验收。「未验证」用于缺少宿主运行证据的 profile。

| profile | 游戏 | 状态 |
| --- | --- | --- |
| `mo6tw-pc`、`mo6tw-pc-zhs`、`mo6tw-pc-zht` | 秋之回忆 6 ～三角波澜～ / Memories Off 6 ~T-Wave~ / メモリーズオフ6 ～T-wave～（Windows／Steam PC 版，提供日／简／繁 profile） | **部分**。简体 profile 有真机与 MuMu 的对话、存读档记录。部分菜单沿用 PS3 布局近似，选项、百科和返回标题确认框缺界面，附加内容有占位，自有存档格式不读 Steam 存档。0.4.8 的 PC 样本在 MuMu 到标题，开场报告编码不支持。详见 [变更记录](CHANGELOG.md)。 |
| `sg-pc` | 命运石之门 / STEINS;GATE / シュタインズ・ゲート（Steam PC 英文原版、2018 简体汉化，宿主 0.4.3 起覆盖 EXTRA） | **部分，已验证真结局和主要原版流程**。MuMu 有手机邮件／电话分歧、时间跳跃、系统画面与 EXTRA 的验证记录。存档界面细节仍有近似，标题子菜单触屏返回有缺陷，真机未测。原版 Bink 1／2 视频直接播放。详见 [SG 适配记录](docs/steins-gate-steam-sghd.md)。 |
| `sg0-pc` | 命运石之门 0 / STEINS;GATE 0 / シュタインズ・ゲート ゼロ（Steam PC 版＋简体中文脚本，宿主 0.4.4 起） | **部分，主要原版组件已移植**。MuMu 验证了主要系统画面、EXTRA、RINE、Amadeus 来电、含手机状态的存读档与 B 线结局。仍有标题装饰、菜单系统音效和触屏返回等缺口，未验全部路线与真机。原版 Bink 2 视频直接播放。扫描需要支持 `noneOf` 的 TYN。详见 [SG0 适配记录](docs/steins-gate-0-steam.md)。 |
| `chlcc`、`cclcc`、`cclcc-switch`、`mo6tw`、`darling`、`dash`、`rne` | 上游 impacto 自带 | 未在本宿主上逐一验证 |

## 怎么适配新游戏

1. 锁定发行版和语言，列出原版组件，从游戏资源、剧本和原版运行中取证。
2. 对照原版复用已有实现或补齐差异，在 impacto 补丁分支提交并导出；登记 profile 和扫描规则。
3. 跑补丁、识别规则和 profile 快照检查，打开发包，在 TYN 里扫描、启动，并打开调试模式定位场景。
4. 关闭调试重启，按原版验证界面、交互和持久化流程，记录测试版本、证据、缺陷和平台例外。

具体命令、SG0 的 RINE 实例和可填写的验收清单见 [适配实操指南](docs/porting-guide.md)。

## 与 Tyranor Next 的约定

宿主和主应用遵守同一套启动契约。兼容现有资产格式的 profile 更新随宿主交付，由已支持相应字段的 TYN 读取。

| 项 | 值 |
| --- | --- |
| 包名 / Action | `com.tyranor.next.impacto` / `com.tyranor.next.impacto.action.RUN` |
| Extras | `com.tyranor.next.impacto.extra.` + `GAME_DIR`、`PROFILE`、`GAME_KEY`、`TITLE`、`SETTINGS`（扁平 JSON，见下） |
| profile | `engine/impacto/profiles.json` 的 `profiles[].id`（宿主只接受这些，`ImpactoRequest.PROFILES` 必须与之相同） |
| 识别规则 | 宿主 0.4.0 起把 `engine/impacto/profiles.json` 打包为 APK 资产 `tyn/profiles.json`，Tyranor Next 从已安装的宿主读取：`detect` 按精确大小写识别 profile；`unsupportedLayouts` 是「像 MAGES. 但没有 profile」的布局（不区分大小写），作为「暂不支持」的游戏列出并用 `tryProfile` 尝试运行。条目是相对游戏目录的路径，最多一层子目录 |
| `GAME_KEY` | `SHA-256(profile + NUL + 游戏目录)` 前 12 字节的小写十六进制；宿主重算，不符即拒绝。校验向量：`/storage/emulated/0/Games/mo6tw` + `mo6tw` → `853382f8b09761cd5c6e475c` |
| 版本 | Tyranor Next 要求宿主 `versionCode` ≥ 3；`mo6tw-pc*` 需要 ≥ 4，`sg-pc` 需要 ≥ 5（手机与视频需要 ≥ 7，用词回复邮件、真结局需要 ≥ 8，EXTRA 需要 ≥ 9）；期望的 `versionCode` 不得高于最新发布 |

入口 Activity 对外导出，所有字段按不可信输入校验（profile 白名单、目录须是共享存储下的规范化路径且不在其他应用的 `Android/data`、`Android/obb` 里、`GAME_KEY` 重算），见 [`engine/impacto/host-apk/README.md`](engine/impacto/host-apk/README.md)。

### 用户设置（`SETTINGS`）

宿主在引擎启动前把这些值合并进该游戏的 `userconfig.toml`：只改下表的键，其余内容与注释保留；无法安全逐行编辑或会产生重复键时先备份为 `userconfig.toml.bak` 再写干净的文件；游戏运行时不改。未知字段与类型不对的字段忽略。

| 字段（JSON） | 类型 | `userconfig.toml` 键 |
| --- | --- | --- |
| `swapConfirmCancel` | bool | `[CommonSettings]` `SwapConfirmCancelButtons` |
| `vsync` | bool | `[GameSettings.<profile>]` `UseVSync` |
| `videoPlayback` | bool | `[AdvancedSettings]` `VideoPlayer`（`FFmpeg` / `None`） |
| `subtitles` | `all`/`translation`/`karaoke` | `[EnhancementsSettings]` `SubtitleConfig` |
| `closeBacklogAtEnd` | bool | `[EnhancementsSettings]` `CloseBacklogWhenReachedEnd` |
| `delusionMouse` | bool | `[EnhancementsSettings.CHLCC]` / `.CCLCC` `DelusionMousePatch`（只对 `chlcc`、`cclcc`） |
| `logLevel` | `off`/`fatal`/`error`/`warning`/`info`/`debug`/`trace` | `[CommonSettings]` `LogLvl` |
| `touchControls` | bool | 宿主自用：是否显示屏幕按键，缺省显示 |
| `debugMode` | bool | `[CommonSettings]` `DebugMode`：适配用的调试模式，三指同按打开，见 [docs/debug-mode.md](docs/debug-mode.md) |

## 屏幕按键与虚拟鼠标

impacto 的触摸手势很少，纯触屏够不到强制快进、快速存档、方向键、F 键等。宿主在游戏画面上叠了一层小的半透明按键面板（宿主自己的 Java，不改引擎，所有 profile 通用）：可拖动、会淡出的悬浮球；按键直接显示键位名（`Enter`、`Bksp`、`E`、`Q`、`F8`……）并分页提供方向键、F1–F12、字母数字与修饰键、鼠标；虚拟鼠标（点＝左键，长按＝右键）。透明度、大小、展开方向等在面板的「设置」里调整。

## 构建与发布

- **本地构建**：见 [`engine/impacto/host-apk/README.md`](engine/impacto/host-apk/README.md)。上游库只能在 Linux／WSL 上构建，宿主 APK 可在 Windows 上打包；迭代补丁用 `tools/impacto/dev-build.sh`（产物不得发布）。
- **发布**：手动运行 [`impacto-host-release`](.github/workflows/impacto-host-release.yml)（需要签名相关 secrets），**始终用同一把密钥签名**；同名标签存在时拒绝覆盖，升级须提高 `versionCode`／`versionName`。
- **完整性**：每个补丁的 SHA-256 记录在 `source-lock.json`，构建与 Gradle 都校验检出恰好等于「固定提交 + 补丁系列」。
- **同步上游**：流程见补丁目录的 [README](engine/impacto/patches/README.md#同步上游升级固定提交)。

## 许可

自有代码 [GPL-2.0](LICENSE)；APK 内的上游 impacto（ISC）、静态链接的 FFmpeg 与 libmspack（LGPL）等见 [`NOTICE.md`](NOTICE.md)，每个发布附带许可证文本包。

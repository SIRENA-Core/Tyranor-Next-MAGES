# CHAOS;HEAD NOAH Steam 版（实验）

`chn-pc` 面向 Steam Windows 原版的日文数据。扫描目录选择同时包含 `Game_Steam.exe` 和 `Data` 文件夹的游戏根目录。Android 按原始大小写打开文件。识别需要 `Data/script.cpk`、`Data/mes00.cpk` 及 profile 挂载的其余 CPK。

文件名及大小写以 Steam App 1961950、depot 1961951 的 manifest `163888218791637590` 为依据。profile 沿用固定版 Impacto 的 `chn` 指令表、字体、对话和界面配置，将封包挂载改为 Steam 版的 `Data/*.cpk`。[Steam depot 文件清单](https://steamdb.info/depot/1961951/)

已验证 Lua profile 加载、封包路径与扫描规则一致以及既有 profile 快照。没有使用 Steam 游戏数据在 Android 真机或模拟器上运行。启动、标题、剧情、视频和具体资源编号仍待验证。上游 NOAH 的存档类型为 `None`，此 profile 沿用该设置。当前适配范围为 Steam 原版日文，英文资源与第三方补丁待单独适配。

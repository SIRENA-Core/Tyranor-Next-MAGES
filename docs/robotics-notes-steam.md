# ROBOTICS;NOTES Steam 日文版（实验）

扫描时选择 `Game.exe` 与多个 CPK 同级的目录。文件名按 Steam 原始大小写识别。

| 游戏 | Profile | 日文文本封包 | Steam depot 与 manifest |
| --- | --- | --- | --- |
| ROBOTICS;NOTES ELITE | `rne-pc` | `s00.cpk` | [1111383](https://steamdb.info/depot/1111383/)，`2620325149094741993` |
| ROBOTICS;NOTES DaSH | `dash-pc` | `mes00.cpk` | [1111393](https://steamdb.info/depot/1111393/)，`5674585402258089295` |

两款 PC 发行版从 `script.cpk` 读脚本，MSB 文本由独立封包挂载。Committee of Zero 的 PC 补丁构建脚本以 `.msb` 处理原版的文本，提供了文本格式的依据。[ELITE 补丁构建脚本](https://github.com/CommitteeOfZero/rne-patch/blob/master/terribuild.ps1) · [DaSH 补丁构建脚本](https://github.com/CommitteeOfZero/rnd-patch/blob/master/terribuild.ps1)

两套 profile 沿用 Impacto 自带的 `rne` 与 `dash` 指令表和启动脚本编号。已核对实际解析出的封包路径、扫描规则和 Lua 快照。缺少 Steam 原版数据的 Android 实测，脚本编号、标题、剧情、3D 场景及音视频表现仍待验证。两套 profile 沿用上游 `SaveDataType.None`，存读档尚未适配。适配范围是 Steam 日文原版。

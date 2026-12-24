# CHAOS;HEAD NOAH（Steam）界面与指令的翻译工具

Steam 版 `Game_Steam.exe`（x64，SHA-256 `c2d0ad68…`）的界面、对话、存档、妄想触发和部分脚本指令，由 `translate_ui.py` 从 Ghidra 反编译机械翻译成 `src/games/noah/noahcode.cpp`、`noahglobals.h`、`noahfuncs.h`。中文版还要重现 LanguageBarrier 对运行中程序的修改，公式和地址取自它的公开源码（[LanguageBarrier64](https://github.com/CommitteeOfZero/LanguageBarrier64) 的 `5988538`），实现在 `patchtext.cpp`，插入点写在 `ui_fixes.py` 的 `REPLACED`、`PATCHED`。原版全局变量保留原来的相对地址（一整块内存 `Emu::Mem` 对应 0x1401b2000..0x141df4000），所以反编译里的地址运算意思不变。绘制、输入、播放器、文件由手写的 `shim.cpp`、`noah.cpp`、`save.cpp` 提供。

生成文件里只带代码实际读取的初始数据（约 40 KB：坐标、颜色、时间、字宽、字形顺序、CG 与音乐编号表）。表的长度和允许跟随的指针表写在 `ui_functions.txt` 的 `d`、`p` 行；表的终点不明时生成器会报错。它还会拦下带 `DXBC`、`RDEF` 标记的着色器，以及 7 个字符以上、以字母开头的连续 ASCII 文字；UTF-16、Shift-JIS、UTF-8 日文和更短的标识拦不住，增加表之后要自己看一遍生成的数据。

| 文件 | 用途 |
| --- | --- |
| `scxdis.py` | 脚本反汇编与检查，操作数格式取自 EXE 的三张指令表 |
| `ghidra/*.java` | 补函数、写回签名、导出推断类型；`DumpRange.java`、`DumpData.java` 用 [`../sg0/ghidra`](../sg0/ghidra) 的 |
| `analyse.py` | 从机器码得到反编译里没有的信息：浮点和栈上参数、每个全局变量的访问宽度 |
| `ui_functions.txt` | 翻译哪些函数（`t`）、哪些由引擎提供（`x`）、额外数据表（`d`） |
| `ui_fixes.py` | 按精确文本修正反编译；找不到要替换的文本就报错 |
| `translate_ui.py` | 生成上面三个文件 |

## 检查脚本

先从 `Data/script.cpk` 与 `languagebarrier/c2script.cpk` 解出 `NNN.scx`（档案里是 CRI 标准封装）：

```
python scxdis.py check <scx 目录>      # 每个文件从标签 0 起的可达代码都要能解析
python scxdis.py dump <文件.scx>
```

## 重新生成

需要 Ghidra，以及 `pip install capstone pefile`。`<dir>` 是仓库外的工作目录，反编译输出不入库。

1. 导入并分析 `Game_Steam.exe`，运行 `MkFuncs.java`，再 `DumpRange.java 140001000 1400e4000 <dir>/all.c`。
2. `python analyse.py Game_Steam.exe <dir>`
3. 以 `Setup.java <dir>` 为 `-preScript` 再导出一次 `all.c`（这次带正确的参数），然后 `DumpGlobalTypes.java 140001000 1400e4000 <dir>/gtypes.txt`、`DumpData.java <dir>/data.txt 1401b2000 141df4000`。
4. `python translate_ui.py <dir> Game_Steam.exe <补丁树>/src/games/noah`

生成文件不要手改。

## 翻译时容易错的地方

- `(float)x` 在 `undefined4` 上是按位解释，不是数值转换（`emu.h` 的 `undefined4` 负责）；`(float)((uint)a ^ (uint)b)` 是改浮点符号。
- 同一个全局变量在不同函数里类型和宽度不同，16 字节复制会写成两句或四句赋值，所以宏按函数区分（`T<n>_`、`W8_`）。
- 寄存器被整数和浮点共用时，Ghidra 会把整数显示成极小的浮点数（`0x52` → `1.14906e-43`），生成器遇到就报错，需在 `ui_fixes.py` 改回。
- 原版靠 C++ 静态构造函数初始化的全局变量（0x140001000 起的一批小函数）不在初始数据里，要在 `Emu::Init` 补。
- Ghidra 把栈上一块缓冲拆成相邻的变量，代码会跨变量写，因此局部变量按名字里的栈偏移放回同一块内存。

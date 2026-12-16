# UV-K6 + F4HWN v4.3 Bandscope 快速上手（美国车载版）

内容整理自 F4HWN 官方 Wiki（Menu / Button functions / Radio operation / Spectrum analyzer），按这台机器的实际配置改写。

官方完整说明：
- Wiki 首页：https://github.com/armel/uv-k5-firmware-custom/wiki
- 菜单：https://github.com/armel/uv-k5-firmware-custom/wiki/Menu
- 按键：https://github.com/armel/uv-k5-firmware-custom/wiki/Button-functions
- 操作：https://github.com/armel/uv-k5-firmware-custom/wiki/Radio-operation
- 频谱图：https://github.com/armel/uv-k5-firmware-custom/wiki/Spectrum-analyzer（页面里有英文 PDF 指南）

> ⚠️ 不要用泉盛原厂写频软件（Quansheng CPS），它会覆盖 F4HWN 的设置。

---

## 1. 两种按法

大多数功能键有两种触发方式，效果一样：
- **F + 数字**：先短按 **F #**，再按数字键
- **长按数字键**

下文写作「F+3 / 长按 3」。

## 2. 最常用操作

| 想做什么 | 怎么按 |
|---|---|
| 切换 频率模式 ⇄ 信道模式 | **F+3 / 长按 3**（VFO/MR） |
| 切换上下两排（主 VFO） | **F+2 / 长按 2**（A/B） |
| 翻信道 / 调频率 | **上 / 下** |
| 调静噪 | **F + 上/下** |
| 扫描信道 | 信道模式下 **长按 \***；扫描中再长按 \* 在 列表1 / 列表2 / 全部 之间切换 |
| 停止扫描 | **EXIT** 或 **PTT**（PTT 停下会停在最后收到的信道） |
| 扫描时临时跳过某信道 | 扫描中 **长按 M** |
| 打开频谱图 | **F+5** |
| 键盘锁 / 解锁 | **长按 F #** |
| 手电筒 / 自定义 | 侧键 1、侧键 2（菜单 F1Shrt/F1Long/F2Shrt/F2Long 可改） |
| 切换功率 | **F+6 / 长按 6** |
| 进菜单 | 短按 **M**；数字键可直接输入菜单编号跳转 |

## 3. 这台机器的信道表

| 信道 | 内容 | 扫描列表 |
|---|---|---|
| 1–7 | NOAA 天气 WX1–7 | 列表 2 |
| 8 | **CB19 TRUCK**（高速 / 卡车，AM） | 列表 1 |
| 9 | CB09 EMERG（紧急，AM） | 列表 1 |
| 10 | CB17（AM） | 列表 1 |
| 11–15 | MURS 1–5 | 列表 1 |
| 16–37 | FRS / GMRS 1–22 | 列表 1 |
| 38–39 | 业余 146.52 / 446.00 呼叫频率 | 列表 1 |

- 听卡车：切到信道模式，翻到 8（CB19）。CB 在 27 MHz，这台机器灵敏度一般，原装天线只能听到附近。
- 听天气：扫描列表 2（菜单 **SList** 选 LIST [2]，再长按 \*），或直接翻到 1–7 找本地最强的那个。
- 扫路上的对讲：**SList** 选 LIST [1]，长按 \*。
- 把某信道加入 / 移出扫描列表：选中该信道，**长按 5**，信道名右边的 1 / 2 标记会轮换。

## 4. 频谱图（Bandscope）

**F+5** 打开，以当前频率 / 信道为中心扫一段频谱。

| 键 | 作用 |
|---|---|
| 上 / 下 | 移动频率 |
| 1 / 7 | 加大 / 减小每根柱子的间隔 |
| 2 / 8 | 加大 / 减小上下键移动的步长 |
| 4 | 切换柱子数量 |
| 5 | 输入起始频率（MHz，\* 是小数点） |
| 3 / 9 | 调纵轴最大 dB |
| 6 | 切换接收带宽 |
| 0 | 切换 FM / AM / USB |
| \* / F | 加 / 减静噪 |
| 侧键 1 | 把当前频率排除出扫描 |
| PTT | 进入「最后收到的频率」详细监听页 |
| EXIT | 退出 |

小技巧：频率模式下把上下两排分别设成起止频率，**长按 5** 出现 ScnRng，再 F+5，频谱图就只扫这个范围。

## 5. 发射安全（重要）

- 隐藏菜单 **F Lock**（关机后按住 **PTT + 侧键 1** 开机）选发射频段：
  - 没有业余执照 → **DISABLE ALL**
  - 有执照 → **FCC HAM**（144–148 / 420–450 MHz）
- 每个信道的 **TXLock** 必须是 **ON**，F Lock 才对它生效。TXLock = OFF 等于给这个信道开例外，可以绕过 F Lock 发射。
- 信道在频段外、TXLock 为 ON 时，信道名左边会显示一个**小锁**——这就对了。
- 用 CHIRP 改信道时，它默认把 TXLock 设为 OFF。改信道请改 `channels/us_car.csv`，再运行：
  `.\.venv\Scripts\python tools\chirp_program.py --port COM60 channels\us_car.csv --write`
  这个脚本会自动把 TXLock 设为 ON。

## 6. 车上建议设置（菜单）

| 菜单 | 建议 |
|---|---|
| SetInv | OFF（屏幕不反转；夜里想要反转可开） |
| SetLck | KEYS + PTT（锁键时 PTT 也锁，防误发射） |
| SetOff | OFF（插车充时不进深度休眠）；用电池时可设 30 分钟左右省电 |
| RxMode | DUAL RX RESPOND（两排同时守听） |
| ScnRev（24 号） | CARRIER（信号结束后继续扫） |
| SetGUI | TINY（小字，信息多） |
| Power | LOW 1 |
| BatTyp（隐藏菜单） | 按电池标签选 1600 / 2200 / 3500 mAh |

关于 SetOff：设定时间内没有收发、没按键就会休眠；休眠前屏幕会闪 10 秒，休眠后屏幕全黑、天线座红灯闪；收到信号、按 PTT 或任意键会唤醒。

## 7. 状态栏缩写

| 显示 | 意思 |
|---|---|
| MO / DW / DWR / XB | RxMode：仅主 / 主发双收 / 双收自动回复 / 跨段 |
| CL / OP | PTT 模式：CLASSIC / ONEPUSH |
| PS | 省电开启 |
| VX | VOX 开启（Bandscope 版无 VOX） |
| 反色 1 / ALL 加 >< | 正在扫描列表 1 / 全部信道 |
| 锁图标 | 键盘已锁 |

## 8. 恢复与备份

| 情况 | 怎么做 |
|---|---|
| 再备份一次 | `.\.venv\Scripts\python tools\uvk_backup.py --port COM60 dump` |
| 信道写坏了 | 用 CHIRP 打开 `backups/20261216-020156-chirp/chirp_before.img` 上传，或改 CSV 重写 |
| 想刷回原厂 | 按住 PTT 开机进刷机模式，用 `tools/uvk_flash.py` 刷原厂 K6 3.00.22 packed 文件（先不加 `--flash` 检查一遍） |
| 设置乱了 | 隐藏菜单 Reset → VFO（只清信道设置）；**ALL 会清空全部设置，慎用** |
| 校准数据 | 在 `backups/20261216-013434/calibration_1E00_2000.bin`，务必异地保存一份 |

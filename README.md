# uv-k6-us-notes

泉盛 **UV-K6**（2025 年新批次）在**美国车载**使用的个人折腾心得：备份校准 → 刷 F4HWN → 写美国信道表。
附带几个小脚本，全部走 K 头写频线，Windows 下实测可用。

> 个人笔记，不保证适用于所有批次。刷机、写频前先备份；发射前确认自己有相应执照。

## 目录

| 路径 | 内容 |
|---|---|
| [MANUAL.md](MANUAL.md) | **中文快速上手手册**：按键、扫描、频谱图、发射安全、车上推荐设置 |
| `channels/us_car.csv` | 美国车载信道表（NOAA / CB / MURS / FRS-GMRS / 业余呼叫），CHIRP 通用 CSV |
| `channels/cmh_air.csv` | 哥伦布（CMH / LCK / OSU / TZR）航空信道，AM，只收（`tools/make_cmh_air_csv.py` 生成） |
| `tools/uvk_backup.py` | 只读：握手、探测、读引导程序版本、整片 EEPROM 备份 |
| `tools/uvk_flash.py` | 刷固件（F4HWN 网页刷机代码的 Python 移植，默认只检查） |
| `tools/chirp_program.py` | 用 CHIRP 核心库 + F4HWN 驱动写信道，自动把 TXLock 设为 ON |
| `tools/make_us_car_csv.py` | 生成 `us_car.csv` |
| `tools/losehu_bl_info.py` | 离线解析 losehu 多系统引导的 512 KB 备份，列出 / 提取各个系统 |
| `chirp/` | F4HWN v4.3 官方 CHIRP 驱动 |
| `firmware/` | F4HWN v4.3 Bandscope 固件 |
| `backups/` | 这台机器的备份（含出厂校准）；`backups/k5-2/` 是第二台 |

## 心得摘要

1. **先备份校准。** 校准区 0x1E00–0x1FFF 是每台机器出厂单独调的，丢了没法从别的机器补。读 8 KiB EEPROM 就够了（更高地址是镜像）。
2. **我这台是 V1 架构**（DP32G030）。原厂固件 `3.00.22`，引导程序 `3.00.02`。网上说的 "2025 新版换 PY32 主控" 至少不适用于这台；判断方法是进刷机模式，看引导程序发出的信息（`uvk_backup.py bootinfo`）。
3. **固件选 F4HWN Bandscope 版**：有频谱图，没有 FM 收音机和 VOX，车上正合适。F4HWN 的固件版本号以 `*` 开头，引导程序 3.00.02 能直接通过版本检查。
4. **网页刷机需要 Chrome / Edge 的 WebSerial**。用不了就用 `tools/uvk_flash.py`，它和网页刷机工具解出的固件逐字节一致。
5. **固件和信道是分开写的**：固件在 MCU Flash（刷机模式写），信道和设置在 EEPROM（正常开机用 CHIRP 写）。刷固件不会动信道和校准。
6. **TXLock 是大坑**：F4HWN 只有在信道 TXLock=ON 时才让 F Lock 发射频段锁生效。CHIRP 驱动默认写 OFF，等于这个信道绕过频段锁。用 `chirp_program.py` 写可以自动处理。
7. **美国用法**：这台机器没有 CB / FRS / GMRS / MURS 的 FCC 认证，这些频段只收不发。F Lock 没执照选 `DISABLE ALL`，有执照选 `FCC HAM`。CB 27 MHz 能收，但灵敏度一般。高速巡警多为 P25 数字，收不了。
8. **不要用泉盛原厂 CPS 写频**，它会覆盖 F4HWN 的设置。

## 这台机器

| 项目 | 值 |
|---|---|
| 型号 | UV-K6（2025.11 批次） |
| SN | `QK6025081109294` |
| IC ID / FCC ID | 30518-UVK5 / XBPUV-K5 |
| 写频线 | Prolific PL2303 → `COM60`，38400 |
| 原厂固件 / 引导程序 | `3.00.22` / `3.00.02` |
| 现在的固件 | **F4HWN v4.3 Bandscope** |

## 第二台：UV-K5 改 4Mbit + losehu 多系统

| 项目 | 值 |
|---|---|
| 型号 / SN | UV-K5（2023.10 批次） / `QK5202301017899` |
| 改装 | EEPROM 换成 4 Mbit（512 KB），刷了 losehu 的多系统引导 [uv-k5-bootloader-custom](https://github.com/losehu/uv-k5-bootloader-custom)（`L_BL002`） |
| 写频线 | 同一根 PL2303 → `COM61`（换了 USB 口，编号就变） |
| 4 个系统 | 1 `LOSEHU132H` · 2 原厂 `3.00.22` · 3 `CEC_0.3V` · 4 `IJV MOD` |

要点：

- **开机先进选系统菜单时串口不工作**，进入某个系统后才能握手。
- **读 512 KB 要用 LOSEHU 的扩展读命令 `0x052B`**（32 位地址）。标准 `0x051B` 只有 16 位地址，最多 64 KB：
  `uvk_backup.py --port COM61 dump --ext --size 0x80000`，约 10 分钟，读两遍比对。
- 存储布局：0x00000–0x3FFFF 是四个系统**共用**的信道 / 设置 / 校准 / 字库；0x40000 是系统目录（数量、每项 32 字节：名字 + 起止地址）；0x41000 是第二级引导；0x44000 往后存四个固件，**已经满了**（只剩不到 1 KB）。
- **0x1FF0 是公用字节**：引导程序把它当启动模式标记，而 egzumer 系固件（LOSEHU、F4HWN）每次开机都把编译选项写到 0x1FF0–0x1FF1（这台现在是 LOSEHU 写的 `01 13`）。现有系统和引导共存正常，F4HWN 也只是读改写这 8 字节，风险和 LOSEHU 相当。但**别用会整段写回 0x1E00–0x2000 的「恢复校准」工具**。
- 换系统用 losehu 的网页工具 k5web（k5.vicicode.com，需要 Chrome / Edge）。存储已满，换任何一个都要重排四个位置。
- 整片 512 KB 备份和提取出的固件里有原厂 / 第三方闭源固件，**只留在本机，不进仓库**（见 `.gitignore`）。仓库里只有前 8 KB 的分区文件和 `manifest.json`（含整片的 SHA-256）。

## 环境

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

CHIRP 官方下载站有 Cloudflare 验证，`requirements.txt` 改从 CHIRP 的 GitHub 源码安装核心库，不需要图形界面。

## 常用命令

连接要点：电台关机 → K 头插到底 → 开机。报 `no reply from radio` 基本都是 K 头没插紧或 COM 口选错。

```powershell
# 握手 / 完整备份（读两遍比对）
.\.venv\Scripts\python tools\uvk_backup.py --port COM60 hello
.\.venv\Scripts\python tools\uvk_backup.py --port COM60 dump

# 读引导程序版本（先按住 PTT 开机进刷机模式；只听不发）
.\.venv\Scripts\python tools\uvk_backup.py --port COM60 bootinfo

# 刷固件（刷机模式；不加 --flash 只检查）
.\.venv\Scripts\python tools\uvk_flash.py --port COM60 firmware\f4hwn.bandscope.packed.v4.3.bin
.\.venv\Scripts\python tools\uvk_flash.py --port COM60 firmware\f4hwn.bandscope.packed.v4.3.bin --flash

# 写信道（正常开机；不加 --write 只预演）
.\.venv\Scripts\python tools\chirp_program.py --port COM60 channels\us_car.csv
.\.venv\Scripts\python tools\chirp_program.py --port COM60 channels\us_car.csv --write
```

## 信道表 `channels/us_car.csv`

| 位置 | 内容 | 扫描列表 |
|---|---|---|
| 1–7 | NOAA 天气 WX1–7 | 2 |
| 8–10 | CB19 卡车 / CB9 紧急 / CB17（AM） | 1 |
| 11–15 | MURS 1–5 | 1 |
| 16–37 | FRS / GMRS 1–22 | 1 |
| 38–39 | 业余 146.52 / 446.00 呼叫频率 | 1 |

## 备份文件

`backups/<时间戳>/`：`eeprom_full_0000_2000.bin`（完整镜像）、`channels_*`、`settings_*`、`calibration_1E00_2000.bin`、`manifest.json`（SHA-256）。
最初的原厂状态备份在 `backups/20261216-013434/`，`device_info.json` 里有铭牌信息。

## 折腾记录

- **2026-12-16 备份**：原厂 3.00.22，读两遍一致 → `backups/20261216-013434/`。
- **2026-12-16 刷机**：F4HWN v4.3 Bandscope（SHA-256 `1246DEF1…C14C`）。刷完只有 0x1FF0–0x1FF1 两个空闲字节被 F4HWN 用掉，出厂校准没动 → `backups/20261216-015110/`。
- **2026-12-16 写频**：39 个美国信道，TXLock 全部设为 ON。写入前的镜像在 `backups/20261216-020156-chirp/chirp_before.img`。读回结果与预期逐字节一致，校准没动 → `backups/20261216-020211/`。
- **2026-12-16 第二台备份**：UV-K5 4Mbit，跑 LOSEHU132H，扩展读 512 KB 两遍一致 → `backups/k5-2/20261216-160901/`。

# UV-K6 (2025.11 硬件) 校准 / 配置备份

泉盛 UV-K6 的**只读**备份工具和备份数据。脚本只发送“握手”(0x0514)和“读 EEPROM”(0x051B)两条命令，**从不写入电台**。

## 本机实测信息（2026-12-16）

| 项目 | 值 |
|---|---|
| 型号 | UV-K6（2025.11 硬件） |
| SN | `QK6025081109294` |
| IC ID | 30518-UVK5 |
| FCC ID | XBPUV-K5 |
| 写频线 | Prolific PL2303 (USB VID 067B / PID 2303) → `COM60` |
| 波特率 | 38400 |
| 电台固件 | `3.00.22`（原厂） |
| 引导程序 (bootloader) | `3.00.02`（`tools/uvk_backup.py bootinfo` 只听不发读出） |
| 可读地址空间 | 8 KiB（0x0000–0x1FFF），更高地址是镜像：0x2000 = 0x0000，0xFF80 = 0x1F80 |
| 两次读取一致 | 是 |

所以这台新硬件通过串口对外暴露的仍是经典的 8 KiB 布局，**不是** 64 KiB。

## 备份文件结构

`backups/<时间戳>/` 下：

| 文件 | 地址 | 内容 |
|---|---|---|
| `eeprom_full_0000_2000.bin` | 0x0000–0x1FFF | **完整镜像**（恢复时用这个） |
| `channels_0000_0C80.bin` | 0x0000–0x0C7F | 200 个信道（每个 16 字节） |
| `settings_0C80_1E00.bin` | 0x0C80–0x1DFF | VFO、信道属性、信道名、菜单设置 |
| `calibration_1E00_2000.bin` | 0x1E00–0x1FFF | **校准数据**：静噪/RSSI 门限、发射功率表、电池 ADC 点等 |
| `manifest.json` | — | 固件版本、时间、SHA-256 |
| `device_info.json` | — | 机身铭牌：型号、SN、IC ID、FCC ID |

校准区（0x1E00）是每台机器出厂单独调出来的，丢了无法从别的机器拷贝，**请另存到网盘等异地位置**。

## 使用方法

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt

# 握手，看固件版本
.\.venv\Scripts\python tools\uvk_backup.py --port COM60 hello

# 探测地址空间
.\.venv\Scripts\python tools\uvk_backup.py --port COM60 probe

# 读引导程序版本：先按住 PTT 开机进刷机模式（只监听，不发送）
.\.venv\Scripts\python tools\uvk_backup.py --port COM60 bootinfo

# 完整备份（读两遍并比对）
.\.venv\Scripts\python tools\uvk_backup.py --port COM60 dump
```

连接要点：手台关机 → K 头插到底 → 正常开机（不用按 PTT）→ 运行脚本。
报 `no reply from radio` 基本都是 K 头没插紧或 COM 口选错。

## 注意

- 这个仓库只做备份，不提供写入。以后要恢复校准，用 CHIRP / UVTools2 / k5prog 之类工具的“写校准”功能，并且**只写 0x1E00–0x1FFF 这一段**，不要用别的机器的文件。
- 刷第三方固件（egzumer、F4HWN 等）之前先确认它支持这台 2025.11 新硬件，再刷；刷之前跑一次 `dump`。

## 固件选择（已定）

- 固件：**F4HWN v4.3 Bandscope 版**（保留频谱图，不要 FM 收音机 / VOX）
- 刷机页（Chrome/Edge，进刷机模式后点 Flash firmware 选 COM60）：
  `https://armel.github.io/uvtools/?firmwareURL=https://github.com/armel/uv-k5-firmware-custom/raw/main/archive/f4hwn.bandscope.packed.v4.3.bin`
- 固件内嵌版本 `*F4HWN v4.3`，`*` 开头可通过引导程序 3.00.02 的版本检查。

## 写频（信道）和固件是分开的

| | 存在哪 | 用什么写 |
|---|---|---|
| 固件 | MCU 内部 Flash | 刷机模式（按住 PTT 开机）+ 网页刷机 |
| 信道 / 设置 | EEPROM 0x0000–0x1DFF | 正常开机 + CHIRP |
| 校准 | EEPROM 0x1E00–0x1FFF | 一般不动 |

刷完固件后用 CHIRP 写频：
1. 从 F4HWN v4.3 release 下载 `uvk5_egzumer_f4hwn_ver_4_3_0.py`（CHIRP 驱动）。
2. CHIRP：Help → 勾选 Developer mode → 重启 → File → Load Module 选这个 .py。
3. Radio → Download From Radio（先下载一次，存成 .img 备份）。
4. File → Import 选 `channels/us_car.csv`，导入到信道里，再 Upload To Radio。

### `channels/us_car.csv`（美国车载，39 个信道，全部只收不发）

| 位置 | 内容 |
|---|---|
| 1–7 | NOAA 天气 WX1–WX7 |
| 8–10 | CB 19（高速/卡车）、CB 9（紧急）、CB 17，AM |
| 11–15 | MURS 1–5 |
| 16–37 | FRS/GMRS 1–22 |
| 38–39 | 业余 2m 146.52 / 70cm 446.00 呼叫频率 |

所有信道 Duplex=off（禁止发射）：这台机器没有 FRS/GMRS/MURS/CB 的 FCC 认证，业余频段需要执照。
有业余执照的话，在 CHIRP 里把 38–39 的 Duplex 改成空即可发射。
重新生成：`.\.venv\Scripts\python tools\make_us_car_csv.py channels\us_car.csv`

## 刷机记录

- 2026-12-16：刷入 **F4HWN v4.3 Bandscope**（`firmware/f4hwn.bandscope.packed.v4.3.bin`，SHA-256 `1246DEF1…C14C`）。
  - 内置浏览器打不开 WebSerial 选口窗口，改用 `tools/uvk_flash.py`。它是 armel.github.io/uvtools 刷机代码的逐行 Python 移植，解出的固件和网页逐字节一致。
  - 刷后握手：`F4HWN v4.3`。
  - 刷后备份 `backups/20261216-015110/`：信道区不变；整片只有 0x1FF0–0x1FF1 两个字节变了（原来是 FF，空闲区，F4HWN 拿来存它自己的设置），出厂校准 0x1E00–0x1F8F 完全没动。
- 刷回原厂：用同一个脚本刷原厂 K6 3.00.22 的 packed 文件（`--flash` 之前先不加参数跑一遍做检查）。
- 2026-12-16：用 `tools/chirp_program.py`（CHIRP 核心库 + F4HWN v4.3 官方 CHIRP 驱动）写入 `channels/us_car.csv` 的 39 个信道。
  - 写前镜像 `backups/20261216-020156-chirp/chirp_before.img`，可用 CHIRP 打开后上传恢复。
  - 每个信道强制 **TXLock=ON**：F4HWN 只在 TXLock=ON 时才让 F Lock 发射频段锁对该信道生效，CHIRP 驱动默认是 OFF。
  - 扫描列表：NOAA 在列表 2，其余在列表 1。
  - 读回 `backups/20261216-020211/`：0x0000–0x1CFF 与预期镜像逐字节一致；出厂校准 0x1E00–0x1FEF 与最初备份一致。

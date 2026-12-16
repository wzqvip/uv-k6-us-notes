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

# UNIHIKER K10 Music Player / 行空板 K10 音乐播放器

A TF-card WAV music player built on **DFRobot UNIHIKER K10** (ESP32-S3 + MicroPython), with an external EC11 rotary encoder and two push buttons.

基于 **DFRobot 行空板 K10**（UNIHIKER K10，ESP32-S3 + MicroPython）的 TF 卡 WAV 音乐播放器，外接 EC11 旋转编码器和两个按钮。

> This repo also documents a failed direction: I tried to turn it into a CD player, but the UNIHIKER K10 has no USB Host capability and cannot drive an optical drive. See [postmortem](docs/K10-CD-Player-Postmortem.md).
>
> 仓库同时记录了一个失败的方向：原本想做成 CD 播放器，最后确认行空板 K10 没有 USB Host 能力，接不了光驱。详见[踩坑总结](docs/K10-CD-Player-Postmortem.md)。

## Features / 功能

- TF-card directory tree browsing / TF 卡目录树浏览，支持子目录
- Rotary encoder: scroll list, adjust volume / 旋转编码器：滚动列表、调节音量
- Red button: enter folder / play / pause / 红按钮：进入目录 / 播放 / 暂停
- Blue button: go up one level / next track / 蓝按钮：返回上级 / 下一曲
- Encoder push button: stop playback / 编码器按键：停止播放
- Long-press red button 3s to exit / 长按红按钮 3 秒退出
- Software volume 0–100, applied in real time / 软件音量 0–100，实时生效
- Audio format: WAV, 16 kHz / 16-bit / mono PCM / 播放格式：WAV，16kHz / 16bit / 单声道
- Companion apps: pomodoro, camera, photo viewer, benchmark, pin monitor / 配套程序：番茄钟、相机、照片浏览、跑分、引脚监视

## Hardware / 硬件

| Item / 器件 | Notes / 说明 |
|---|---|
| UNIHIKER K10 (行空板 K10) | ESP32-S3, firmware V0.9.8 |
| EC11 encoder module / EC11 编码器模块 | A / C / B + VCC / GND |
| Push button modules ×2 / 按钮模块 ×2 | VCC / GND / OUT, red and blue |
| Breadboard + jumper wires / 面包板 + 杜邦线 | male-to-female, female-to-female |
| 18650 battery / 18650 电池 | PH2.0 plug, 3.7V, with protection board |

### Wiring / 接线

| Device / 器件 | Pin | Connect to / 接到 |
|---|---|---|
| Encoder / 编码器 | VCC | 3.3V |
| | GND, C | GND |
| | A | P0 |
| | B | P1 |
| Red button / 红按钮 | VCC / GND / OUT | 3.3V / GND / P2 |
| Blue button / 蓝按钮 | VCC / GND / OUT | 3.3V / GND / P3 |

Notes / 注意：

- The encoder module may be silkscreened `5V`, but it must be powered from 3.3V — A/B go straight into the SoC pins. / 编码器模块丝印可能写 `5V`，必须接 3.3V，A/B 信号直接进 IO。
- Check the silkscreen on button modules; pin order varies between vendors. / 按钮模块针脚顺序按丝印接，不同厂家不一样。
- The encoder `C` pin is the common terminal and must be tied to GND separately. / 编码器 `C` 是公共端，必须单独接 GND。

## Deploy / 部署

### 1. Install dependency / 安装依赖

```bash
pip install pyserial
```

### 2. Configure serial port / 配置串口

Edit `PORT` in `tools/k10_repl.py` (find it in Windows Device Manager):

修改 `tools/k10_repl.py` 里的 `PORT`（在 Windows 设备管理器里查）：

```python
PORT = "COM9"
```

`k10_repl.py` patches pyserial so that opening the port does not toggle DTR/RTS. This avoids a hot reset that can hang the K10 display driver. / `k10_repl.py` 屏蔽了 pyserial 打开串口时拉 DTR/RTS 的行为，避免热复位把行空板 K10 的屏幕驱动卡死。

### 3. Flash the files / 部署文件

```bash
python tools/deploy_file.py apps/launcher.py /main.py
python tools/deploy_file.py apps/app_player2.py /app_player2.py
python tools/deploy_file.py apps/app_pomodoro.py /app_pomodoro.py
python tools/deploy_file.py apps/app_camera.py /app_camera.py
python tools/deploy_file.py apps/app_photos.py /app_photos.py
python tools/deploy_file.py apps/app_bench.py /app_bench.py
```

### 4. Reboot / 重启

Power-cycle the board. The `SELECT APP` menu appears; use the on-board A/B buttons to pick an app. / 断电重插，出现 `SELECT APP` 菜单后用板载 A/B 选择程序。

## Repository Layout / 目录结构

```
apps/            On-device apps, flashed to the K10 internal flash / 板端程序
  launcher.py    App launcher, deployed as /main.py / 启动器
  app_player2.py Music player (main app) / 音乐播放器（主程序）
  app_pomodoro.py
  app_camera.py
  app_photos.py
  app_bench.py
  app_btn.py     Button test / 按钮测试
  app_enc.py     Encoder test / 编码器测试
  app_pinmon.py  Pin monitor / 引脚监视
audio_debug/     I2S bit-width / speed experiments / I2S 位宽与速度调试
tools/           Serial helper and deploy scripts / 串口工具与部署脚本
docs/            Postmortem / 踩坑记录
audio/           Test tone, 440 Hz 16 kHz 16-bit mono / 测试音
```

## Key Notes / 关键实现

### I2S bit width / I2S 位宽

The UNIHIKER K10 I2S defaults to `bits=32`. Writing 16-bit PCM into a 32-bit frame plays at **2× speed**. Use 16-bit mode: / 行空板 K10 的 I2S 默认 `bits=32`，写 16bit PCM 会变成 **2 倍速**。正确配置：

```python
speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=16,
                 format=0, rate=rate, ibuf=64000)
speaker.i2s.write(pcm_data)
```

### Software volume / 软件音量

`speaker` has no `set_volume`; volume is applied by scaling PCM samples. / `speaker` 没有 `set_volume`，音量靠缩放 PCM 采样实现：

```python
a = array.array("h")
a.frombytes(d)
for i in range(len(a)):
    a[i] = a[i] * vol // 100
speaker.i2s.write(a.tobytes())
```

### Encoder decoding / 编码器解码

State machine + 3 ms debounce + divide-by-8 (each detent produces 8 valid transitions). / 状态机 + 3ms 去抖 + 8 分频（每个定位格产生 8 次合法状态转换）：

```python
TRANS = {
    (3, 1): 1, (1, 0): 1, (0, 2): 1, (2, 3): 1,
    (3, 2): -1, (2, 0): -1, (0, 1): -1, (1, 3): -1,
}
```

### Paths / 路径

Files on the SD card must be opened with the full path `/sd/PLAY/xxx.wav`. Do not strip the mount point. / 用 Python `open()` 读 SD 卡文件必须用完整路径 `/sd/PLAY/xxx.wav`，不能截掉挂载点。

## Limitations / 已知限制

| Limitation / 限制 | Reason / 原因 |
|---|---|
| No USB optical drive / U disk / 不能接 USB 光驱、U 盘 | Firmware has no USB Host stack; Type-C is device-only / 固件无 USB Host 栈，Type-C 是设备口 |
| No Bluetooth audio / 不能蓝牙音频 | No Bluetooth stack in firmware; ESP32-S3 has no Classic BT / 固件无蓝牙协议栈，ESP32-S3 无经典蓝牙 |
| No headphone jack / 不能直插耳机 | No jack on board; NS4168 is BTL output / 板子没有耳机座，NS4168 是 BTL 差分输出 |
| 16 kHz mono WAV only / 只支持 16k 单声道 WAV | Hardware audio path limitation / 硬件音频通路限制 |

## Article / 相关文章

- [Using the UNIHIKER K10 as a CD Player: From High Hopes to a Physical Dead End / 用行空板 K10 做一台 CD 播放器：从满怀期待到确认物理不可行](docs/K10-CD-Player-Postmortem.md)

## License

MIT

# v1.0.0 — K10 Music Player / 行空板 K10 音乐播放器

第一个可用版本：TF 卡 WAV 播放器，外接 EC11 编码器和红蓝按钮，运行在 DFRobot 行空板 K10（UNIHIKER K10）上。

First usable release: a TF-card WAV player with an external EC11 rotary encoder and two push buttons, running on DFRobot UNIHIKER K10 (ESP32-S3 + MicroPython).

## Features / 功能

- TF 卡目录树浏览，支持子目录 / Directory tree browsing on the TF card
- 编码器滚动列表、播放中调音量 / Encoder scrolls the list and adjusts volume during playback
- 红按钮：进入目录 / 播放 / 暂停 / Red button: enter folder / play / pause
- 蓝按钮：返回上级 / 下一曲 / Blue button: go up one level / next track
- 编码器按键：确认（浏览时）/ 停止（播放时）/ Encoder push: confirm in browse mode, stop in play mode
- 软件音量 0–100，实时生效 / Software volume 0-100, applied in real time
- 长按红按钮 3 秒退出 / Long-press red button for 3 seconds to exit
- 音频格式：WAV，16kHz / 16bit / 单声道 / Audio: WAV, 16 kHz / 16-bit / mono
- 配套程序：番茄钟、相机、照片浏览、性能跑分、引脚监视 / Companion apps: pomodoro, camera, photo viewer, benchmark, pin monitor

## Fixes in this release / 本版修复

- I2S 位宽从 32 位改为 16 位，修复倍速播放 / I2S bit width changed from 32 to 16, fixing 2x playback speed
- SD 卡文件改用完整路径打开，修复选歌无声 / SD files opened with full paths, fixing silent playback
- 编码器按键加入确认功能 / Encoder push button now works as confirm

## Known limitations / 已知限制

- 不能接 USB 光驱、U 盘（固件无 USB Host 栈，Type-C 是设备口）/ No USB host support
- 不能蓝牙音频（固件无蓝牙协议栈）/ No Bluetooth audio
- 不能直插耳机（无耳机座，NS4168 为 BTL 输出）/ No headphone jack
- 只支持 16kHz 单声道 WAV / 16 kHz mono WAV only

## Deploy / 部署

```bash
pip install pyserial
# 修改 tools/k10_repl.py 里的 PORT
python tools/deploy_file.py apps/launcher.py /main.py
python tools/deploy_file.py apps/app_player2.py /app_player2.py
```

断电重启，菜单选 `player2`。

## Docs / 文档

- [README](https://github.com/sunkaiwei-powershell/k10-player/blob/main/README.md)
- [Postmortem: why the CD player plan failed / 踩坑总结](https://github.com/sunkaiwei-powershell/k10-player/blob/main/docs/K10-CD-Player-Postmortem.md)

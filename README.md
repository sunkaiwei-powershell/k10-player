# K10 Music Player

用 DFRobot 行空板 K10（ESP32-S3 + MicroPython）做的一台 TF 卡音乐播放器，带外接旋转编码器和红蓝按钮。

> 这个仓库同时记录了一个失败的方向：原本想把它做成 CD 播放器，最后确认 K10 没有 USB Host 能力，接不了光驱。详细分析见 [踩坑总结](docs/K10做CD播放器踩坑总结.md)。

## 功能

- TF 卡目录树浏览，支持子目录
- 旋转编码器滚动列表、调节音量
- 红按钮：进入目录 / 播放 / 暂停
- 蓝按钮：返回上级 / 下一曲
- 编码器按键：停止播放
- 长按红按钮 3 秒退出
- 软件音量 0–100，实时生效
- 播放格式：WAV（16kHz / 16bit / 单声道 PCM）

配套程序：番茄钟、相机拍照、照片浏览、性能跑分、引脚监视。

## 硬件

| 器件 | 说明 |
|---|---|
| 行空板 K10 | ESP32-S3，V0.9.8 固件 |
| EC11 编码器模块 | A/C/B + VCC/GND 五针 |
| 按钮模块 ×2 | VCC/GND/OUT 三针，红、蓝各一 |
| 面包板 + 杜邦线 | 公对母、母对母 |
| 18650 电池 | PH2.0 插头，3.7V，带保护板 |

### 接线

| 器件 | 引脚 | 接到 |
|---|---|---|
| 编码器 | VCC | 3.3V |
| | GND、C | GND |
| | A | P0 |
| | B | P1 |
| 红按钮 | VCC / GND / OUT | 3.3V / GND / P2 |
| 蓝按钮 | VCC / GND / OUT | 3.3V / GND / P3 |

注意：

- 编码器模块丝印可能写 `5V`，必须接 3.3V，A/B 信号直接进 IO
- 按钮模块的针脚顺序按丝印接，不同厂家不一样
- 编码器模块的 `C` 是公共端，必须单独接 GND

## 部署

### 1. 安装依赖

```bash
pip install pyserial
```

### 2. 连接串口

修改 `tools/k10_repl.py` 里的 `PORT`：

```python
PORT = "COM9"   # Windows 设备管理器里的端口号
```

`k10_repl.py` 已屏蔽 pyserial 打开端口时拉 DTR/RTS 的行为，避免热复位导致 K10 卡在屏幕驱动里。

### 3. 部署文件

```bash
python tools/deploy_file.py apps/launcher.py /main.py
python tools/deploy_file.py apps/app_player2.py /app_player2.py
python tools/deploy_file.py apps/app_pomodoro.py /app_pomodoro.py
python tools/deploy_file.py apps/app_camera.py /app_camera.py
python tools/deploy_file.py apps/app_photos.py /app_photos.py
python tools/deploy_file.py apps/app_bench.py /app_bench.py
```

### 4. 重启进入菜单

断电重插，出现 `SELECT APP` 菜单后用板载 A/B 选择程序。

## 目录结构

```
apps/            板端程序，部署到 K10 内部 flash
  launcher.py    启动器，部署为 /main.py
  app_player2.py 音乐播放器（主程序）
  app_pomodoro.py
  app_camera.py
  app_photos.py
  app_bench.py
  app_btn.py     按钮测试
  app_enc.py     编码器测试
  app_pinmon.py  引脚监视
audio_debug/     I2S 位宽/速度调试程序
tools/           串口工具与部署脚本
docs/            踩坑记录
audio/           测试音（440Hz，16kHz 16bit 单声道）
```

## 关键实现说明

### I2S 位宽

K10 的 I2S 默认配置是 `bits=32`，但直接写 16bit PCM 数据会变成 **2 倍速播放**。正确配置：

```python
speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=16,
                 format=0, rate=rate, ibuf=64000)
speaker.i2s.write(pcm_data)
```

### 软件音量

`speaker` 模块没有 `set_volume`，音量靠缩放 PCM 实现：

```python
a = array.array("h")
a.frombytes(d)
for i in range(len(a)):
    a[i] = a[i] * vol // 100
speaker.i2s.write(a.tobytes())
```

### 编码器解码

状态机 + 3ms 去抖 + 8 分频（每个定位格产生 8 次合法状态转换）：

```python
TRANS = {
    (3, 1): 1, (1, 0): 1, (0, 2): 1, (2, 3): 1,
    (3, 2): -1, (2, 0): -1, (0, 1): -1, (1, 3): -1,
}
```

### 路径

用 Python `open()` 读 SD 卡文件必须用完整路径 `/sd/PLAY/xxx.wav`，不能截掉挂载点。

## 已知限制

| 限制 | 原因 |
|---|---|
| 不能接 USB 光驱 / U 盘 | 固件无 USB Host 栈，Type-C 是设备口 |
| 不能蓝牙音频 | 固件无蓝牙协议栈，ESP32-S3 无经典蓝牙 |
| 不能直插耳机 | 板子没有耳机座，NS4168 是 BTL 差分输出 |
| 只支持 16k 单声道 WAV | 硬件音频通路限制 |

## 相关文章

- [用行空板 K10 做一台 CD 播放器：从满怀期待到确认物理不可行](docs/K10做CD播放器踩坑总结.md)

## License

MIT

# 用行空板 K10（UNIHIKER K10）做一台 CD 播放器：从满怀期待到确认物理不可行

> 项目代码与接线说明：https://github.com/sunkaiwei-powershell/k10-player
>
> 如果只想听歌，`apps/app_player2.py` 是最终可用的播放器；`audio_debug/` 里是 I2S 位宽的调试过程。

## 一、起因

手头有一块 DFRobot 行空板 K10（UNIHIKER K10，ESP32-S3 + MicroPython），想拿它做一台 CD 播放器的控制面板：行空板负责屏幕、选曲、按钮，光驱负责出声。

前前后后折腾了不短时间，最后卡在一个绕不过去的硬件事实前：**行空板 K10 没有 USB Host 能力，接不了光驱**。

这篇文章把整个过程、能跑通的部分、以及所有踩过的坑记录下来，给想做类似东西的人省点时间。

## 二、硬件盘点

### K10 本体

| 项目 | 规格 |
|---|---|
| 主控 | ESP32-S3（Wi-Fi + BLE 5.0，无经典蓝牙） |
| 存储 | 16MB Flash、8MB PSRAM |
| 屏幕 | 2.8 寸 240×320 LCD（ST77xx） |
| 音频输出 | NS4168 单声道 I2S 功放 + 板载喇叭 |
| 麦克风 | ES7210（I2S） |
| 存储扩展 | TF 卡（SDMMC） |
| 接口 | Type-C（原生 USB-Serial-JTAG）、金手指 17 路 I/O、Gravity 3 针口 ×2、4 针 I2C |
| 供电 | Type-C 5V 或 2P PH2.0 电池口（3.0–4.5V） |

### 外接件

- EC11 旋转编码器模块（A/C/B + VCC/GND）
- 红色、蓝色按钮模块各一（3 针：VCC/GND/OUT）
- MB-102 400 孔面包板
- 公对母、母对母杜邦线
- 18650 锂电池（PH2.0 插头，带保护板）

### 接线（最终可用版本）

| 器件 | 引脚 | 接到 |
|---|---|---|
| 编码器 | VCC | 3.3V |
| | GND、C | GND |
| | A | P0 |
| | B | P1 |
| 红按钮 | VCC / GND / OUT | 3.3V / GND / P2 |
| 蓝按钮 | VCC / GND / OUT | 3.3V / GND / P3 |

注意：编码器模块丝印可能写 `5V`，但必须接 3.3V，因为 A/B 信号直接进 IO，5V 会烧引脚。

## 三、做成了什么

最终跑通的 TF 卡播放器：

- 目录树浏览，支持子目录
- 编码器旋转滚动列表
- 红按钮：进入目录 / 播放
- 蓝按钮：返回上级 / 下一曲
- 播放中编码器旋转调音量（软件音量）
- 红按钮暂停/继续，编码器按键停止
- 长按红按钮 3 秒退出

之前已经完成的还有：番茄钟、相机拍照、照片浏览、性能跑分、多程序启动器。

## 四、踩坑记录（按时间顺序）

### 1. 烧录中断直接黑屏

第一次刷固件时中途断开，板子黑屏无响应。用 esptool 从 `0x0` 全片写入官方 V0.9.8 固件才救回来：

```
esptool.py --chip esp32s3 --port COM9 write_flash 0x0 firmware.bin
```

教训：刷固件时保证供电稳定，别在电池快没电时刷。

### 2. 字体只有 14 和 16

`font_size=12` 直接抛 `AttributeError`。K10 的屏幕库只支持 14/16 两档字号。

### 3. TF 卡必须在屏幕初始化之前挂载

顺序错了会卡死：

```python
# 正确顺序
TF_card()          # 先挂载
screen.init(dir=2) # 再初始化屏幕
```

反过来会卡在启动阶段。

### 4. SD 卡挂载状态下软复位会挂掉 SD 驱动

现象：

```
sdmmc_init_sd_if_cond: send_if_cond (1) returned 0x108
SD card not detected
```

只能物理断电 10 秒以上才能恢复。所以调试期间尽量用 exec 热更新，别动不动 soft_reset。

### 5. Button 对象必须给事件赋值

否则固件定时器会报：

```
'Button' object has no attribute 'event_released'
```

所有程序创建按钮后都要补：

```python
def _noop():
    pass

for b in (btn_a, btn_b):
    b.event_pressed = _noop
    b.event_released = _noop
```

### 6. 屏幕驱动热复位会卡死

最恶心的问题。用 pyserial 打开串口时，DTR/RTS 电平跳变会让 ESP32-S3 复位，如果此时屏幕正在刷 DMA，会卡在：

```
File "st77xx.py", line 304, in rp2_wait_dma
KeyboardInterrupt
```

之后 REPL 完全没响应，写超时，`screen.clear()`、`screen.init()` 都救不回来，只能断电冷启动。

解决方案：屏蔽 pyserial 打开端口时自动拉 DTR/RTS 的行为：

```python
import serial
from serial.serialwin32 import Serial as WinSerial

WinSerial._update_rts_state = lambda self: None
WinSerial._update_dtr_state = lambda self: None

s = serial.Serial("COM9", 115200, timeout=0.2)
```

这样打开串口不会触发复位，板子保持运行状态。

### 7. I2S 位宽坑：倍速播放

这是音频部分最大的坑。

K10 的 I2S 原生配置是：

```
I2S(id=1, sck=0, ws=38, sd=45, mode=2, bits=32, format=0, rate=16000, ibuf=20000)
```

我直接把 16bit WAV 的 PCM 数据写进去：

```python
speaker.i2s.write(data)  # bits=32 配置下写 16bit 数据
```

结果**有声音，但是 2 倍速**。原因是硬件把 32 位帧当成一个样本，我们塞的 16 位数据被两两拼接，样本数减半，播放速度翻倍。

试了一圈组合：

| 组合 | 结果 |
|---|---|
| bits=32 + 16bit 数据直写 | 有声，2 倍速 |
| bits=32 + 16bit 左移 16 位扩展 | 静音 |
| bits=16 + 16bit 数据直写 | **有声且速度正常** |

最终正确配置：

```python
speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=16,
                 format=0, rate=rate, ibuf=64000)
speaker.i2s.write(pcm_data)  # 16bit PCM 直接写
```

### 8. 路径坑：/sd 下的文件不能截掉挂载点

旧代码为了适配 `speaker.play_tf_music()` 的 API，把路径截成了相对卡根的格式：

```python
p = b"/sd/PLAY/track001.wav"
p = p[4:]   # 变成 "PLAY/track001.wav"
speaker.play_tf_music(p.decode())
```

但改用 Python 原生 `open()` 读文件时，`open("PLAY/track001.wav")` 会去找 `/PLAY/...`，而文件实际在 `/sd/PLAY/...`，直接打开失败，表现为“能选歌但完全没声音”。

修法：`open()` 必须用完整路径 `/sd/PLAY/track001.wav`。

### 9. 软件音量

K10 的 speaker 模块没有 `set_volume`，`dir(speaker)` 里只有播放、停止、蜂鸣这些。想要音量只能自己处理 PCM：

```python
a = array.array("h")
a.frombytes(d)
v = vol
for i in range(len(a)):
    a[i] = a[i] * v // 100
d = a.tobytes()
speaker.i2s.write(d)
```

配合 16 位 I2S 配置，音量 0–100 实时生效。

### 10. 断续问题

一开始分块只有 1024 样本（64ms 音频），主循环处理按钮和读 SD 卡稍慢就欠载，声音一卡一卡。

解决：

- 分块加到 4096 样本（256ms）
- I2S 硬件缓冲 `ibuf` 从 20000 加到 64000
- 主循环等待从 5ms 降到 1ms

### 11. 编码器计数不准

EC11 机械抖动会让一格多计。最后用状态机 + 时间窗去抖：

```python
TRANS = {
    (3, 1): 1, (1, 0): 1, (0, 2): 1, (2, 3): 1,
    (3, 2): -1, (2, 0): -1, (0, 1): -1, (1, 3): -1,
}

if ns != est:
    d = TRANS.get((est, ns), 0)
    if d:
        now = time.ticks_ms()
        if time.ticks_diff(now, elast) >= 3:  # 3ms 去抖
            eacc += d
            elast = now
    est = ns
```

分频用 8：这个模块每格产生 8 次合法状态转换，除以 8 才是“一格加一”。

## 五、为什么 CD 播放器做不了

### 固件层面：没有 USB Host 栈

扫官方固件（16MB 镜像）的符号：

| 符号 | 命中 |
|---|---|
| `usb_host` | 0 |
| `tusb_host` | 0 |
| `usbh` | 0 |
| `hcd_` | 0 |
| `usb_host_install` | 0 |
| `usb_msc` / `msc_host` | 0 |
| `usb_audio` / `uac` | 0 |

全部 0。连最基础的 USB 主机枚举代码都没有编译进去，MicroPython 层也没有任何 `usbhost` 模块可以调用。

### 硬件层面：Type-C 是纯设备口

- CC1/CC2 接了 5.1k 下拉，标准 sink 配置，不会切换成 host
- 不输出 VBUS，拓展坞和光驱都得不到供电

### 蓝牙也走不通

扫固件符号：

| 符号 | 命中 |
|---|---|
| `nimble_port_init` | 0 |
| `ble_hs_init` | 0 |
| `MODULE_BLUETOOTH` | 0 |
| `btstack` / `bluekitchen` | 0 |
| `A2DP` / `a2dp` | 0 |

这版固件完全没有蓝牙协议栈，而且 ESP32-S3 本身也不支持经典蓝牙（只有 BLE），A2DP 音频传输天然不支持。

### 耳机也不行

原理图 11 页全查过：

- 没有 3.5mm 耳机座
- 没有 `HP_DET` 之类的插入检测引脚
- 音频输出只有 NS4168 功放 → 喇叭

而且 NS4168 是 **BTL 差分输出**，两端都有直流偏置，耳机直接接 `SPK+/SPK-` 会烧线圈，共地还会短路。

## 六、如果还要做 CD 播放器

结论：**host 角色必须交给另一块板子**。

推荐架构：

```
CD 光驱 ──USB──> 树莓派 Zero 2 W ──USB 串口──> K10（屏幕 + 编码器 + 按钮）
                      │
                      └── 音频输出（3.5mm / HDMI / USB 声卡）
```

- 树莓派原生 USB Host，插光驱直接枚举
- Linux 下读 CD、转码都很成熟
- K10 通过 Type-C 串口连树莓派，发指令、收曲目信息
- K10 的编码器和按钮正好当控制面板

K10 的 Type-C 本来就是设计成设备口的，接树莓派正好符合它的定位。

## 七、总结

**K10 适合做什么：**

- TF 卡音乐播放器（16kHz 16bit 单声道 WAV 最稳）
- 带屏幕的小工具：时钟、番茄钟、天气
- 传感器项目：板载温湿度 AHT20、光线、加速度
- 相机、照片浏览
- 外接按钮/编码器的人机交互

**K10 不适合做什么：**

- 需要 USB Host 的项目（光驱、U 盘、USB 声卡）
- 蓝牙音频（无协议栈、无经典蓝牙）
- 高音质音频（单声道 16k，硬件限制）
- 直推耳机（BTL 输出）

**最大的教训：**

买开发板之前，先确认它有没有你要的那个“口”和那个“栈”。K10 的 Type-C 看起来是 USB 口，但它是被电脑认的那一头，不是认别人的那一头。这一条如果提前查清楚，能少走很多弯路。

## 八、给后来者的话

如果你也想搞类似的东西，先想清楚三件事：

**第一，先查接口，再买配件。**

“板子上有个 USB 口”和“板子能接 USB 设备”是两回事。一个口是 host 还是 device，决定了你能接什么。买光驱、拓展坞之前，先看原理图，确认 CC 引脚怎么接、有没有 VBUS 输出、固件里有没有 host 栈。这三条任何一条不满足，配件买回来就是摆设。

**第二，先确认固件，再写代码。**

Python 层能不能调用某个功能，取决于固件里有没有编译对应的栈。用 `dir(模块)` 看一眼、扫一遍固件符号，几分钟的事，能省掉几天的“为什么没反应”。我扫固件发现 `usb_host`、`tusb_host`、`usbh` 全部 0 命中时，才彻底死心。

**第三，先想清楚你要的是“作品”还是“过程”。**

如果你要的是一台能放 CD 的机器，买现成的 CD 机最省事。如果你要的是“用一块开发板把它做出来”的过程，那就接受过程中会撞墙，撞到墙就换方案，别跟物理规律较劲。

K10 是块好板子，屏幕、Wi-Fi、传感器、GPIO 都够用，做播放器、做桌面小工具都很合适。它只是不适合当 USB 主机。这不是它的错，是我一开始没查清楚。

代码和接线都整理在 GitHub 仓库里，需要的自取。

---

*硬件：DFRobot 行空板 K10（V0.9.8 固件）+ EC11 编码器 + 红蓝按钮模块*
*工具：MicroPython、esptool、pyserial、ffmpeg*

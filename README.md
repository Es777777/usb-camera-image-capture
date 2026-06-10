# USB Camera Image Capture 使用说明

这个工具用于调用 USB 摄像头，把实时视频流直接保存成一张张图片。  
它是独立 Python 脚本，不依赖当前标定软件工程；Windows 和 Ubuntu 都可以使用。

## 文件说明

- `capture_usb_camera.py`：主程序。
- `requirements.txt`：Python 依赖，目前只有 `opencv-python`。
- `frames/`：默认图片输出目录，运行后自动创建。

## 安装环境

### Windows

进入本文件夹：

```powershell
cd C:\Users\asd\OneDrive\Desktop\USB_Camera_Image_Capture
```

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

### Ubuntu

进入本文件夹，例如：

```bash
cd ~/Desktop/USB_Camera_Image_Capture
```

安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

如果没有 pip：

```bash
sudo apt update
sudo apt install python3-pip
```

## 最简单运行

### Windows 默认相机

```powershell
python capture_usb_camera.py
```

默认会打开 `camera 0`，把每一帧保存到 `frames/`。

### Ubuntu 默认 USB 相机

```bash
python3 capture_usb_camera.py --camera /dev/video0 --backend v4l2
```

Ubuntu 上推荐显式使用 `--backend v4l2`。

## 常用命令

### 1280x720 保存图片

Windows：

```powershell
python capture_usb_camera.py --camera 0 --width 1280 --height 720 --fps 30 --fourcc MJPG --strict-mode --output frames_1280x720
```

Ubuntu：

```bash
python3 capture_usb_camera.py --camera /dev/video0 --backend v4l2 --width 1280 --height 720 --fps 30 --fourcc MJPG --strict-mode --output frames_1280x720
```

### 640x480 保存图片

Windows：

```powershell
python capture_usb_camera.py --camera 0 --width 640 --height 480 --fps 30 --fourcc MJPG --strict-mode --output frames_640x480
```

Ubuntu：

```bash
python3 capture_usb_camera.py --camera /dev/video0 --backend v4l2 --width 640 --height 480 --fps 30 --fourcc MJPG --strict-mode --output frames_640x480
```

### 显示预览窗口

```bash
python3 capture_usb_camera.py --preview
```

Windows 也可以用：

```powershell
python capture_usb_camera.py --preview
```

预览窗口里按 `q` 或 `Esc` 停止；命令行里按 `Ctrl+C` 停止。

### 每隔一段时间保存一张

每 `0.2` 秒保存一张：

```bash
python3 capture_usb_camera.py --interval 0.2
```

每 `1` 秒保存一张：

```bash
python3 capture_usb_camera.py --interval 1
```

### 只保存指定张数

保存 100 张后自动停止：

```bash
python3 capture_usb_camera.py --max-frames 100
```

### 改图片格式

保存 JPG：

```bash
python3 capture_usb_camera.py --ext jpg --jpg-quality 95
```

保存 PNG：

```bash
python3 capture_usb_camera.py --ext png --png-compression 3
```

## 参数说明

```text
--camera       相机编号或设备路径。Windows 常用 0、1、2；Ubuntu 常用 /dev/video0。
--backend      OpenCV 摄像头后端。Windows 可用 dshow/any/msmf；Ubuntu 推荐 v4l2。
--output       图片输出文件夹，默认 frames。
--prefix       图片文件名前缀，默认 frame。
--ext          图片格式，可选 jpg/png/bmp，默认 jpg。
--width        请求摄像头宽度，例如 1280。
--height       请求摄像头高度，例如 720。
--fps          请求帧率，例如 30。
--fourcc       请求视频格式，例如 MJPG 或 YUYV。
--strict-mode  严格检查相机是否真的切到请求的宽度/高度/FPS；不符合就报错退出。
--interval     保存间隔，单位秒；0 表示每一帧都保存。
--max-frames   最多保存多少张；0 表示一直保存。
--warmup       开始保存前丢弃多少帧，默认 5。
--preview      显示实时预览窗口。
```

## 如何确认 Ubuntu 支持哪些分辨率

安装工具：

```bash
sudo apt update
sudo apt install v4l-utils
```

查看 `/dev/video0` 支持的格式、分辨率和 FPS：

```bash
v4l2-ctl --list-formats-ext -d /dev/video0
```

如果你的相机不是 `/dev/video0`，先查看设备：

```bash
ls /dev/video*
```

然后把命令里的 `/dev/video0` 换成实际设备，例如 `/dev/video2`。

## 推荐使用方式

标定采图时推荐使用严格模式，避免相机偷偷退回别的分辨率：

```bash
python3 capture_usb_camera.py --camera /dev/video0 --backend v4l2 --width 1280 --height 720 --fps 30 --fourcc MJPG --strict-mode --interval 0.2 --output calib_1280x720
```

如果要尽可能保存所有帧：

```bash
python3 capture_usb_camera.py --camera /dev/video0 --backend v4l2 --width 1280 --height 720 --fps 30 --fourcc MJPG --strict-mode --output all_frames
```

## 输出文件

输出图片文件名类似：

```text
frame_000001.jpg
frame_000002.jpg
frame_000003.jpg
```

可以用 `--prefix` 修改前缀：

```bash
python3 capture_usb_camera.py --prefix capture --output images
```

输出会变成：

```text
capture_000001.jpg
capture_000002.jpg
```

## 常见问题

### 1. 打不开摄像头

Windows 可以尝试：

```powershell
python capture_usb_camera.py --camera 0 --backend dshow
python capture_usb_camera.py --camera 1 --backend dshow
python capture_usb_camera.py --camera 0 --backend any
```

Ubuntu 可以尝试：

```bash
ls /dev/video*
python3 capture_usb_camera.py --camera /dev/video0 --backend v4l2
python3 capture_usb_camera.py --camera /dev/video1 --backend v4l2
```

### 2. 请求 1280x720 但实际不是 1280x720

加 `--strict-mode`，脚本会直接报错并显示实际分辨率。  
然后用 `v4l2-ctl --list-formats-ext -d /dev/video0` 查看相机真正支持的模式。

### 3. 高分辨率很卡

优先使用 MJPG：

```bash
python3 capture_usb_camera.py --fourcc MJPG
```

也可以降低分辨率或帧率：

```bash
python3 capture_usb_camera.py --width 640 --height 480 --fps 30
```

### 4. 图片太多、硬盘写入太快

用 `--interval` 限制保存频率：

```bash
python3 capture_usb_camera.py --interval 0.2
```

### 5. Ubuntu 没有权限打开摄像头

临时测试可以用：

```bash
sudo python3 capture_usb_camera.py --camera /dev/video0 --backend v4l2
```

更推荐把当前用户加入 `video` 组：

```bash
sudo usermod -aG video $USER
```

执行后注销并重新登录。

## 停止程序

- 命令行按 `Ctrl+C`。
- 开了 `--preview` 时，在预览窗口按 `q` 或 `Esc`。

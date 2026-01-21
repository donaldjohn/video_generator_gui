# Veo 3.1 视频生成器

一个基于 Google Veo 3.1 API 的视频生成 GUI 应用程序。使用 Python 和 Tkinter 构建，支持通过起始帧和结束帧图片生成视频。

## 功能特性

- 图形化界面，简单易用
- 支持使用起始帧和结束帧图片生成视频
- 可配置视频参数（宽高比、时长、分辨率）
- 自动检查并安装依赖
- 支持代理设置（HTTP/HTTPS）
- 配置自动保存，下次启动自动加载
- 实时日志显示（终端风格）
- API Key 隐藏/显示切换

## 系统要求

- Python 3.7+
- 支持的操作系统：Windows, Linux, macOS

## 安装

1. 克隆仓库：
```bash
git clone git@github.com:donaldjohn/video_generator_gui.git
cd video_generator_gui
```

2. 安装依赖：
```bash
pip install -r requirements.txt
```

## 使用方法

1. 运行程序：
```bash
python video_generator_gui.py
```

2. 配置参数：
   - **API Key**: 输入你的 Google API Key
   - **网络代理**（可选）：如需使用代理，填写 HTTP/HTTPS 代理地址
   - **起始帧图片**: 选择视频的起始帧图片
   - **结束帧图片**: 选择视频的结束帧图片
   - **输出文件**: 指定生成的视频保存路径
   - **视频参数**: 设置宽高比、时长和分辨率
   - **提示词**: 输入视频生成的提示词

3. 点击"生成视频"按钮开始生成

4. 查看日志窗口了解实时进度

## 配置文件

程序会在当前目录下创建 `.video_generator_config.json` 配置文件，自动保存你的设置，下次启动时自动加载。

## 依赖项

- `google-genai>=1.59.0` - Google Generative AI SDK

## 打包

将程序打包为独立可执行文件：

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "Veo视频生成器" video_generator_gui.py
```

## 注意事项

- 需要有效的 Google API Key 才能使用
- 视频生成需要较长时间，请耐心等待
- 生成过程中请勿关闭程序

## 许可证

MIT License

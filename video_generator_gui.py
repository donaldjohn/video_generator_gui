import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext
import threading
import time
import json
import os
import subprocess
import sys
from pathlib import Path

# 配置文件路径（保存在脚本当前目录）
CONFIG_FILE = Path(__file__).resolve().parent / ".video_generator_config.json"

# 需要的依赖包
REQUIRED_PACKAGES = {
    'google': 'google-genai',
    'google.genai': 'google-genai',
}


def check_and_install_dependencies():
    """检查并安装缺失的依赖"""
    missing_packages = []

    # 检查每个依赖
    for module_name, package_name in REQUIRED_PACKAGES.items():
        try:
            __import__(module_name)
            print(f"✓ {package_name} 已安装")
        except ImportError:
            print(f"✗ {package_name} 未安装")
            missing_packages.append(package_name)

    # 如果有缺失的包，安装它们
    if missing_packages:
        print(f"\n正在安装缺失的依赖: {', '.join(missing_packages)}")
        try:
            for package in missing_packages:
                print(f"安装 {package}...")
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install", package,
                    "--quiet", "--disable-pip-version-check"
                ])
                print(f"✓ {package} 安装成功")
            print("\n所有依赖已安装完成！")
            return True
        except subprocess.CalledProcessError as e:
            print(f"\n✗ 安装失败: {e}")
            print("\n请手动运行以下命令安装依赖：")
            print(f"pip install {' '.join(missing_packages)}")
            return False
    else:
        print("所有依赖已就绪！")
        return True


# 默认提示词
DEFAULT_PROMPT = """8-second vertical 9:16 realistic smartphone video. Start from a clean product hero view of the Labubu plush and packaging, then transition to the same presenter holding the plush. Maintain the Labubu plush and packaging exactly consistent with the reference images (no redesign, no deformation; preserve proportions, colors, textures).

Shot plan: first 1.5 seconds: close-up of the Labubu plush and box (sharp focus, soft background). Then cut to a friendly medium close-up of the presenter smiling, holding the plush near chest, small wave/beckoning gesture toward camera.

The presenter speaks Mandarin with natural lip sync: "请喜欢拉布布的粉丝私信我们。"

No text overlays, no subtitles, no watermark, no added logos, avoid mouth glitches, avoid face warping."""


def get_chinese_font():
    """获取可用的中文字体"""
    import platform
    import tkinter.font as tkfont

    # 常用中文字体列表（按优先级）
    chinese_fonts = [
        "Microsoft YaHei",  # 微软雅黑
        "SimHei",           # 黑体
        "SimSun",           # 宋体
        "WenQuanYi Micro Hei",  # 文泉驿微米黑
        "WenQuanYi Zen Hei",    # 文泉驿正黑
        "Noto Sans CJK SC",     # 思源黑体
        "Droid Sans Fallback",
    ]

    # 获取系统所有可用字体
    available_fonts = tkfont.families()

    # 找到第一个可用的中文字体
    for font_name in chinese_fonts:
        if font_name in available_fonts:
            return font_name

    # 如果没有找到，返回默认
    return "TkDefaultFont"


class VideoGeneratorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Veo 3.1 视频生成器")
        self.root.geometry("850x950")

        # 设置中文字体
        self.font_name = get_chinese_font()
        self.default_font = (self.font_name, 10)
        self.title_font = (self.font_name, 16, "bold")

        # 初始化变量
        self.api_key = tk.StringVar()
        self.http_proxy = tk.StringVar()
        self.https_proxy = tk.StringVar()
        self.start_frame_path = tk.StringVar()
        self.end_frame_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.aspect_ratio = tk.StringVar()
        self.duration = tk.StringVar()
        self.resolution = tk.StringVar()

        # 加载配置并获取提示词
        self.saved_prompt = self.load_config()

        # 创建界面
        self.create_widgets()

    def load_config(self):
        """从配置文件加载设置"""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)

                self.api_key.set(config.get('api_key', ''))
                self.http_proxy.set(config.get('http_proxy', ''))
                self.https_proxy.set(config.get('https_proxy', ''))
                self.start_frame_path.set(config.get('start_frame_path', 'start_frame.png'))
                self.end_frame_path.set(config.get('end_frame_path', 'end_frame.png'))
                self.output_path.set(config.get('output_path', 'labubu_video.mp4'))
                self.aspect_ratio.set(config.get('aspect_ratio', '9:16'))
                self.duration.set(config.get('duration', '8'))
                self.resolution.set(config.get('resolution', '720p'))
                return config.get('prompt', DEFAULT_PROMPT)
            except Exception as e:
                print(f"加载配置失败: {e}")

        # 默认值
        self.api_key.set('')
        self.http_proxy.set('')
        self.https_proxy.set('')
        self.start_frame_path.set('start_frame.png')
        self.end_frame_path.set('end_frame.png')
        self.output_path.set('labubu_video.mp4')
        self.aspect_ratio.set('9:16')
        self.duration.set('8')
        self.resolution.set('720p')
        return DEFAULT_PROMPT

    def save_config(self):
        """保存当前设置到配置文件"""
        config = {
            'api_key': self.api_key.get(),
            'http_proxy': self.http_proxy.get(),
            'https_proxy': self.https_proxy.get(),
            'start_frame_path': self.start_frame_path.get(),
            'end_frame_path': self.end_frame_path.get(),
            'output_path': self.output_path.get(),
            'aspect_ratio': self.aspect_ratio.get(),
            'duration': self.duration.get(),
            'resolution': self.resolution.get(),
            'prompt': self.prompt_text.get("1.0", tk.END).strip()
        }

        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")

    def create_widgets(self):
        # 配置根窗口使用中文字体
        self.root.option_add('*Font', self.default_font)

        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置行列权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        row = 0

        # 标题
        title_label = tk.Label(main_frame, text="Veo 3.1 视频生成器", font=self.title_font)
        title_label.grid(row=row, column=0, columnspan=3, pady=(0, 20))
        row += 1

        # API Key
        tk.Label(main_frame, text="API Key:", font=self.default_font).grid(row=row, column=0, sticky=tk.W, pady=5)
        api_entry = ttk.Entry(main_frame, textvariable=self.api_key, width=50, show="*")
        api_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="显示", command=self.toggle_api_visibility, width=8).grid(row=row, column=2, pady=5, padx=(5, 0))
        row += 1

        # 代理设置（可折叠）
        proxy_frame = ttk.LabelFrame(main_frame, text="网络代理（可选）", padding="5")
        proxy_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        proxy_frame.columnconfigure(1, weight=1)

        # HTTP 代理
        tk.Label(proxy_frame, text="HTTP 代理:", font=self.default_font).grid(row=0, column=0, sticky=tk.W, pady=3)
        ttk.Entry(proxy_frame, textvariable=self.http_proxy, width=40, font=self.default_font).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=3)
        tk.Label(proxy_frame, text="例: http://127.0.0.1:7890", font=(self.font_name, 8), foreground="gray").grid(row=0, column=2, sticky=tk.W, pady=3, padx=(5, 0))

        # HTTPS 代理
        tk.Label(proxy_frame, text="HTTPS 代理:", font=self.default_font).grid(row=1, column=0, sticky=tk.W, pady=3)
        ttk.Entry(proxy_frame, textvariable=self.https_proxy, width=40, font=self.default_font).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=3)
        tk.Label(proxy_frame, text="例: http://127.0.0.1:7890", font=(self.font_name, 8), foreground="gray").grid(row=1, column=2, sticky=tk.W, pady=3, padx=(5, 0))

        row += 1

        # 起始帧图片
        tk.Label(main_frame, text="起始帧图片:", font=self.default_font).grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.start_frame_path, width=50, font=self.default_font).grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="浏览", command=self.browse_start_frame).grid(row=row, column=2, pady=5, padx=(5, 0))
        row += 1

        # 结束帧图片
        tk.Label(main_frame, text="结束帧图片:", font=self.default_font).grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.end_frame_path, width=50, font=self.default_font).grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="浏览", command=self.browse_end_frame).grid(row=row, column=2, pady=5, padx=(5, 0))
        row += 1

        # 输出路径
        tk.Label(main_frame, text="输出文件:", font=self.default_font).grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.output_path, width=50, font=self.default_font).grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="浏览", command=self.browse_output).grid(row=row, column=2, pady=5, padx=(5, 0))
        row += 1

        # 视频参数框架
        params_frame = ttk.LabelFrame(main_frame, text="视频参数", padding="10")
        params_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        params_frame.columnconfigure((0, 1, 2, 3), weight=1)

        # 宽高比
        tk.Label(params_frame, text="宽高比:", font=self.default_font).grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        ratio_combo = ttk.Combobox(params_frame, textvariable=self.aspect_ratio, values=["16:9", "9:16"], state="readonly", width=10)
        ratio_combo.grid(row=0, column=1, sticky=tk.W, pady=5)

        # 时长
        tk.Label(params_frame, text="时长(秒):", font=self.default_font).grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 10))
        duration_combo = ttk.Combobox(params_frame, textvariable=self.duration, values=["4", "6", "8"], state="readonly", width=10)
        duration_combo.grid(row=0, column=3, sticky=tk.W, pady=5)

        # 分辨率
        tk.Label(params_frame, text="分辨率:", font=self.default_font).grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        resolution_combo = ttk.Combobox(params_frame, textvariable=self.resolution, values=["720p", "1080p"], state="readonly", width=10)
        resolution_combo.grid(row=1, column=1, sticky=tk.W, pady=5)

        row += 1

        # 提示词
        tk.Label(main_frame, text="提示词:", font=self.default_font).grid(row=row, column=0, sticky=(tk.W, tk.N), pady=5)
        prompt_text = scrolledtext.ScrolledText(main_frame, width=70, height=10, wrap=tk.WORD, font=self.default_font)
        prompt_text.grid(row=row, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        prompt_text.insert("1.0", self.saved_prompt)
        row += 1

        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, columnspan=3, pady=15)

        self.generate_button = ttk.Button(button_frame, text="生成视频", command=self.start_generation)
        self.generate_button.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="保存配置", command=self.save_config_manually).pack(side=tk.LEFT, padx=5)

        row += 1

        # 进度条
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        row += 1

        # 状态标签
        self.status_label = tk.Label(main_frame, text="就绪", font=self.default_font, foreground="blue")
        self.status_label.grid(row=row, column=0, columnspan=3, pady=5)
        row += 1

        # 日志窗口展开/折叠按钮
        log_button_frame = ttk.Frame(main_frame)
        log_button_frame.grid(row=row, column=0, columnspan=3, pady=5)

        self.log_visible = tk.BooleanVar(value=True)
        self.log_toggle_button = ttk.Button(
            log_button_frame,
            text="▼ 日志窗口",
            command=self.toggle_log_window,
            width=15
        )
        self.log_toggle_button.pack()
        row += 1

        # 日志窗口（终端样式）
        self.log_frame = ttk.Frame(main_frame)
        self.log_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        main_frame.rowconfigure(row, weight=1)

        # 日志文本框
        self.log_text = tk.Text(
            self.log_frame,
            height=12,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg="#1e1e1e",
            fg="#00ff00",
            insertbackground="white",
            relief=tk.SUNKEN,
            bd=1
        )
        self.log_scrollbar = ttk.Scrollbar(self.log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=self.log_scrollbar.set)

        self.log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 配置日志文本颜色标签
        self.log_text.tag_config("INFO", foreground="#00ff00")  # 绿色
        self.log_text.tag_config("WARNING", foreground="#ffff00")  # 黄色
        self.log_text.tag_config("ERROR", foreground="#ff0000")  # 红色
        self.log_text.tag_config("DEBUG", foreground="#888888")  # 灰色
        self.log_text.tag_config("TIMESTAMP", foreground="#0088ff")  # 蓝色

        # 初始化日志
        self.log("系统", "Veo 3.1 视频生成器已启动")

        # 保存 prompt_text 引用
        self.prompt_text = prompt_text
        self.api_entry = api_entry

    def toggle_log_window(self):
        """切换日志窗口显示/隐藏"""
        if self.log_visible.get():
            self.log_frame.grid_remove()
            self.log_toggle_button.config(text="▶ 日志窗口")
            self.log_visible.set(False)
        else:
            self.log_frame.grid()
            self.log_toggle_button.config(text="▼ 日志窗口")
            self.log_visible.set(True)

    def log(self, level, message, tag="INFO"):
        """输出日志到日志窗口"""
        from datetime import datetime

        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] [{level}] {message}\n"

        self.log_text.insert(tk.END, log_line, tag)
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def toggle_api_visibility(self):
        """切换 API Key 显示/隐藏"""
        if self.api_entry.cget("show") == "*":
            self.api_entry.config(show="")
        else:
            self.api_entry.config(show="*")

    def browse_start_frame(self):
        filename = filedialog.askopenfilename(
            title="选择起始帧图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.webp"), ("所有文件", "*.*")]
        )
        if filename:
            self.start_frame_path.set(filename)

    def browse_end_frame(self):
        filename = filedialog.askopenfilename(
            title="选择结束帧图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.webp"), ("所有文件", "*.*")]
        )
        if filename:
            self.end_frame_path.set(filename)

    def browse_output(self):
        filename = filedialog.asksaveasfilename(
            title="保存输出视频",
            defaultextension=".mp4",
            filetypes=[("MP4 文件", "*.mp4"), ("所有文件", "*.*")]
        )
        if filename:
            self.output_path.set(filename)

    def save_config_manually(self):
        """手动保存配置"""
        self.save_config()
        self.update_status("配置已保存", "green")

    def update_status(self, message, color="blue"):
        self.status_label.config(text=message, foreground=color)
        self.root.update_idletasks()

    def start_generation(self):
        # 验证 API Key
        if not self.api_key.get():
            self.update_status("错误: 请输入 API Key", "red")
            self.log("错误", "请输入 API Key", "ERROR")
            return

        # 验证输入
        start_path = self.start_frame_path.get()
        end_path = self.end_frame_path.get()

        if not start_path or not Path(start_path).exists():
            self.update_status(f"错误: 起始帧图片不存在 ({start_path})", "red")
            self.log("错误", f"起始帧图片不存在: {start_path}", "ERROR")
            return
        if not end_path or not Path(end_path).exists():
            self.update_status(f"错误: 结束帧图片不存在 ({end_path})", "red")
            self.log("错误", f"结束帧图片不存在: {end_path}", "ERROR")
            return
        if not self.output_path.get():
            self.update_status("错误: 请指定输出文件", "red")
            self.log("错误", "请指定输出文件", "ERROR")
            return

        # 保存配置
        self.save_config()
        self.log("配置", "配置已保存")

        # 禁用按钮，启动进度条
        self.generate_button.config(state="disabled")
        self.progress.start()
        self.update_status("正在初始化...")
        self.log("系统", "开始视频生成任务", "INFO")

        # 在新线程中执行生成
        thread = threading.Thread(target=self.generate_video)
        thread.daemon = True
        thread.start()

    def generate_video(self):
        try:
            # 在这里导入 genai 模块
            from google import genai
            from google.genai import types

            self.log("步骤", "===== 开始视频生成流程 =====", "INFO")

            # 设置代理环境变量
            http_proxy = self.http_proxy.get().strip()
            https_proxy = self.https_proxy.get().strip()

            if http_proxy:
                os.environ['HTTP_PROXY'] = http_proxy
                os.environ['http_proxy'] = http_proxy
                self.log("网络", f"设置 HTTP 代理: {http_proxy}", "DEBUG")
            if https_proxy:
                os.environ['HTTPS_PROXY'] = https_proxy
                os.environ['https_proxy'] = https_proxy
                self.log("网络", f"设置 HTTPS 代理: {https_proxy}", "DEBUG")

            if http_proxy or https_proxy:
                self.update_status(f"使用代理: HTTP={http_proxy or '未设置'}, HTTPS={https_proxy or '未设置'}")
                self.log("网络", f"代理配置 - HTTP: {http_proxy or '未设置'}, HTTPS: {https_proxy or '未设置'}", "INFO")

            # 创建客户端
            self.log("API", "创建 GenAI 客户端", "INFO")
            api_key = self.api_key.get()
            self.log("API", f"API Key: {api_key[:10]}...{api_key[-10:]}", "DEBUG")
            client = genai.Client(api_key=api_key)
            self.log("API", "GenAI 客户端创建成功", "INFO")

            # 获取路径
            start_path = self.start_frame_path.get()
            end_path = self.end_frame_path.get()
            output_path = self.output_path.get()

            self.log("文件", f"起始帧: {start_path}", "INFO")
            self.log("文件", f"结束帧: {end_path}", "INFO")
            self.log("文件", f"输出路径: {output_path}", "INFO")

            # 加载图片
            self.log("文件", "正在加载起始帧图片...", "INFO")
            self.update_status("加载参考图片...")
            start_image = types.Image.from_file(location=start_path)
            self.log("文件", f"起始帧加载成功 (类型: {start_image.mime_type or 'unknown'})", "INFO")

            self.log("文件", "正在加载结束帧图片...", "INFO")
            end_image = types.Image.from_file(location=end_path)
            self.log("文件", f"结束帧加载成功 (类型: {end_image.mime_type or 'unknown'})", "INFO")

            # 获取提示词
            prompt = self.prompt_text.get("1.0", tk.END).strip()
            self.log("提示", f"提示词长度: {len(prompt)} 字符", "INFO")
            self.log("提示", f"提示词内容: {prompt[:100]}...", "DEBUG")

            # 获取参数
            model = "veo-3.1-generate-preview"
            aspect_ratio = self.aspect_ratio.get()
            duration = self.duration.get()
            resolution = self.resolution.get()

            self.log("参数", f"模型: {model}", "INFO")
            self.log("参数", f"宽高比: {aspect_ratio}", "INFO")
            self.log("参数", f"时长: {duration}秒", "INFO")
            self.log("参数", f"分辨率: {resolution}", "INFO")

            # 发送请求
            self.log("API", "正在发送视频生成请求...", "INFO")
            self.update_status("发送视频生成请求...")

            operation = client.models.generate_videos(
                model=model,
                prompt=prompt,
                image=start_image,
                config=types.GenerateVideosConfig(
                    last_frame=end_image,
                    aspect_ratio=aspect_ratio,
                    duration_seconds=duration,
                    resolution=resolution
                ),
            )

            self.log("API", f"请求已发送, 操作名称: {operation.name}", "INFO")

            # 轮询状态
            self.log("API", "开始轮询视频生成状态...", "INFO")
            self.update_status("轮询视频生成状态...")
            poll_count = 0
            while not operation.done:
                poll_count += 1
                elapsed = poll_count * 10
                self.log("轮询", f"第 {poll_count} 次检查... (已等待 {elapsed} 秒)", "DEBUG")
                self.update_status(f"轮询视频生成状态... ({elapsed}秒)")
                time.sleep(10)
                operation = client.operations.get(operation)

            self.log("API", "视频生成完成!", "INFO")

            # 检查响应
            if operation.response is None:
                error_msg = "错误: 响应为空，可能生成失败"
                self.update_status(error_msg, "red")
                self.log("错误", error_msg, "ERROR")
                return

            self.log("API", f"响应类型: {type(operation.response)}", "DEBUG")

            if not hasattr(operation.response, 'generated_videos') or not operation.response.generated_videos:
                error_msg = "错误: 没有生成的视频"
                self.update_status(error_msg, "red")
                self.log("错误", error_msg, "ERROR")
                self.log("调试", f"响应属性: {dir(operation.response)}", "DEBUG")
                return

            video_count = len(operation.response.generated_videos)
            self.log("API", f"生成的视频数量: {video_count}", "INFO")

            # 下载视频
            self.log("文件", "正在下载视频...", "INFO")
            self.update_status("下载视频...")
            video = operation.response.generated_videos[0]
            self.log("文件", f"视频 URI: {video.video.uri if hasattr(video.video, 'uri') else 'N/A'}", "DEBUG")

            client.files.download(file=video.video)
            self.log("文件", "视频下载完成", "INFO")

            video.video.save(output_path)
            self.log("成功", f"视频已保存到: {output_path}", "INFO")
            self.update_status(f"成功! 视频已保存到: {output_path}", "green")

            self.log("步骤", "===== 视频生成流程完成 =====", "INFO")

        except Exception as e:
            error_msg = f"错误: {str(e)}"
            self.update_status(error_msg, "red")
            self.log("异常", error_msg, "ERROR")
            import traceback
            self.log("异常", f"详细错误:\n{traceback.format_exc()}", "ERROR")

        finally:
            # 恢复按钮和进度条
            self.progress.stop()
            self.root.after(0, lambda: self.generate_button.config(state="normal"))


def main():
    print("=" * 50)
    print("Veo 3.1 视频生成器")
    print("=" * 50)
    print("\n检查依赖...")

    # 检查并安装依赖
    if not check_and_install_dependencies():
        print("\n依赖安装失败，程序无法启动。")
        input("按任意键退出...")
        return

    print("\n启动程序...\n")

    root = tk.Tk()
    app = VideoGeneratorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

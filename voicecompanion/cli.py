"""
VoiceCompanion 命令行界面模块

提供完整的命令行交互功能，包括启动引擎、配置管理、
文本对话、状态检查等。
"""

import argparse
import json
import logging
import os
import sys
from typing import List, Optional

from .config import Config, ConfigError
from .engine import PipelineEngine, EngineError

logger = logging.getLogger(__name__)


class CLI:
    """VoiceCompanion 命令行界面

    处理命令行参数解析和命令执行。

    Attributes:
        config: 配置管理器
        engine: 管道引擎

    Examples:
        >>> cli = CLI()
        >>> cli.run(["start", "--mode", "web"])
    """

    def __init__(self) -> None:
        """初始化CLI"""
        self.config: Optional[Config] = None
        self.engine: Optional[PipelineEngine] = None
        self._setup_logging()

    def _setup_logging(self) -> None:
        """配置日志"""
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    def run(self, args: Optional[List[str]] = None) -> int:
        """运行CLI

        Args:
            args: 命令行参数列表，为None时使用sys.argv

        Returns:
            退出码（0成功，非0失败）
        """
        parser = self._build_parser()
        parsed = parser.parse_args(args)

        if not hasattr(parsed, "func"):
            parser.print_help()
            return 1

        try:
            return parsed.func(parsed)
        except KeyboardInterrupt:
            print("\n操作已取消")
            return 130
        except Exception as e:
            logger.error("命令执行失败: %s", e)
            print(f"错误: {e}", file=sys.stderr)
            return 1

    def _build_parser(self) -> argparse.ArgumentParser:
        """构建参数解析器

        Returns:
            ArgumentParser实例
        """
        parser = argparse.ArgumentParser(
            prog="voicecompanion",
            description="VoiceCompanion - 轻量级AI语音交互伴侣引擎",
        )
        parser.add_argument(
            "--version",
            action="version",
            version=f"VoiceCompanion {self._get_version()}",
        )
        parser.add_argument(
            "--config",
            type=str,
            default=None,
            help="配置文件路径",
        )
        parser.add_argument(
            "--verbose", "-v",
            action="store_true",
            help="详细日志输出",
        )

        subparsers = parser.add_subparsers(dest="command", help="可用命令")

        # start 命令
        start_parser = subparsers.add_parser("start", help="启动引擎")
        start_parser.add_argument(
            "--mode", "-m",
            choices=["interactive", "web"],
            default="interactive",
            help="运行模式",
        )
        start_parser.add_argument(
            "--port", "-p",
            type=int,
            default=8080,
            help="Web模式端口",
        )
        start_parser.add_argument(
            "--host",
            type=str,
            default="127.0.0.1",
            help="Web模式监听地址",
        )
        start_parser.set_defaults(func=self._cmd_start)

        # config 命令
        config_parser = subparsers.add_parser("config", help="配置管理")
        config_parser.add_argument(
            "--set", "-s",
            type=str,
            nargs=2,
            metavar=("KEY", "VALUE"),
            help="设置配置项（如 --set llm.provider openai）",
        )
        config_parser.add_argument(
            "--get", "-g",
            type=str,
            metavar="KEY",
            help="获取配置项",
        )
        config_parser.add_argument(
            "--show",
            action="store_true",
            help="显示当前配置",
        )
        config_parser.add_argument(
            "--reset",
            action="store_true",
            help="重置为默认配置",
        )
        config_parser.add_argument(
            "--init",
            action="store_true",
            help="创建默认配置文件",
        )
        config_parser.set_defaults(func=self._cmd_config)

        # chat 命令
        chat_parser = subparsers.add_parser("chat", help="文本对话")
        chat_parser.add_argument(
            "--text", "-t",
            type=str,
            help="发送文本消息",
        )
        chat_parser.add_argument(
            "--interactive", "-i",
            action="store_true",
            help="进入交互式对话",
        )
        chat_parser.set_defaults(func=self._cmd_chat)

        # status 命令
        status_parser = subparsers.add_parser("status", help="状态检查")
        status_parser.set_defaults(func=self._cmd_status)

        return parser

    def _load_config(self, config_path: Optional[str] = None) -> Config:
        """加载配置

        Args:
            config_path: 配置文件路径

        Returns:
            配置管理器实例
        """
        if config_path and os.path.exists(config_path):
            config = Config(config_path)
        else:
            # 尝试查找默认配置文件
            default_paths = [
                os.path.join(os.getcwd(), "config.json"),
                os.path.expanduser("~/.voicecompanion/config.json"),
            ]
            for path in default_paths:
                if os.path.exists(path):
                    config = Config(path)
                    logger.info("使用配置文件: %s", path)
                    return config

            config = Config()
            logger.info("使用默认配置")

        return config

    def _init_engine(self, config: Config) -> PipelineEngine:
        """初始化引擎

        Args:
            config: 配置管理器

        Returns:
            管道引擎实例
        """
        engine = PipelineEngine(config)
        engine.initialize()
        return engine

    def _cmd_start(self, args: argparse.Namespace) -> int:
        """执行start命令

        Args:
            args: 解析后的参数

        Returns:
            退出码
        """
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)

        self.config = self._load_config(args.config)

        # 覆盖Web配置
        if args.mode == "web":
            self.config.set("web.host", args.host)
            self.config.set("web.port", args.port)

        try:
            self.engine = self._init_engine(self.config)
        except EngineError as e:
            print(f"引擎初始化失败: {e}", file=sys.stderr)
            return 1

        if args.mode == "interactive":
            return self._run_interactive()
        elif args.mode == "web":
            return self._run_web()

        return 0

    def _run_interactive(self) -> int:
        """运行交互式对话模式

        Returns:
            退出码
        """
        print("=" * 50)
        print("  VoiceCompanion 交互模式")
        print("  输入消息开始对话，输入 'quit' 退出")
        print("  输入 'clear' 清除历史")
        print("  输入 'status' 查看状态")
        print("=" * 50)

        while True:
            try:
                text = input("\n你: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见！")
                break

            if not text:
                continue

            if text.lower() in ("quit", "exit", "q"):
                print("再见！")
                break

            if text.lower() == "clear":
                self.engine.clear_history()
                print("对话历史已清除")
                continue

            if text.lower() == "status":
                status = self.engine.get_status()
                print(f"\n状态:")
                for key, value in status.items():
                    print(f"  {key}: {value}")
                continue

            try:
                response = self.engine.process_text(text)
                print(f"\n助手: {response}")
            except EngineError as e:
                print(f"\n错误: {e}", file=sys.stderr)

        if self.engine:
            self.engine.shutdown()

        return 0

    def _run_web(self) -> int:
        """运行Web服务器模式

        Returns:
            退出码
        """
        from .web import WebServer

        host = self.config.get("web.host", "127.0.0.1")
        port = self.config.get("web.port", 8080)

        server = WebServer(self.engine, self.config, host=host, port=port)

        print(f"\nVoiceCompanion Web 控制面板")
        print(f"访问地址: http://{host}:{port}")
        print("按 Ctrl+C 停止服务器\n")

        try:
            server.start(blocking=True)
        except KeyboardInterrupt:
            print("\n服务器正在停止...")
        finally:
            server.stop()
            if self.engine:
                self.engine.shutdown()

        return 0

    def _cmd_config(self, args: argparse.Namespace) -> int:
        """执行config命令

        Args:
            args: 解析后的参数

        Returns:
            退出码
        """
        config_path = args.config
        self.config = self._load_config(config_path)

        if args.init:
            return self._init_config_file(config_path)

        if args.reset:
            self.config = Config()
            save_path = config_path or os.path.join(os.getcwd(), "config.json")
            self.config.save(save_path)
            print(f"配置已重置并保存到: {save_path}")
            return 0

        if args.set:
            key, value = args.set
            # 尝试转换为数值
            try:
                value = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                pass
            self.config.set(key, value)
            save_path = config_path or self.config.config_path
            if save_path:
                self.config.save(save_path)
            print(f"配置已更新: {key} = {value}")
            return 0

        if args.get:
            value = self.config.get(args.get)
            if value is None:
                print(f"配置项不存在: {args.get}", file=sys.stderr)
                return 1
            print(value)
            return 0

        if args.show:
            config_data = self.config.to_dict()
            # 隐藏API密钥
            config_data = self._mask_secrets(config_data)
            print(json.dumps(config_data, ensure_ascii=False, indent=2))
            return 0

        print("请指定操作: --set, --get, --show, --init, --reset")
        return 1

    def _init_config_file(self, config_path: Optional[str]) -> int:
        """创建默认配置文件

        Args:
            config_path: 配置文件路径

        Returns:
            退出码
        """
        save_path = config_path or os.path.join(os.getcwd(), "config.json")
        config = Config()
        config.save(save_path)
        print(f"默认配置文件已创建: {save_path}")
        return 0

    def _cmd_chat(self, args: argparse.Namespace) -> int:
        """执行chat命令

        Args:
            args: 解析后的参数

        Returns:
            退出码
        """
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)

        self.config = self._load_config(args.config)

        try:
            self.engine = self._init_engine(self.config)
        except EngineError as e:
            print(f"引擎初始化失败: {e}", file=sys.stderr)
            return 1

        if args.text:
            try:
                response = self.engine.process_text(args.text)
                print(response)
                return 0
            except EngineError as e:
                print(f"对话失败: {e}", file=sys.stderr)
                return 1

        if args.interactive:
            return self._run_interactive()

        print("请指定 --text 或 --interactive")
        return 1

    def _cmd_status(self, args: argparse.Namespace) -> int:
        """执行status命令

        Args:
            args: 解析后的参数

        Returns:
            退出码
        """
        self.config = self._load_config(args.config)

        print("VoiceCompanion 状态检查\n")

        # 配置状态
        print("配置:")
        print(f"  配置文件: {self.config.config_path or '默认'}")
        print(f"  LLM提供商: {self.config.get('llm.provider')}")
        print(f"  ASR提供商: {self.config.get('asr.provider')}")
        print(f"  TTS提供商: {self.config.get('tts.provider')}")

        # 验证配置
        try:
            self.config.validate()
            print("  配置验证: 通过")
        except ConfigError as e:
            print(f"  配置验证: 失败 - {e}")

        # 引擎状态
        print("\n引擎:")
        try:
            engine = self._init_engine(self.config)
            status = engine.get_status()
            for key, value in status.items():
                print(f"  {key}: {value}")
            engine.shutdown()
        except EngineError as e:
            print(f"  初始化失败: {e}")

        # 依赖检查
        print("\n依赖:")
        deps = [
            ("pyaudio", "pyaudio"),
            ("requests", "requests"),
            ("ffmpeg", None),
            ("sox", None),
        ]
        for name, module in deps:
            available = self._check_dependency(module)
            status_str = "已安装" if available else "未安装"
            print(f"  {name}: {status_str}")

        return 0

    @staticmethod
    def _check_dependency(module: Optional[str]) -> bool:
        """检查依赖是否可用

        Args:
            module: 模块名或None（命令行工具）

        Returns:
            是否可用
        """
        if module:
            try:
                __import__(module)
                return True
            except ImportError:
                return False
        return False

    @staticmethod
    def _mask_secrets(data: dict) -> dict:
        """隐藏敏感信息"""
        import copy
        result = copy.deepcopy(data)
        secret_keys = {"api_key", "key", "token", "secret"}

        def _mask(obj):
            if isinstance(obj, dict):
                for key in obj:
                    if any(sk in key.lower() for sk in secret_keys):
                        if obj[key] and isinstance(obj[key], str):
                            obj[key] = obj[key][:4] + "****"
                    else:
                        _mask(obj[key])

        _mask(result)
        return result

    @staticmethod
    def _get_version() -> str:
        """获取版本号"""
        try:
            from . import __version__
            return __version__
        except ImportError:
            return "unknown"

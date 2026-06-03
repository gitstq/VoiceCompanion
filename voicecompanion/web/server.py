"""
VoiceCompanion Web模块 - Web服务器

内置HTTP服务器，提供Web UI控制面板。
使用标准库http.server实现，零外部依赖。
"""

import json
import logging
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Any, Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..engine import PipelineEngine
    from ..config import Config

logger = logging.getLogger(__name__)

# HTML模板路径
_TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")
_INDEX_HTML_PATH = os.path.join(_TEMPLATE_DIR, "index.html")


def _load_index_html() -> str:
    """加载index.html模板"""
    try:
        with open(_INDEX_HTML_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.warning("index.html模板未找到，使用内联模板")
        return _get_inline_html()


class WebServer:
    """Web控制面板服务器

    提供HTTP服务器，托管Web UI控制面板。
    支持实时语音对话、配置管理和对话历史查看。

    Attributes:
        engine: 管道引擎实例
        config: 配置管理器
        host: 监听地址
        port: 监听端口

    Examples:
        >>> server = WebServer(engine, config, host="127.0.0.1", port=8080)
        >>> server.start()
    """

    def __init__(
        self,
        engine: "PipelineEngine",
        config: "Config",
        host: str = "127.0.0.1",
        port: int = 8080,
    ) -> None:
        """初始化Web服务器

        Args:
            engine: 管道引擎实例
            config: 配置管理器
            host: 监听地址
            port: 监听端口
        """
        self.engine = engine
        self.config = config
        self.host = host
        self.port = port
        self._server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self, blocking: bool = False) -> None:
        """启动Web服务器

        Args:
            blocking: 是否阻塞当前线程
        """
        handler = _create_handler(self.engine, self.config)
        self._server = HTTPServer((self.host, self.port), handler)
        self._running = True

        if blocking:
            logger.info(
                "Web服务器启动: http://%s:%d", self.host, self.port
            )
            self._server.serve_forever()
        else:
            self._thread = threading.Thread(
                target=self._run_server, daemon=True
            )
            self._thread.start()
            logger.info(
                "Web服务器启动: http://%s:%d", self.host, self.port
            )

    def _run_server(self) -> None:
        """在后台线程中运行服务器"""
        try:
            self._server.serve_forever()
        except Exception as e:
            logger.error("Web服务器异常: %s", e)
            self._running = False

    def stop(self) -> None:
        """停止Web服务器"""
        if self._server:
            self._server.shutdown()
            self._running = False
            logger.info("Web服务器已停止")

    def is_running(self) -> bool:
        """检查服务器是否正在运行

        Returns:
            服务器是否运行中
        """
        return self._running


def _create_handler(
    engine: "PipelineEngine",
    config: "Config",
) -> type:
    """创建请求处理器类

    Args:
        engine: 管道引擎实例
        config: 配置管理器

    Returns:
        请求处理器类
    """

    class RequestHandler(BaseHTTPRequestHandler):
        """HTTP请求处理器"""

        engine_ref = engine
        config_ref = config

        def log_message(self, format: str, *args: Any) -> None:
            """自定义日志格式"""
            logger.debug("Web请求: %s", format % args)

        def do_GET(self) -> None:  # noqa: N802
            """处理GET请求"""
            if self.path == "/" or self.path == "/index.html":
                self._serve_index()
            elif self.path == "/api/status":
                self._serve_status()
            elif self.path == "/api/config":
                self._serve_config()
            elif self.path == "/api/history":
                self._serve_history()
            else:
                self._send_error(404, "Not Found")

        def do_POST(self) -> None:  # noqa: N802
            """处理POST请求"""
            if self.path == "/api/chat":
                self._handle_chat()
            elif self.path == "/api/voice":
                self._handle_voice()
            elif self.path == "/api/config":
                self._handle_config_update()
            elif self.path == "/api/clear":
                self._handle_clear()
            else:
                self._send_error(404, "Not Found")

        def do_OPTIONS(self) -> None:  # noqa: N802
            """处理CORS预检请求"""
            self._set_cors_headers()
            self.send_response(204)
            self.end_headers()

        def _serve_index(self) -> None:
            """返回主页面"""
            html = _load_index_html()
            self._set_cors_headers()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

        def _serve_status(self) -> None:
            """返回引擎状态"""
            status = self.engine_ref.get_status()
            self._send_json(status)

        def _serve_config(self) -> None:
            """返回当前配置"""
            config_data = self.config_ref.to_dict()
            # 隐藏API密钥
            config_data = _mask_secrets(config_data)
            self._send_json(config_data)

        def _serve_history(self) -> None:
            """返回对话历史"""
            history = self.engine_ref.get_history()
            self._send_json({"history": history})

        def _handle_chat(self) -> None:
            """处理文本对话请求"""
            try:
                body = self._read_body()
                data = json.loads(body)
                text = data.get("text", "")
                stream = data.get("stream", False)

                if not text:
                    self._send_json({"error": "文本不能为空"}, 400)
                    return

                if stream:
                    self._send_stream_response(text)
                else:
                    response = self.engine_ref.process_text(text)
                    self._send_json({"response": response})

            except json.JSONDecodeError:
                self._send_json({"error": "无效的JSON"}, 400)
            except Exception as e:
                self._send_json({"error": str(e)}, 500)

        def _handle_voice(self) -> None:
            """处理语音识别结果"""
            try:
                body = self._read_body()
                data = json.loads(body)
                text = data.get("text", "")

                if not text:
                    self._send_json({"error": "文本不能为空"}, 400)
                    return

                response = self.engine_ref.process_text(text)
                self._send_json({"response": response})

            except json.JSONDecodeError:
                self._send_json({"error": "无效的JSON"}, 400)
            except Exception as e:
                self._send_json({"error": str(e)}, 500)

        def _handle_config_update(self) -> None:
            """处理配置更新请求"""
            try:
                body = self._read_body()
                data = json.loads(body)

                for key, value in data.items():
                    self.config_ref.set(key, value)

                self._send_json({"status": "ok", "message": "配置已更新"})

            except json.JSONDecodeError:
                self._send_json({"error": "无效的JSON"}, 400)
            except Exception as e:
                self._send_json({"error": str(e)}, 500)

        def _handle_clear(self) -> None:
            """处理清除历史请求"""
            self.engine_ref.clear_history()
            self._send_json({"status": "ok", "message": "历史已清除"})

        def _send_stream_response(self, text: str) -> None:
            """发送流式响应"""
            self._set_cors_headers()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            try:
                messages = self.engine_ref.memory.get_messages() if self.engine_ref.memory else []
                for chunk in self.engine_ref.llm.chat_stream(messages):
                    event = f"data: {json.dumps({'chunk': chunk}, ensure_ascii=False)}\n\n"
                    self.wfile.write(event.encode("utf-8"))
                    self.wfile.flush()

                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
            except Exception as e:
                error_event = f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
                self.wfile.write(error_event.encode("utf-8"))
                self.wfile.flush()

        def _read_body(self) -> str:
            """读取请求体"""
            content_length = int(self.headers.get("Content-Length", 0))
            return self.rfile.read(content_length).decode("utf-8")

        def _send_json(self, data: Any, status_code: int = 200) -> None:
            """发送JSON响应"""
            self._set_cors_headers()
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                json.dumps(data, ensure_ascii=False).encode("utf-8")
            )

        def _send_error(self, code: int, message: str) -> None:
            """发送错误响应"""
            self._set_cors_headers()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                json.dumps({"error": message}, ensure_ascii=False).encode("utf-8")
            )

        def _set_cors_headers(self) -> None:
            """设置CORS头"""
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header(
                "Access-Control-Allow-Methods", "GET, POST, OPTIONS"
            )
            self.send_header(
                "Access-Control-Allow-Headers", "Content-Type"
            )

    return RequestHandler


def _mask_secrets(data: Dict[str, Any]) -> Dict[str, Any]:
    """隐藏配置中的敏感信息

    Args:
        data: 配置数据

    Returns:
        隐藏敏感信息后的配置
    """
    import copy
    result = copy.deepcopy(data)
    secret_keys = {"api_key", "key", "token", "secret"}

    def _mask(obj: Any) -> Any:
        if isinstance(obj, dict):
            for key in obj:
                if any(sk in key.lower() for sk in secret_keys):
                    if obj[key] and isinstance(obj[key], str):
                        obj[key] = obj[key][:4] + "****"
                else:
                    _mask(obj[key])
        return obj

    return _mask(result)


def _get_inline_html() -> str:
    """返回内联HTML作为备用模板"""
    return """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>VoiceCompanion</title></head>
<body><h1>VoiceCompanion Web Panel</h1>
<p>index.html template not found. Please check the templates directory.</p>
</body></html>"""

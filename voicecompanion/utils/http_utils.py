"""
VoiceCompanion 工具模块 - HTTP请求工具

提供轻量级HTTP请求功能，优先使用requests库，
无requests时回退到标准库urllib。
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class HTTPError(Exception):
    """HTTP请求异常"""

    def __init__(self, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.status_code = status_code


class HTTPUtils:
    """HTTP请求工具类

    提供统一的HTTP请求接口，优先使用requests库（如已安装），
    否则回退到标准库urllib。支持GET、POST、流式请求等。

    Examples:
        >>> http = HTTPUtils()
        >>> response = http.post("https://api.example.com/chat", json={"msg": "hello"})
    """

    def __init__(
        self,
        timeout: int = 30,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        """初始化HTTP工具

        Args:
            timeout: 请求超时时间（秒）
            headers: 默认请求头
        """
        self.timeout = timeout
        self.default_headers = headers or {}
        self._use_requests = self._check_requests()

    @staticmethod
    def _check_requests() -> bool:
        """检查requests库是否可用"""
        try:
            import requests  # noqa: F401
            return True
        except ImportError:
            return False

    def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[bytes] = None,
        params: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
        stream: bool = False,
    ) -> Tuple[int, Any]:
        """发送HTTP请求

        Args:
            method: HTTP方法（GET, POST等）
            url: 请求URL
            headers: 请求头
            json_data: JSON请求体
            data: 原始请求体
            params: URL查询参数
            timeout: 超时时间
            stream: 是否流式响应

        Returns:
            (status_code, response_data) 元组

        Raises:
            HTTPError: 请求失败
        """
        merged_headers = {**self.default_headers, **(headers or {})}

        if json_data is not None:
            merged_headers.setdefault("Content-Type", "application/json")

        if params:
            query_string = "&".join(
                f"{k}={v}" for k, v in params.items()
            )
            url = f"{url}?{query_string}"

        if self._use_requests:
            return self._request_with_requests(
                method, url, merged_headers, json_data, data, timeout, stream
            )
        return self._request_with_urllib(
            method, url, merged_headers, json_data, data, timeout
        )

    def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
    ) -> Tuple[int, Any]:
        """发送GET请求

        Args:
            url: 请求URL
            headers: 请求头
            params: URL查询参数
            timeout: 超时时间

        Returns:
            (status_code, response_data) 元组
        """
        return self.request("GET", url, headers=headers, params=params, timeout=timeout)

    def post(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[bytes] = None,
        timeout: Optional[int] = None,
    ) -> Tuple[int, Any]:
        """发送POST请求

        Args:
            url: 请求URL
            headers: 请求头
            json_data: JSON请求体
            data: 原始请求体
            timeout: 超时时间

        Returns:
            (status_code, response_data) 元组
        """
        return self.request(
            "POST", url, headers=headers, json_data=json_data, data=data, timeout=timeout
        )

    def post_stream(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        timeout: Optional[int] = None,
    ):
        """发送流式POST请求

        Args:
            url: 请求URL
            headers: 请求头
            json_data: JSON请求体
            timeout: 超时时间

        Yields:
            流式响应的每个chunk

        Raises:
            HTTPError: 请求失败
        """
        merged_headers = {**self.default_headers, **(headers or {})}
        merged_headers.setdefault("Content-Type", "application/json")
        body = json.dumps(json_data).encode("utf-8") if json_data else b""

        req = urllib.request.Request(url, data=body, headers=merged_headers, method="POST")
        tmout = timeout or self.timeout

        try:
            response = urllib.request.urlopen(req, timeout=tmout)
            while True:
                chunk = response.read(4096)
                if not chunk:
                    break
                yield chunk
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise HTTPError(
                f"HTTP {e.code}: {error_body}", status_code=e.code
            )
        except urllib.error.URLError as e:
            raise HTTPError(f"请求失败: {e.reason}")

    def _request_with_requests(
        self,
        method: str,
        url: str,
        headers: Dict[str, str],
        json_data: Optional[Dict[str, Any]],
        data: Optional[bytes],
        timeout: Optional[int],
        stream: bool,
    ) -> Tuple[int, Any]:
        """使用requests库发送请求"""
        import requests as req

        tmout = timeout or self.timeout
        try:
            response = req.request(
                method=method,
                url=url,
                headers=headers,
                json=json_data,
                data=data,
                timeout=tmout,
                stream=stream,
            )
            if stream:
                return response.status_code, response.iter_content(chunk_size=4096)

            content_type = response.headers.get("Content-Type", "")
            if "application/json" in content_type:
                return response.status_code, response.json()
            return response.status_code, response.content
        except req.exceptions.Timeout:
            raise HTTPError(f"请求超时: {url}")
        except req.exceptions.ConnectionError:
            raise HTTPError(f"连接失败: {url}")
        except req.exceptions.RequestException as e:
            raise HTTPError(f"请求异常: {e}")

    def _request_with_urllib(
        self,
        method: str,
        url: str,
        headers: Dict[str, str],
        json_data: Optional[Dict[str, Any]],
        data: Optional[bytes],
        timeout: Optional[int],
    ) -> Tuple[int, Any]:
        """使用urllib发送请求"""
        body: Optional[bytes] = None
        if json_data is not None:
            body = json.dumps(json_data).encode("utf-8")
        elif data is not None:
            body = data

        req = urllib.request.Request(
            url, data=body, headers=headers, method=method
        )
        tmout = timeout or self.timeout

        try:
            response = urllib.request.urlopen(req, timeout=tmout)
            content_type = response.headers.get("Content-Type", "")
            response_data = response.read()

            if "application/json" in content_type:
                return response.status, json.loads(response_data.decode("utf-8"))
            return response.status, response_data
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise HTTPError(
                f"HTTP {e.code}: {error_body}", status_code=e.code
            )
        except urllib.error.URLError as e:
            raise HTTPError(f"请求失败: {e.reason}")

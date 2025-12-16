"""
网络请求基础客户端
解决50个网络检测重复问题
功能：
1. 统一的Session管理
2. 标准化的请求头
3. 超时和重试处理
4. 代理配置管理
"""

import requests
from typing import Optional, Dict, Any
import logging
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class BaseNetworkClient:
    """网络请求基础客户端"""
    
    # 标准User-Agent
    DEFAULT_USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/143.0.0.0 Safari/537.36"
    )
    
    # 标准请求头
    DEFAULT_HEADERS = {
        "User-Agent": DEFAULT_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Connection": "keep-alive",
        "Cache-Control": "max-age=0",
        "sec-ch-ua": '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    }
    
    def __init__(
        self,
        timeout: int = 10,
        max_retries: int = 3,
        pool_connections: int = 5,
        pool_maxsize: int = 10,
        logger: Optional[logging.Logger] = None,
    ):
        """
        初始化网络客户端
        
        Args:
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            pool_connections: 连接池数量
            pool_maxsize: 连接池最大大小
            logger: 日志记录器
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.logger = logger or logging.getLogger(__name__)
        
        # 创建Session
        self.session = self._create_session(pool_connections, pool_maxsize)
    
    def _create_session(self, pool_connections: int, pool_maxsize: int) -> requests.Session:
        """
        创建配置好的Session
        
        Args:
            pool_connections: 连接池数量
            pool_maxsize: 连接池最大大小
            
        Returns:
            配置好的Session对象
        """
        session = requests.Session()
        
        # 设置默认请求头
        session.headers.update(self.DEFAULT_HEADERS)
        
        # 配置重试策略
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST"],
        )
        
        # 配置适配器
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=pool_connections,
            pool_maxsize=pool_maxsize,
        )
        
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
        allow_redirects: bool = True,
        **kwargs
    ) -> requests.Response:
        """
        发送GET请求
        
        Args:
            url: 请求URL
            params: 查询参数
            headers: 额外的请求头
            timeout: 超时时间（None则使用默认值）
            allow_redirects: 是否允许重定向
            **kwargs: 其他requests参数
            
        Returns:
            Response对象
        """
        timeout = timeout if timeout is not None else self.timeout
        
        # 合并headers
        request_headers = self.DEFAULT_HEADERS.copy()
        if headers:
            request_headers.update(headers)
        
        self.logger.debug(f"GET {url}")
        
        return self.session.get(
            url,
            params=params,
            headers=request_headers,
            timeout=timeout,
            allow_redirects=allow_redirects,
            **kwargs
        )
    
    def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
        allow_redirects: bool = True,
        **kwargs
    ) -> requests.Response:
        """
        发送POST请求
        
        Args:
            url: 请求URL
            data: 表单数据
            json: JSON数据
            headers: 额外的请求头
            timeout: 超时时间（None则使用默认值）
            allow_redirects: 是否允许重定向
            **kwargs: 其他requests参数
            
        Returns:
            Response对象
        """
        timeout = timeout if timeout is not None else self.timeout
        
        # 合并headers
        request_headers = self.DEFAULT_HEADERS.copy()
        if headers:
            request_headers.update(headers)
        
        self.logger.debug(f"POST {url}")
        
        return self.session.post(
            url,
            data=data,
            json=json,
            headers=request_headers,
            timeout=timeout,
            allow_redirects=allow_redirects,
            **kwargs
        )
    
    def head(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
        **kwargs
    ) -> requests.Response:
        """
        发送HEAD请求
        
        Args:
            url: 请求URL
            headers: 额外的请求头
            timeout: 超时时间（None则使用默认值）
            **kwargs: 其他requests参数
            
        Returns:
            Response对象
        """
        timeout = timeout if timeout is not None else self.timeout
        
        # 合并headers
        request_headers = self.DEFAULT_HEADERS.copy()
        if headers:
            request_headers.update(headers)
        
        self.logger.debug(f"HEAD {url}")
        
        return self.session.head(
            url,
            headers=request_headers,
            timeout=timeout,
            **kwargs
        )
    
    def check_connectivity(
        self,
        url: str,
        timeout: Optional[int] = None,
        disable_proxy: bool = False,
    ) -> bool:
        """
        检查网络连通性
        
        Args:
            url: 测试URL
            timeout: 超时时间
            disable_proxy: 是否禁用代理（校园网检测需要）
            
        Returns:
            是否连通
        """
        timeout = timeout if timeout is not None else self.timeout
        
        try:
            # 校园网检测需要禁用代理
            proxies = {"http": None, "https": None} if disable_proxy else None
            
            response = requests.get(
                url,
                timeout=timeout,
                allow_redirects=False,
                proxies=proxies,
            )
            
            # 对于检测URL，任何响应都表示网络连通
            self.logger.debug(f"Connectivity check: {url} - Status {response.status_code}")
            return True
            
        except requests.RequestException as e:
            self.logger.debug(f"Connectivity check failed: {url} - {e}")
            return False
    
    def close(self):
        """关闭Session"""
        if self.session:
            self.session.close()
            self.logger.debug("Session closed")
    
    def __enter__(self):
        """上下文管理器入口"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.close()

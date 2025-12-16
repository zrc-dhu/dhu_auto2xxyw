"""
网络连通性检测工具模块
提供统一的网络检测接口，避免代码重复
"""

import subprocess
import platform
from typing import Tuple, Optional, Any

from common.logger_factory import LoggerFactory
from common.network_client import BaseNetworkClient


class NetworkChecker:
    """统一的网络连通性检测工具"""
    
    def __init__(self, timeout: int = 5):
        """
        初始化网络检测器
        
        Args:
            timeout: 请求超时时间(秒)
        """
        self.timeout = timeout
        self.logger = LoggerFactory.get_logger(__name__)
        self.client = BaseNetworkClient(timeout=timeout, logger=self.logger)
    
    def check_internet(self) -> bool:
        """
        检测是否有互联网连接（ping sohu.com）
        
        Returns:
            True: 有互联网连接
            False: 完全断网
        """
        try:
            # 根据操作系统选择 ping 命令参数
            param = '-n' if platform.system().lower() == 'windows' else '-c'
            
            # ping sohu.com 一次，超时 2 秒
            command = ['ping', param, '1', '-w', '2000', 'sohu.com'] if platform.system().lower() == 'windows' \
                     else ['ping', param, '1', '-W', '2', 'sohu.com']
            
            result = subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=3
            )
            
            return result.returncode == 0
            
        except Exception as e:
            self.logger.debug(f"Internet check failed: {e}")
            return False
    
    def check_campus_network(self, detection_url: str = "http://1.2.3.4") -> Tuple[bool, int]:
        """
        检测校园网连接状态
        
        Args:
            detection_url: 校园网检测地址
            
        Returns:
            (是否已登录, HTTP状态码)
            - (True, 200): 已登录，校园网连接成功
            - (False, 302): 未登录，需要认证
            - (False, 0): 无法连接
        """
        try:
            response = self.client.get(
                detection_url,
                allow_redirects=False,
                proxies={"http": None, "https": None}  # 禁用代理，直连校园网
            )
            
            # 只有返回200才算是校园网连接成功
            if response.status_code == 200:
                self.logger.debug(f"Campus network connected: {detection_url} returned 200")
                return True, 200
            else:
                # 被重定向或其他状态码都认为需要登录
                self.logger.debug(f"Login required: {detection_url} returned {response.status_code}")
                return False, response.status_code
                
        except Exception as e:
            self.logger.debug(f"Cannot access {detection_url}: {e}")
            return False, 0
    
    def check_external_website(
        self, 
        test_url: str = "http://www.baidu.com",
        session: Optional[Any] = None  # requests.Session对象
    ) -> bool:
        """
        检测外部网站是否可访问（用于验证登录后的网络状态）
        
        Args:
            test_url: 测试URL
            session: 可选的 requests.Session 对象（如果需要携带 cookie）
            
        Returns:
            是否可访问
        """
        try:
            # 使用提供的 session 或统一网络客户端
            if session:
                response = session.get(
                    test_url,
                    timeout=self.timeout,
                    allow_redirects=False,
                )
            else:
                response = self.client.get(
                    test_url,
                    allow_redirects=False,
                )
            
            # 如果能正常访问，说明已登录
            if response.status_code == 200:
                self.logger.debug(f"External website accessible: {test_url}")
                return True
            
            # 如果被重定向到Portal，说明未登录
            if response.status_code in [301, 302, 303, 307, 308]:
                self.logger.debug(f"Redirected, login required")
                return False
                
        except Exception as e:
            self.logger.debug(f"External website check failed: {e}")
            return False
        
        return False
    
    def diagnose_network(self, detection_url: str = "http://1.2.3.4") -> str:
        """
        诊断网络状态，返回详细信息
        
        Args:
            detection_url: 校园网检测地址
            
        Returns:
            网络诊断信息
        """
        # 检查校园网
        campus_online, status_code = self.check_campus_network(detection_url)
        
        if campus_online:
            return "Campus network connected"
        
        # 校园网不通，检查是否完全断网
        if self.check_internet():
            if status_code in [301, 302, 303, 307, 308]:
                return "Internet connected, but need campus login"
            else:
                return f"Internet connected, but {detection_url} unreachable (status: {status_code})"
        else:
            return "No internet connection (ping failed)"

"""
校园网认证模块
功能：
1. Portal登录认证
2. 智能重试策略(指数退避)
3. 会话状态持久化
4. 登录参数提取和处理
"""

import requests
import time
import json
from typing import Optional, Dict, Any
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import logging

from network_utils import NetworkChecker


class CampusAuthenticator:
    """校园网认证器"""

    def __init__(
        self,
        username: str,
        password: str,
        portal_url: str,
        redirect_url: Optional[str] = None,
        timeout: int = 10,
        session_file: str = "config/.session",
    ):
        """
        初始化认证器

        Args:
            username: 用户名
            password: 密码
            portal_url: Portal登录地址
            redirect_url: 重定向URL（switch_hmsj.php?带参数）
            timeout: 请求超时时间
            session_file: 会话持久化文件路径
        """
        self.username = username
        self.password = password
        self.portal_url = portal_url
        self.redirect_url = redirect_url
        self.timeout = timeout
        self.session_file = Path(session_file)
        self.logger = logging.getLogger(__name__)
        
        # 初始化网络检测工具
        self.network_checker = NetworkChecker(timeout=timeout)

        # 创建Session对象
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36",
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
        )

        # 加载持久化会话
        self._load_session()

    def _load_session(self):
        """从文件加载会话"""
        if self.session_file.exists():
            try:
                with open(self.session_file, "r") as f:
                    session_data = json.load(f)
                    cookies = session_data.get("cookies", {})
                    for name, value in cookies.items():
                        self.session.cookies.set(name, value)
                self.logger.debug("会话已加载")
            except Exception as e:
                self.logger.warning(f"加载会话失败: {e}")

    def _save_session(self):
        """保存会话到文件"""
        try:
            self.session_file.parent.mkdir(parents=True, exist_ok=True)
            session_data = {
                "cookies": dict(self.session.cookies),
                "timestamp": time.time(),
            }
            with open(self.session_file, "w") as f:
                json.dump(session_data, f)
            self.logger.debug("Session saved")
        except Exception as e:
            self.logger.warning(f"Failed to save session: {e}")

    def _build_login_post_url(self) -> str:
        """构造实际登录提交地址 /post.php"""
        parsed = urlparse(self.portal_url)
        return f"{parsed.scheme}://{parsed.netloc}/post.php"

    def _prepare_portal_cookies(self):
        """根据当前账号信息准备与浏览器类似的 Cookie"""
        parsed = urlparse(self.portal_url)
        domain = parsed.netloc

        # 设置与抓包中相同的字段名
        self.session.cookies.set("myusername", self.username, domain=domain)
        self.session.cookies.set("pwd", self.password, domain=domain)
        # PHPSESSID 通常由服务器在首次访问 Login.html 时下发

    def _build_status_query_url(self) -> str:
        """构造状态查询地址 Query.html?p=status&account=xxx&s=xxx"""
        parsed = urlparse(self.portal_url)
        # /portalcloud/page/2/PC/chn/Login.html -> /portalcloud/page/2/PC/chn/Query.html
        # 如果portal_url不包含完整路径（如只是switch_hmsj.php），则构造默认路径
        if '/Login.html' in parsed.path or '/page/' in parsed.path:
            base_path = parsed.path.rsplit("/", 1)[0]
        else:
            # 使用默认路径
            base_path = "/portalcloud/page/2/PC/chn"
        
        ts = int(time.time())
        return (
            f"{parsed.scheme}://{parsed.netloc}"
            f"{base_path}/Query.html?p=status&account={self.username}&s={ts}"
        )

    def check_portal_status(self) -> bool:
        """
        调用 Query.html 检查当前账号在线状态
        优先检查Login页面是否提示"用户已在线"
        """
        try:
            # 1. 先访问 Login.html，看是否提示"用户已在线"
            self.logger.debug(f"Checking portal login page: {self.portal_url}")
            resp_login = self.session.get(
                self.portal_url,
                timeout=self.timeout,
                allow_redirects=True,
                headers={
                    "Referer": self.portal_url,
                },
            )

            final_url = resp_login.url
            text = resp_login.text

            # 登录页 URL 或内容里出现"用户已在线"，视为在线状态
            if (
                "error=%E7%94%A8%E6%88%B7%E5%B7%B2%E5%9C%A8%E7%BA%BF" in final_url
                or "%E7%94%A8%E6%88%B7%E5%B7%B2%E5%9C%A8%E7%BA%BF" in final_url
                or "用户已在线" in text
                or "user already online" in text.lower()
            ):
                self.logger.info("Portal status: ONLINE (user already online)")
                return True

            # 2. 再访问 Query.html?p=status 作为辅助判断
            status_url = self._build_status_query_url()
            self.logger.debug(f"Checking portal status page: {status_url}")
            
            resp_status = self.session.get(
                status_url,
                timeout=self.timeout,
                allow_redirects=True,
                headers={
                    "Referer": self.portal_url,
                },
            )

            if resp_status.status_code == 200:
                text2 = resp_status.text
                text2_lower = text2.lower()
                
                # 检查是否在线
                if "在线" in text2 or "online" in text2_lower:
                    self.logger.info("Portal status: ONLINE")
                    return True
                elif "离线" in text2 or "offline" in text2_lower:
                    self.logger.debug("Portal status: offline")
                    return False
                else:
                    # 无明确标识，默认认为需要登录
                    self.logger.debug("Portal status: unknown, assume offline")
                    return False

            self.logger.error(
                f"Portal status query failed, status code: {resp_status.status_code}"
            )
            return False

        except Exception as e:
            self.logger.error(f"Query portal status failed: {e}")
            return False

    def extract_login_params(self, portal_page_url: str) -> Optional[Dict[str, str]]:
        """
        从Portal页面提取登录参数

        Args:
            portal_page_url: Portal页面URL

        Returns:
            登录参数字典
        """
        try:
            response = self.session.get(portal_page_url, timeout=self.timeout)
            parsed_url = urlparse(response.url)
            params = parse_qs(parsed_url.query)

            # 提取DHU校园网Portal参数
            login_params = {
                "switchip": params.get("switchip", [""]) [0],
                "ip": params.get("ip", [""]) [0],
                "wlanacname": params.get("wlanacname", [""]) [0],
                "url": params.get("url", [""]) [0],
                # 兼容其他可能的参数名
                "wlanuserip": params.get("wlanuserip", params.get("ip", [""]))[0],
                "wlanacip": params.get("wlanacip", params.get("switchip", [""]))[0],
            }

            # 过滤空值
            login_params = {k: v for k, v in login_params.items() if v}

            self.logger.debug(f"提取到登录参数: {list(login_params.keys())}")
            return login_params

        except Exception as e:
            self.logger.error(f"提取登录参数失败: {e}")
            return None

    def perform_login(self, extra_params: Optional[Dict[str, str]] = None) -> bool:
        """
        执行登录操作 - 完全按照真实抓包实现
        核心：POST /post.php with username/password/savePWD=on

        Args:
            extra_params: 额外的登录参数（可选，暂不使用）

        Returns:
            是否登录成功
        """
        try:
            # 1. 先检查是否已在线，避免重复登录
            if self.check_portal_status():
                self.logger.info("Already online, skip login POST")
                return True

            # 2. 访问重定向URL或Login.html，获取PHPSESSID和建立会话
            if self.redirect_url:
                # 优先访问 redirect_url (switch_hmsj.php?...)
                self.logger.debug(f"Accessing redirect URL: {self.redirect_url}")
                resp_login = self.session.get(
                    self.redirect_url,
                    timeout=self.timeout,
                    allow_redirects=True,
                )
                referer_url = self.redirect_url  # Referer 用重定向URL
            else:
                # 降级：直接访问 Login.html
                self.logger.debug(f"Accessing login page: {self.portal_url}")
                resp_login = self.session.get(
                    self.portal_url,
                    timeout=self.timeout,
                    allow_redirects=True,
                )
                referer_url = resp_login.url  # Referer 用最终URL
            
            # 解析域名
            login_url_with_query = resp_login.url
            parsed = urlparse(login_url_with_query)
            domain = parsed.netloc
            
            # 检查 PHPSESSID
            if 'PHPSESSID' in self.session.cookies:
                self.logger.debug(f"Got PHPSESSID: {self.session.cookies.get('PHPSESSID')}")
            else:
                self.logger.debug("PHPSESSID not set, will try login anyway")

            # 3. 设置 Cookie（按抓包：pwd + myusername + PHPSESSID）
            self.session.cookies.set("myusername", self.username, domain=domain)
            self.session.cookies.set("pwd", self.password, domain=domain)

            # 4. 构造 POST 请求地址：使用根路径 /post.php
            post_url = f"{parsed.scheme}://{parsed.netloc}/post.php"
            
            # 表单数据（按抓包：username/password/savePWD=on）
            login_data = {
                "username": self.username,
                "password": self.password,
                "savePWD": "on",
            }

            self.logger.info(f"Logging in: {self.username}@{post_url}")

            # 5. 发送 POST 请求（Referer 使用重定向URL，带switchip/ip/url参数）
            resp_post = self.session.post(
                post_url,
                data=login_data,
                timeout=self.timeout,
                allow_redirects=False,  # 不自动跟随302，我们手动处理
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Origin": f"{parsed.scheme}://{parsed.netloc}",
                    "Referer": referer_url,  # 使用 switch_hmsj.php?带参数的URL
                    "Cache-Control": "max-age=0",
                },
            )

            # 6. 处理响应
            self.logger.debug(
                f"Login POST response: status={resp_post.status_code}, "
                f"location={resp_post.headers.get('location', 'None')}"
            )

            # 情况A：302 跳转到 switch.php?p=status（按抓包，这是成功标志）
            if resp_post.status_code in (301, 302, 303, 307, 308):
                location = resp_post.headers.get("location", "")
                
                # A1: 跳转到 switch.php?p=status -> 登录成功
                if "switch.php?p=status" in location:
                    self.logger.info("Login success: redirected to switch.php?p=status")
                    
                    # 跟随到状态页面
                    try:
                        from urllib.parse import urljoin
                        status_url = urljoin(post_url, location)
                        self.session.get(
                            status_url,
                            timeout=self.timeout,
                            allow_redirects=True,
                        )
                    except Exception as e:
                        self.logger.debug(f"Follow status redirect: {e}")
                    
                    # 保存会话并返回成功（不再依赖状态查询确认，因为可能404）
                    self._save_session()
                    return True
                
                # A2: 跳转到 switch.php?p=login&error=用户已在线 -> 已在线，也是成功
                elif "switch.php?p=login" in location and "error" in location:
                    # 检查是否为"用户已在线"（可能是URL编码、正常中文或乱码形式）
                    lower_location = location.lower()
                    if ("%E7%94%A8%E6%88%B7%E5%B7%B2%E5%9C%A8%E7%BA%BF" in location 
                        or "用户已在线" in location
                        or "ç¨æ·å·²å¨çº¿" in location
                        or "already" in lower_location):
                        self.logger.debug("User already online, silent monitoring mode")
                        self._save_session()
                        return True
                    else:
                        # 其他错误提示
                        self.logger.error(f"Login error redirect: {location}")
                        return False
                else:
                    self.logger.warning(f"Unexpected redirect location: {location}")
                    return False

            # 情况B：200 响应（可能是错误提示或已在线）
            if resp_post.status_code == 200:
                text = resp_post.text
                text_lower = text.lower()
                
                # 增强调试输出：显示更多响应内容
                self.logger.debug(f"Login response body (first 500 chars): {text[:500]}")
                
                # 打印当前 cookie 信息用于调试
                current_cookies = dict(self.session.cookies)
                if current_cookies:
                    self.logger.debug(f"Current cookies: {current_cookies}")
                else:
                    self.logger.debug("No cookies set")
                
                # 检查成功标识
                success_indicators = [
                    "登录成功",
                    "用户已在线",
                    "user already online",
                    "login success",
                    "successfully",
                ]
                
                for indicator in success_indicators:
                    if indicator in text or indicator in text_lower:
                        self.logger.info(f"Login success: {indicator}")
                        self._save_session()
                        return True
                
                # 检查错误标识
                error_indicators = [
                    "密码错误",
                    "用户名错误",
                    "账号不存在",
                    "no_session_found",
                    "password error",
                    "username error",
                ]
                
                for error in error_indicators:
                    if error in text or error in text_lower:
                        # 在 no_session_found 错误时特别打印 cookie 信息
                        if error == "no_session_found":
                            self.logger.error(f"Login failed: {error}")
                            self.logger.error(f"Cookies when no_session_found: {current_cookies}")
                            self.logger.error(f"Response headers: {dict(resp_post.headers)}")
                        else:
                            self.logger.error(f"Login failed: {error}")
                        return False
                
                # 无法判断，返回失败
                self.logger.warning("Cannot determine login status from response")
                self.logger.warning(f"Full response text: {text}")
                return False

            # 情况C：其他状态码
            self.logger.error(
                f"Login request failed, status code: {resp_post.status_code}"
            )
            return False

        except Exception as e:
            self.logger.error(f"Exception during login: {e}")
            return False

    def login_with_retry(
        self, max_retries: int = 3, base_delay: int = 2
    ) -> bool:
        """
        带重试的登录（指数退避策略）

        Args:
            max_retries: 最大重试次数
            base_delay: 基础延迟时间(秒)

        Returns:
            是否最终登录成功
        """
        for attempt in range(max_retries):
            try:
                # 提取登录参数
                params = self.extract_login_params(self.portal_url)

                # 执行登录
                if self.perform_login(params):
                    return True

                # 登录失败，计算退避时间
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    self.logger.info(f"Login failed, retrying in {delay}s... ({attempt + 1}/{max_retries})")
                    time.sleep(delay)

            except Exception as e:
                self.logger.error(f"Login attempt {attempt + 1} failed: {e}")

        self.logger.error(f"Login failed after {max_retries} attempts")
        return False

    def check_online_status(self, test_url: str = "http://www.baidu.com") -> bool:
        """
        检查当前在线状态

        Args:
            test_url: 测试URL

        Returns:
            是否在线
        """
        # 使用统一的网络检测工具
        return self.network_checker.check_external_website(test_url)

    def logout(self) -> bool:
        """
        登出操作

        Returns:
            是否成功登出
        """
        try:
            logout_data = {
                "username": self.username,
                "action": "logout",
            }

            response = self.session.post(
                self.portal_url,
                data=logout_data,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                self.logger.info("Logged out")
                # 清除会话
                self.session.cookies.clear()
                if self.session_file.exists():
                    self.session_file.unlink()
                return True

        except Exception as e:
            self.logger.error(f"Logout failed: {e}")

        return False

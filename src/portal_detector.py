"""
动态Portal检测模块
功能：
1. 自动检测校园网Portal登录地址
2. 实现Captive Portal重定向检测
3. DNS解析回退机制
4. Portal URL评分系统
"""

import requests
import time
from typing import List, Optional, Dict, Tuple
from urllib.parse import urlparse, parse_qs
import logging

from network_utils import NetworkChecker


class PortalDetector:
    """校园网Portal动态检测器"""

    def __init__(
        self,
        portal_urls: List[str],
        portal_base_domains: List[str] = None,
        detection_url: str = "http://1.2.3.4",
        timeout: int = 5,
    ):
        """
        初始化Portal检测器

        Args:
            portal_urls: Portal地址列表（可为空，将从重定向中动态获取）
            portal_base_domains: Portal基础域名列表（如portal/1/2.dhu.edu.cn）
            detection_url: 用于检测网络连通性的URL
            timeout: 请求超时时间(秒)
        """
        self.portal_urls = portal_urls if portal_urls else []
        self.portal_base_domains = portal_base_domains if portal_base_domains else []
        self.detection_url = detection_url
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
        
        # 初始化网络检测工具
        self.network_checker = NetworkChecker(timeout=timeout)

        # Portal评分数据
        self.portal_scores: Dict[str, Dict] = {
            url: {"success_count": 0, "fail_count": 0, "avg_response_time": 0.0}
            for url in portal_urls
        }
        
        # 动态发现的Portal地址缓存
        self.discovered_portals: List[str] = []
        
        # 保存最近一次的重定向URL（switch_hmsj.php?带参数）
        self.last_redirect_url: Optional[str] = None

    def detect_captive_portal(self) -> Tuple[bool, Optional[str]]:
        """
        检测是否处于Captive Portal环境
        使用简单HTTP地址触发Portal重定向（符合校园网官方建议）

        Returns:
            (是否需要登录, Portal重定向URL)
        """
        try:
            response = requests.get(
                self.detection_url,
                timeout=self.timeout,
                allow_redirects=False,
            )

            # 检查是否被重定向到Portal页面
            if response.status_code in [301, 302, 303, 307, 308]:
                redirect_url = response.headers.get("Location", "")
                self.last_redirect_url = redirect_url  # 保存原始重定向URL
                self.logger.info(f"Portal redirect detected: {redirect_url}")
                return True, redirect_url

            # 对于1.2.3.4这样的地址，任何非重定向响应都认为已登录
            if response.status_code == 200:
                self.logger.info("Network connected, no login required")
                return False, None

        except requests.RequestException as e:
            # 简化错误提示，只显示关键信息
            self.logger.error(f"Cannot connect to {self.detection_url}")
            
            # 使用统一的网络诊断
            diagnosis = self.network_checker.diagnose_network(self.detection_url)
            if "No internet" in diagnosis:
                self.logger.error(diagnosis)
            else:
                self.logger.warning(diagnosis)
            
            return True, None

        return False, None

    def extract_portal_from_redirect(self, redirect_url: str) -> Optional[str]:
        """
        从重定向URL中提取Portal完整地址（支持动态page参数）
        注意：需要返回Login.html而不是switch_hmsj.php

        Args:
            redirect_url: 重定向的完整URL

        Returns:
            Portal完整登录地址（Login.html）
        """
        try:
            parsed = urlparse(redirect_url)
            
            # 检查是否是已知的Portal域名
            is_known_domain = False
            for domain in self.portal_base_domains:
                if domain in parsed.netloc:
                    is_known_domain = True
                    break
            
            if is_known_domain:
                # 如果重定向到switch_hmsj.php或switch.php，需要再次访问获取Login.html
                if 'switch_hmsj.php' in parsed.path or 'switch.php' in parsed.path:
                    self.logger.debug(f"Following redirect chain from {redirect_url}")
                    try:
                        # 跟随重定向链，获取最终的Login.html
                        response = requests.get(
                            redirect_url,
                            timeout=self.timeout,
                            allow_redirects=True,
                        )
                        final_url = response.url
                        final_parsed = urlparse(final_url)
                        
                        # 使用最终的Login.html地址
                        if 'Login.html' in final_parsed.path:
                            portal_url = f"{final_parsed.scheme}://{final_parsed.netloc}{final_parsed.path}"
                        else:
                            # 如果没有Login.html，使用重定向后的完整地址
                            portal_url = f"{final_parsed.scheme}://{final_parsed.netloc}{final_parsed.path}"
                        
                        self.logger.debug(f"Final Login URL: {portal_url}")
                    except Exception as e:
                        self.logger.warning(f"Failed to follow redirect chain: {e}")
                        # 降级：直接使用原始重定向URL
                        portal_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                else:
                    # 直接使用重定向的完整URL（包含动态page参数）
                    portal_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                
                # 添加到发现列表
                if portal_url not in self.discovered_portals:
                    self.discovered_portals.append(portal_url)
                    self.logger.info(f"Discovered new Portal URL: {portal_url}")
                    
                    # 初始化评分
                    if portal_url not in self.portal_scores:
                        self.portal_scores[portal_url] = {
                            "success_count": 0,
                            "fail_count": 0,
                            "avg_response_time": 0.0,
                        }
                
                return portal_url
            else:
                # 未知域名，记录警告
                portal_base = f"{parsed.scheme}://{parsed.netloc}"
                self.logger.warning(f"Unknown Portal domain detected: {portal_base}")
                return None

        except Exception as e:
            self.logger.error(f"Failed to extract Portal URL: {e}")
            return None

    def test_portal_availability(self, portal_url: str) -> Tuple[bool, float]:
        """
        测试Portal地址的可用性

        Args:
            portal_url: Portal地址

        Returns:
            (是否可用, 响应时间)
        """
        start_time = time.time()
        try:
            response = requests.get(
                portal_url,
                timeout=self.timeout,
                allow_redirects=True,
            )
            response_time = time.time() - start_time

            if response.status_code == 200:
                self.logger.debug(f"Portal {portal_url} 可用，响应时间: {response_time:.2f}s")
                return True, response_time
            else:
                self.logger.warning(
                    f"Portal {portal_url} 返回状态码: {response.status_code}"
                )
                return False, response_time

        except requests.RequestException as e:
            response_time = time.time() - start_time
            self.logger.error(f"Portal {portal_url} 不可用: {e}")
            return False, response_time

    def update_portal_score(self, portal_url: str, success: bool, response_time: float):
        """
        更新Portal评分

        Args:
            portal_url: Portal地址
            success: 是否成功
            response_time: 响应时间
        """
        if portal_url not in self.portal_scores:
            self.portal_scores[portal_url] = {
                "success_count": 0,
                "fail_count": 0,
                "avg_response_time": 0.0,
            }

        score = self.portal_scores[portal_url]

        if success:
            score["success_count"] += 1
        else:
            score["fail_count"] += 1

        # 更新平均响应时间
        total_count = score["success_count"] + score["fail_count"]
        score["avg_response_time"] = (
            score["avg_response_time"] * (total_count - 1) + response_time
        ) / total_count

    def get_best_portal(self) -> Optional[str]:
        """
        获取评分最高的Portal地址

        Returns:
            最优Portal地址
        """
        best_portal = None
        best_score = -1

        for portal_url, score_data in self.portal_scores.items():
            total_count = score_data["success_count"] + score_data["fail_count"]
            if total_count == 0:
                continue

            # 计算综合评分：成功率 * 0.7 + 响应速度评分 * 0.3
            success_rate = score_data["success_count"] / total_count
            # 响应时间越短越好，转换为评分(最高1分)
            speed_score = max(0, 1 - score_data["avg_response_time"] / 10)

            combined_score = success_rate * 0.7 + speed_score * 0.3

            self.logger.debug(
                f"Portal {portal_url} 评分: {combined_score:.3f} "
                f"(成功率:{success_rate:.2%}, 平均响应:{score_data['avg_response_time']:.2f}s)"
            )

            if combined_score > best_score:
                best_score = combined_score
                best_portal = portal_url

        return best_portal

    def find_active_portal(self) -> Optional[str]:
        """
        查找当前可用的Portal地址（优先使用重定向检测）

        Returns:
            可用的Portal地址
        """
        self.logger.info("Starting Portal detection...")

        # 首先尝试检测重定向（这是获取动态Portal URL的主要方式）
        needs_login, redirect_url = self.detect_captive_portal()
        if not needs_login:
            self.logger.info("Network is already connected, no login required")
            return None

        if redirect_url:
            portal = self.extract_portal_from_redirect(redirect_url)
            if portal:
                available, response_time = self.test_portal_availability(portal)
                self.update_portal_score(portal, available, response_time)
                if available:
                    self.logger.info(f"Active Portal found: {portal}")
                    return portal

        # 如果有之前发现的Portal，尝试使用
        all_portals = self.discovered_portals + self.portal_urls
        for portal_url in all_portals:
            available, response_time = self.test_portal_availability(portal_url)
            self.update_portal_score(portal_url, available, response_time)

        # 返回评分最高的Portal
        best_portal = self.get_best_portal()
        if best_portal:
            self.logger.info(f"Best Portal selected: {best_portal}")
        else:
            self.logger.error("No available Portal found")

        return best_portal

    def get_portal_status(self) -> Dict:
        """
        获取所有Portal的状态信息

        Returns:
            Portal状态字典
        """
        return {
            "portal_scores": self.portal_scores,
            "best_portal": self.get_best_portal(),
            "last_check": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

"""
网络状态监控模块
功能：
1. 多点网络连通性检测
2. 网络变化事件监听
3. 自适应检测间隔算法
4. 断网自动重连
"""

import time
import threading
from typing import Callable, Optional, List
from enum import Enum
import logging


class NetworkStatus(Enum):
    """网络状态枚举"""

    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"


class NetworkWatcher:
    """网络状态监控器"""

    def __init__(
        self,
        check_interval: int = 30,
        offline_threshold: int = 5,
        on_offline_callback: Optional[Callable] = None,
        on_online_callback: Optional[Callable] = None,
    ):
        """
        初始化网络监控器

        Args:
            check_interval: 网络检查间隔(秒)
            offline_threshold: 判定离线的连续失败次数
            on_offline_callback: 断网时的回调函数
            on_online_callback: 恢复网络时的回调函数
        """
        self.check_interval = check_interval
        self.offline_threshold = offline_threshold
        self.on_offline_callback = on_offline_callback
        self.on_online_callback = on_online_callback

        self.logger = logging.getLogger(__name__)

        # 状态变量
        self.current_status = NetworkStatus.UNKNOWN
        self.consecutive_failures = 0
        self.is_running = False
        self._monitor_thread: Optional[threading.Thread] = None

        # 自适应间隔
        self.adaptive_interval = check_interval
        self.min_interval = 10
        self.max_interval = 300

    def check_connectivity(self, test_urls: Optional[List[str]] = None) -> bool:
        """
        检查网络连通性

        Args:
            test_urls: 测试URL列表

        Returns:
            是否在线
        """
        import requests

        if test_urls is None:
            test_urls = [
                "http://www.msftconnecttest.com/connecttest.txt",
                "http://www.baidu.com",
                "http://www.google.com",
            ]

        # 尝试所有测试URL，只要有一个成功就认为在线
        for url in test_urls:
            try:
                response = requests.get(url, timeout=5, allow_redirects=False)

                # 如果返回200或被重定向，说明网络可达
                if response.status_code in [200, 301, 302, 303, 307, 308]:
                    self.logger.debug(f"网络检测成功: {url}")
                    return True

            except requests.RequestException:
                continue

        self.logger.debug("所有网络检测失败")
        return False

    def _update_adaptive_interval(self, is_online: bool):
        """
        更新自适应检测间隔

        Args:
            is_online: 当前是否在线
        """
        if is_online:
            # 网络正常，逐步增加检测间隔
            self.adaptive_interval = min(
                self.adaptive_interval * 1.2, self.max_interval
            )
        else:
            # 网络异常，减少检测间隔以快速发现恢复
            self.adaptive_interval = max(
                self.adaptive_interval * 0.5, self.min_interval
            )

        self.logger.debug(f"自适应间隔调整为: {self.adaptive_interval:.1f}秒")

    def _handle_status_change(self, new_status: NetworkStatus):
        """
        处理网络状态变化

        Args:
            new_status: 新的网络状态
        """
        if new_status == self.current_status:
            return

        old_status = self.current_status
        self.current_status = new_status

        self.logger.info(f"网络状态变化: {old_status.value} -> {new_status.value}")

        # 触发回调
        if new_status == NetworkStatus.OFFLINE and self.on_offline_callback:
            try:
                self.on_offline_callback()
            except Exception as e:
                self.logger.error(f"离线回调执行失败: {e}")

        elif new_status == NetworkStatus.ONLINE and self.on_online_callback:
            try:
                self.on_online_callback()
            except Exception as e:
                self.logger.error(f"在线回调执行失败: {e}")

    def _monitor_loop(self):
        """监控循环"""
        self.logger.info("网络监控已启动")

        while self.is_running:
            try:
                # 检查网络连通性
                is_online = self.check_connectivity()

                if is_online:
                    # 网络正常
                    self.consecutive_failures = 0

                    if self.current_status != NetworkStatus.ONLINE:
                        self._handle_status_change(NetworkStatus.ONLINE)

                    self._update_adaptive_interval(True)

                else:
                    # 网络异常
                    self.consecutive_failures += 1
                    self.logger.warning(
                        f"网络检测失败 ({self.consecutive_failures}/{self.offline_threshold})"
                    )

                    # 达到离线阈值
                    if self.consecutive_failures >= self.offline_threshold:
                        if self.current_status != NetworkStatus.OFFLINE:
                            self._handle_status_change(NetworkStatus.OFFLINE)

                    self._update_adaptive_interval(False)

                # 等待下次检测
                time.sleep(self.adaptive_interval)

            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                time.sleep(self.check_interval)

        self.logger.info("网络监控已停止")

    def start(self):
        """启动网络监控"""
        if self.is_running:
            self.logger.warning("网络监控已在运行")
            return

        self.is_running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop, daemon=True, name="NetworkWatcher"
        )
        self._monitor_thread.start()

        self.logger.info("网络监控线程已启动")

    def stop(self):
        """停止网络监控"""
        if not self.is_running:
            self.logger.warning("网络监控未运行")
            return

        self.is_running = False

        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)

        self.logger.info("网络监控已停止")

    def get_status(self) -> NetworkStatus:
        """
        获取当前网络状态

        Returns:
            当前网络状态
        """
        return self.current_status

    def force_check(self) -> NetworkStatus:
        """
        强制立即检查网络状态

        Returns:
            检查后的网络状态
        """
        is_online = self.check_connectivity()

        if is_online:
            self.consecutive_failures = 0
            self._handle_status_change(NetworkStatus.ONLINE)
        else:
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.offline_threshold:
                self._handle_status_change(NetworkStatus.OFFLINE)

        return self.current_status

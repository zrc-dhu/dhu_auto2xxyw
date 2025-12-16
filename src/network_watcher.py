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

from network_utils import NetworkChecker
from common.logger_factory import LoggerFactory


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

        # 使用统一日志工厂
        self.logger = LoggerFactory.get_logger(__name__)
        
        # 初始化网络检测工具
        self.network_checker = NetworkChecker(timeout=5)

        # 状态变量
        self.current_status = NetworkStatus.UNKNOWN
        self.consecutive_failures = 0
        self.is_running = False
        self._monitor_thread: Optional[threading.Thread] = None
        
        # 记录是否已显示过网络连接成功提示
        self._internet_success_shown = False

        # 自适应间隔
        self.adaptive_interval = check_interval
        self.min_interval = 10
        self.max_interval = 300

    def check_connectivity(self, test_urls: Optional[List[str]] = None) -> bool:
        """
        检查网络连通性
        优先检查校园网连接，如果校园网未连接但有互联网，仍然认为是在线状态

        Args:
            test_urls: 测试URL列表（保留参数兼容性，但优先使用校园网专用检测）

        Returns:
            是否在线（校园网连接成功或有互联网连接）
        """
        # 首先检查校园网
        is_campus_online, status_code = self.network_checker.check_campus_network("http://1.2.3.4")
        if is_campus_online:
            return True
        
        # 校园网未连接，检查是否有互联网连接
        has_internet = self.network_checker.check_internet()
        if has_internet:
            # 有互联网说明网络正常，返回 True，但不在这里显示消息
            return True
        
        # 完全断网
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

        self.logger.debug(f"Adaptive interval adjusted to: {self.adaptive_interval:.1f}s")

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

        self.logger.debug(f"Network status changed: {old_status.value} -> {new_status.value}")
        
        # 当状态变为 ONLINE 时，显示连接成功消息
        if new_status == NetworkStatus.ONLINE:
            if old_status == NetworkStatus.OFFLINE or not self._internet_success_shown:
                self.logger.info("✅ Network already connected successfully")
                self._internet_success_shown = True
        
        # 当状态变为 OFFLINE 时，重置标志
        if new_status == NetworkStatus.OFFLINE:
            self._internet_success_shown = False

        # 触发回调
        if new_status == NetworkStatus.OFFLINE and self.on_offline_callback:
            try:
                self.on_offline_callback()
            except Exception as e:
                self.logger.error(f"Offline callback failed: {e}")

        elif new_status == NetworkStatus.ONLINE and self.on_online_callback:
            try:
                self.on_online_callback()
            except Exception as e:
                self.logger.error(f"Online callback failed: {e}")

    def _monitor_loop(self):
        """监控循环"""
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
                    
                    # 只在达到离线阈值时才记录，避免频繁输出
                    if self.consecutive_failures == self.offline_threshold:
                        self.logger.warning(
                            f"Network check failed {self.consecutive_failures} times, marking as offline"
                        )
                    elif self.consecutive_failures < self.offline_threshold:
                        # 还未达到离线阈值，使用 DEBUG 级别
                        self.logger.debug(
                            f"Network check failed ({self.consecutive_failures}/{self.offline_threshold})"
                        )

                    # 达到离线阈值
                    if self.consecutive_failures >= self.offline_threshold:
                        if self.current_status != NetworkStatus.OFFLINE:
                            self._handle_status_change(NetworkStatus.OFFLINE)

                    self._update_adaptive_interval(False)

                # 等待下次检测
                time.sleep(self.adaptive_interval)

            except Exception as e:
                self.logger.error(f"Monitor loop exception: {e}")
                time.sleep(self.check_interval)

    def start(self):
        """启动网络监控"""
        if self.is_running:
            self.logger.warning("Network monitoring already running")
            return

        self.is_running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop, daemon=True, name="NetworkWatcher"
        )
        self._monitor_thread.start()

        self.logger.info("Network monitoring started")

    def stop(self):
        """停止网络监控"""
        if not self.is_running:
            self.logger.warning("Network monitoring not running")
            return

        self.is_running = False

        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)

        self.logger.info("Network monitoring stopped")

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

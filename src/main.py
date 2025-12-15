"""
CampusAutoLogin - 校园网智能自动登录系统
主程序入口

整合所有模块，实现完整的自动登录流程
"""

import json
import logging
import logging.handlers
import signal
import sys
import time
from pathlib import Path
from typing import Optional
import colorlog

from portal_detector import PortalDetector
from authenticator import CampusAuthenticator
from network_watcher import NetworkWatcher, NetworkStatus
from security import SecurityManager


class CampusAutoLogin:
    """校园网自动登录主程序"""

    def __init__(self, config_path: str = "config/default.json"):
        """
        初始化主程序

        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.is_running = False

        # 设置日志
        self._setup_logging()
        self.logger = logging.getLogger(__name__)

        # 初始化组件
        self.security_manager: Optional[SecurityManager] = None
        self.portal_detector: Optional[PortalDetector] = None
        self.authenticator: Optional[CampusAuthenticator] = None
        self.network_watcher: Optional[NetworkWatcher] = None

        # 初始化所有组件
        self._initialize_components()

        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _load_config(self) -> dict:
        """加载配置文件"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _setup_logging(self):
        """设置日志系统"""
        log_config = self.config.get("logging", {})
        log_level = log_config.get("level", "INFO")
        log_file = log_config.get("log_file", "logs/campus_login.log")
        console_output = log_config.get("console_output", True)

        # 创建日志目录
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)

        # 配置根日志记录器
        logger = logging.getLogger()
        logger.setLevel(getattr(logging, log_level))

        # 清除现有处理器
        logger.handlers.clear()

        # 文件处理器
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=log_config.get("max_bytes", 10485760),
            backupCount=log_config.get("backup_count", 5),
            encoding="utf-8",
        )
        file_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

        # 控制台处理器（彩色输出）- 只显示 WARNING 及以上级别
        if console_output:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.WARNING)  # 控制台只显示警告和错误
            console_formatter = colorlog.ColoredFormatter(
                "%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%H:%M:%S",
                log_colors={
                    "DEBUG": "cyan",
                    "INFO": "green",
                    "WARNING": "yellow",
                    "ERROR": "red",
                    "CRITICAL": "red,bg_white",
                },
            )
            console_handler.setFormatter(console_formatter)
            logger.addHandler(console_handler)

    def _initialize_components(self):
        """初始化所有组件"""
        self.logger.info("=" * 50)
        self.logger.info("CampusAutoLogin - Smart Campus Network Auto-Login System")
        self.logger.info("=" * 50)

        # 1. 安全管理器
        # self.logger.info("Initializing security manager...")
        key_path = self.config["credentials"]["encryption_key_path"]
        self.security_manager = SecurityManager(key_path)

        # 2. Portal检测器
        # self.logger.info("Initializing Portal detector...")
        campus_config = self.config["campus_network"]
        self.portal_detector = PortalDetector(
            portal_urls=campus_config.get("portal_urls", []),
            portal_base_domains=campus_config.get("portal_base_domains", []),
            detection_url=campus_config["detection_url"],
            timeout=campus_config.get("detection_timeout", 5),
        )

        # 3. 获取凭据
        username = self.config["credentials"]["username"]
        encrypted_password = self.config["credentials"].get("password_encrypted", "")

        if not username or not encrypted_password:
            self.logger.error("Credentials not configured. Please run setup_init.py first")
            print()
            print("Error: Credentials not configured")
            print("Please run: python setup_init.py")
            sys.exit(1)

        # 解密密码
        password = self.security_manager.decrypt_password(encrypted_password)

        # 4. 认证器（稍后在检测到Portal后初始化）
        # self.logger.info("Authenticator will be initialized after Portal detection")

        # 5. 网络监控器
        # self.logger.info("Initializing network monitor...")
        monitor_config = self.config["network_monitor"]
        self.network_watcher = NetworkWatcher(
            check_interval=monitor_config["check_interval"],
            offline_threshold=monitor_config["offline_threshold"],
            on_offline_callback=self._on_network_offline,
            on_online_callback=self._on_network_online,
        )

        # 保存凭据以供后续使用
        self._username = username
        self._password = password

        self.logger.info("All components initialized successfully")

    def _save_config(self):
        """保存配置文件"""
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    def _on_network_offline(self):
        """网络离线回调"""
        self.logger.warning("⚠️ Network offline, attempting reconnection...")
        success = self._perform_login()
        
        if success:
            self.logger.info("="*60)
            self.logger.info("✅ AUTO-RECONNECTION SUCCESSFUL")
            self.logger.info("Network has been restored and login completed successfully")
            self.logger.info("Resuming normal network monitoring...")
            self.logger.info("="*60)

    def _on_network_online(self):
        """网络恢复回调"""
        self.logger.info("✅ Network connection restored")

    def _perform_login(self) -> bool:
        """
        执行登录流程

        Returns:
            是否登录成功
        """
        try:
            # 1. 检测可用的Portal
            self.logger.info("Detecting Portal address...")
            portal_url = self.portal_detector.find_active_portal()

            if not portal_url:
                self.logger.error("No available Portal found, will retry later")
                return False

            # 2. 创建或更新认证器
            if not self.authenticator or self.authenticator.portal_url != portal_url:
                self.logger.info(f"Using Portal: {portal_url}")
                
                # 调试：打印重定向URL
                redirect_url = getattr(self.portal_detector, 'last_redirect_url', None)
                if redirect_url:
                    self.logger.info(f"Redirect URL from 1.2.3.4: {redirect_url}")
                else:
                    self.logger.warning("No redirect URL found")
                
                self.authenticator = CampusAuthenticator(
                    username=self._username,
                    password=self._password,
                    portal_url=portal_url,
                    redirect_url=redirect_url,
                    timeout=self.config["campus_network"].get("login_timeout", 10),
                    session_file=self.config["security"]["session_file"],
                )

            # 3. 执行登录
            retry_config = self.config["network_monitor"]
            success = self.authenticator.login_with_retry(
                max_retries=retry_config["max_retries"],
                base_delay=retry_config["retry_interval"],
            )

            if success:
                self.logger.info("🎉 Login successful!")
            else:
                self.logger.error("❌ Login failed")

            return success

        except Exception as e:
            self.logger.error(f"Login process error: {e}", exc_info=True)
            return False

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop()
        sys.exit(0)

    def start(self):
        """启动自动登录服务"""
        self.logger.info("Starting auto-login service...")
        self.is_running = True

        # 1. 首次登录检查
        self.logger.info("Performing initial login check...")
        self._perform_login()

        # 2. 启动网络监控
        self.network_watcher.start()

        self.logger.info("✨ Auto-login service started, monitoring network status...")
        self.logger.info("Press Ctrl+C to stop service")

        # 主循环
        try:
            while self.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Interrupt signal received")
            self.stop()

    def stop(self):
        """停止自动登录服务"""
        if not self.is_running:
            return

        self.logger.info("Stopping service...")
        self.is_running = False

        if self.network_watcher:
            self.network_watcher.stop()

        # 清理敏感数据
        if hasattr(self, "_password"):
            SecurityManager.secure_delete(self._password)

        self.logger.info("Service stopped")


def main():
    """主函数"""

    try:
        # 创建并启动自动登录服务
        app = CampusAutoLogin()
        app.start()

    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Please ensure config/default.json exists")
        sys.exit(1)

    except Exception as e:
        logging.error(f"Program terminated abnormally: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

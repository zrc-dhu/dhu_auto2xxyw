"""
统一配置管理器
解决60个配置重复问题
功能：
1. 统一配置文件加载
2. 配置项访问和类型转换
3. 默认值处理
4. 配置验证
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional, Union

from .logger_factory import LoggerFactory


class ConfigManager:
    """统一配置管理器"""
    
    # 默认配置值
    DEFAULT_CONFIG = {
        "campus_network": {
            "detection_url": "http://1.2.3.4",
            "detection_timeout": 5,
            "login_timeout": 10,
        },
        "network_monitor": {
            "check_interval": 30,
            "offline_threshold": 5,
            "retry_interval": 10,
            "max_retries": 3,
        },
        "logging": {
            "level": "INFO",
            "log_file": "logs/campus_login.log",
            "max_bytes": 10485760,
            "backup_count": 5,
            "console_output": True,
        },
        "security": {
            "memory_clear_enabled": True,
            "session_persistence": True,
            "session_file": "config/.session",
        },
        "performance": {
            "dns_cache_enabled": True,
            "dns_cache_ttl": 300,
            "connection_pool_size": 5,
        },
    }
    
    def __init__(self, config_file: Union[str, Path]):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = Path(config_file)
        self.config: Dict[str, Any] = {}
        self.logger = LoggerFactory.get_logger(__name__)
        
        # 加载配置
        self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        if not self.config_file.exists():
            self.logger.warning(f"Configuration file not found: {self.config_file}")
            self.logger.debug("Using default configuration")
            self.config = self.DEFAULT_CONFIG.copy()
            return
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
            
            # 合并默认配置和加载的配置
            self.config = self._merge_config(self.DEFAULT_CONFIG, loaded_config)
            self.logger.debug(f"Configuration loaded from {self.config_file}")
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in configuration file: {e}")
            self.logger.debug("Using default configuration")
            self.config = self.DEFAULT_CONFIG.copy()
        except Exception as e:
            self.logger.error(f"Failed to load configuration: {e}")
            self.logger.debug("Using default configuration")
            self.config = self.DEFAULT_CONFIG.copy()
    
    def _merge_config(self, default: Dict, loaded: Dict) -> Dict:
        """
        合并默认配置和加载的配置
        
        Args:
            default: 默认配置
            loaded: 加载的配置
            
        Returns:
            合并后的配置
        """
        merged = default.copy()
        
        for key, value in loaded.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self._merge_config(merged[key], value)
            else:
                merged[key] = value
        
        return merged
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        获取配置项（支持点号分隔的路径）
        
        Args:
            key_path: 配置项路径，如 "campus_network.detection_timeout"
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key_path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            self.logger.debug(f"Configuration key not found: {key_path}, using default: {default}")
            return default
    
    def get_int(self, key_path: str, default: int = 0) -> int:
        """获取整数配置项"""
        value = self.get(key_path, default)
        try:
            return int(value)
        except (ValueError, TypeError):
            self.logger.warning(f"Invalid integer value for {key_path}: {value}, using default: {default}")
            return default
    
    def get_float(self, key_path: str, default: float = 0.0) -> float:
        """获取浮点数配置项"""
        value = self.get(key_path, default)
        try:
            return float(value)
        except (ValueError, TypeError):
            self.logger.warning(f"Invalid float value for {key_path}: {value}, using default: {default}")
            return default
    
    def get_bool(self, key_path: str, default: bool = False) -> bool:
        """获取布尔配置项"""
        value = self.get(key_path, default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ('true', 'yes', '1', 'on')
        return bool(value)
    
    def get_str(self, key_path: str, default: str = "") -> str:
        """获取字符串配置项"""
        value = self.get(key_path, default)
        return str(value) if value is not None else default
    
    def get_list(self, key_path: str, default: list = None) -> list:
        """获取列表配置项"""
        if default is None:
            default = []
        value = self.get(key_path, default)
        return value if isinstance(value, list) else default
    
    def get_dict(self, key_path: str, default: dict = None) -> dict:
        """获取字典配置项"""
        if default is None:
            default = {}
        value = self.get(key_path, default)
        return value if isinstance(value, dict) else default
    
    # 常用配置项的快捷访问方法
    
    def get_timeout(self, module_name: str = "default") -> int:
        """
        获取超时配置
        
        Args:
            module_name: 模块名称（如 detection, login, monitor）
            
        Returns:
            超时时间（秒）
        """
        timeout_map = {
            "detection": "campus_network.detection_timeout",
            "login": "campus_network.login_timeout",
            "monitor": "network_monitor.check_interval",
        }
        
        key_path = timeout_map.get(module_name, "campus_network.detection_timeout")
        return self.get_int(key_path, 5)
    
    def get_retry_config(self) -> Dict[str, int]:
        """获取重试配置"""
        return {
            "max_retries": self.get_int("network_monitor.max_retries", 3),
            "retry_interval": self.get_int("network_monitor.retry_interval", 10),
            "offline_threshold": self.get_int("network_monitor.offline_threshold", 5),
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return {
            "level": self.get_str("logging.level", "INFO"),
            "log_file": self.get_str("logging.log_file", "logs/campus_login.log"),
            "max_bytes": self.get_int("logging.max_bytes", 10485760),
            "backup_count": self.get_int("logging.backup_count", 5),
            "console_output": self.get_bool("logging.console_output", True),
        }
    
    def get_security_config(self) -> Dict[str, Any]:
        """获取安全配置"""
        return {
            "memory_clear_enabled": self.get_bool("security.memory_clear_enabled", True),
            "session_persistence": self.get_bool("security.session_persistence", True),
            "session_file": self.get_str("security.session_file", "config/.session"),
        }
    
    def get_credentials(self) -> Dict[str, str]:
        """获取认证凭据"""
        return {
            "username": self.get_str("credentials.username", ""),
            "password_encrypted": self.get_str("credentials.password_encrypted", ""),
            "encryption_key_path": self.get_str("credentials.encryption_key_path", "config/.key"),
        }
    
    def get_portal_config(self) -> Dict[str, Any]:
        """获取Portal配置"""
        return {
            "portal_urls": self.get_list("campus_network.portal_urls", []),
            "portal_base_domains": self.get_list("campus_network.portal_base_domains", []),
            "detection_url": self.get_str("campus_network.detection_url", "http://1.2.3.4"),
            "detection_timeout": self.get_int("campus_network.detection_timeout", 5),
            "login_timeout": self.get_int("campus_network.login_timeout", 10),
        }
    
    def save_config(self):
        """保存配置到文件"""
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            self.logger.debug(f"Configuration saved to {self.config_file}")
        except Exception as e:
            self.logger.error(f"Failed to save configuration: {e}")
    
    def reload_config(self):
        """重新加载配置"""
        self._load_config()
        self.logger.debug("Configuration reloaded")

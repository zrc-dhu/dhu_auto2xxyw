"""
统一日志工厂
解决6个日志重复问题
功能：
1. 统一日志配置
2. 日志级别分级输出（控制台WARN+，文件DEBUG+）
3. 自动创建日志目录
4. 日志格式标准化
5. 彩色日志输出
6. 日志去重（避免重复输出）
"""

import logging
import sys
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional

# Windows 颜色支持
if sys.platform == 'win32':
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass  # 忽略错误，继续运行


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器"""
    
    # ANSI 颜色代码
    COLORS = {
        'DEBUG': '\033[36m',      # 青色
        'INFO': '\033[32m',       # 绿色（默认）
        'INFO_SUCCESS': '\033[92m',  # 亮绿色（成功）
        'INFO_NETWORK': '\033[94m',  # 亮蓝色（网络相关）
        'INFO_AUTH': '\033[95m',     # 紫色（认证相关）
        'WARNING': '\033[33m',    # 黄色
        'ERROR': '\033[31m',      # 红色
        'CRITICAL': '\033[41m',   # 红色背景
        'RESET': '\033[0m'        # 重置
    }
    
    def __init__(self, fmt=None, datefmt=None, use_colors=True):
        super().__init__(fmt, datefmt)
        self.use_colors = use_colors
    
    def format(self, record):
        # 检查是否支持颜色输出
        supports_color = (
            self.use_colors and 
            (sys.stdout.isatty() or os.getenv('TERM') or sys.platform == 'win32')
        )
        
        if supports_color:
            # 根据消息内容选择颜色
            levelname = record.levelname
            color = self.COLORS.get(levelname, self.COLORS['RESET'])
            
            # 特殊处理不同类型的 INFO 消息
            if levelname == 'INFO':
                msg = record.getMessage().lower()
                if '✅' in record.getMessage() or 'success' in msg or 'online' in msg:
                    color = self.COLORS['INFO_SUCCESS']
                elif 'network' in msg or 'monitoring' in msg or 'check' in msg:
                    color = self.COLORS['INFO_NETWORK']
                elif 'login' in msg or 'auth' in msg or 'portal' in msg:
                    color = self.COLORS['INFO_AUTH']
            
            # 格式化日志
            formatted = super().format(record)
            return f"{color}{formatted}{self.COLORS['RESET']}"
        else:
            return super().format(record)


class DedupHandler(logging.Handler):
    """去重日志处理器 - 避免连续重复的日志"""
    
    def __init__(self, target_handler):
        super().__init__()
        self.target_handler = target_handler
        self.last_record = None
        self.repeat_count = 0
    
    def emit(self, record):
        # 生成记录的唯一标识（levelname + message）
        current_key = f"{record.levelname}:{record.getMessage()}"
        
        if self.last_record == current_key:
            # 重复消息，增加计数但不输出
            self.repeat_count += 1
            return
        else:
            # 如果之前有重复，先输出重复次数
            if self.repeat_count > 0:
                summary_record = logging.LogRecord(
                    record.name, record.levelno, record.pathname,
                    record.lineno, f"(Last message repeated {self.repeat_count} times)",
                    (), None
                )
                self.target_handler.emit(summary_record)
                self.repeat_count = 0
            
            # 输出新消息
            self.last_record = current_key
            self.target_handler.emit(record)
    
    def setLevel(self, level):
        super().setLevel(level)
        self.target_handler.setLevel(level)
    
    def setFormatter(self, fmt):
        super().setFormatter(fmt)
        self.target_handler.setFormatter(fmt)


class LoggerFactory:
    """统一日志工厂"""
    
    # 日志格式
    CONSOLE_FORMAT = "%(levelname)s: %(message)s"
    FILE_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # 已配置的logger缓存
    _configured_loggers = set()
    _root_configured = False
    
    @classmethod
    def get_logger(
        cls,
        name: str,
        log_file: Optional[str] = None,
        level: str = "INFO",
        max_bytes: int = 10485760,
        backup_count: int = 5,
        console_output: bool = True,
    ) -> logging.Logger:
        """
        获取配置好的logger
        
        Args:
            name: logger名称（通常使用__name__）
            log_file: 日志文件路径（如果为None且根logger已配置，则使用根logger）
            level: 日志级别
            max_bytes: 日志文件最大字节数
            backup_count: 日志备份数量
            console_output: 是否输出到控制台
            
        Returns:
            配置好的logger实例
        """
        logger = logging.getLogger(name)
        
        # 如果已经配置过，直接返回
        if name in cls._configured_loggers:
            return logger
        
        # 如果根logger已配置且没有指定log_file，使用根logger的配置
        if cls._root_configured and log_file is None:
            logger.setLevel(logging.DEBUG)
            logger.propagate = True  # 传播到根logger
            cls._configured_loggers.add(name)
            return logger
        
        # 设置日志级别
        logger.setLevel(logging.DEBUG)  # logger本身设置为DEBUG，handler控制实际输出
        
        # 防止日志重复（有独立handler时）
        logger.propagate = False
        
        # 清除已有的handlers（避免重复配置）
        logger.handlers.clear()
        
        # 添加控制台handler（只显示WARN及以上级别，带颜色和去重）
        if console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)  # 控制台显示 INFO 及以上级别
            console_formatter = ColoredFormatter(cls.CONSOLE_FORMAT, use_colors=True)
            console_handler.setFormatter(console_formatter)
            
            # 包装去重处理器
            dedup_handler = DedupHandler(console_handler)
            dedup_handler.setLevel(logging.INFO)
            logger.addHandler(dedup_handler)
        
        # 添加文件handler（保存完整的DEBUG级别日志）
        if log_file:
            try:
                log_path = Path(log_file)
                log_path.parent.mkdir(parents=True, exist_ok=True)
                
                file_handler = RotatingFileHandler(
                    log_file,
                    maxBytes=max_bytes,
                    backupCount=backup_count,
                    encoding='utf-8',
                )
                file_handler.setLevel(logging.DEBUG)  # 文件保存完整日志
                file_formatter = logging.Formatter(cls.FILE_FORMAT)
                file_handler.setFormatter(file_formatter)
                logger.addHandler(file_handler)
                
            except Exception as e:
                # 如果文件handler创建失败，至少保证控制台输出
                logger.error(f"Failed to create file handler: {e}")
        
        # 标记为已配置
        cls._configured_loggers.add(name)
        
        return logger
    
    @classmethod
    def setup_root_logger(
        cls,
        log_file: str = "logs/campus_login.log",
        level: str = "INFO",
        max_bytes: int = 10485760,
        backup_count: int = 5,
        console_output: bool = True,
    ):
        """
        配置根logger（全局配置）
        
        Args:
            log_file: 日志文件路径
            level: 日志级别
            max_bytes: 日志文件最大字节数
            backup_count: 日志备份数量
            console_output: 是否输出到控制台
        """
        if cls._root_configured:
            return
        
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        
        # 清除已有的handlers
        root_logger.handlers.clear()
        
        # 禁用第三方库的冗长日志
        logging.getLogger('urllib3').setLevel(logging.ERROR)
        logging.getLogger('urllib3.connectionpool').setLevel(logging.ERROR)
        logging.getLogger('requests').setLevel(logging.WARNING)
        
        # 添加控制台handler
        if console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)  # 控制台显示 INFO 及以上级别
            console_formatter = ColoredFormatter(cls.CONSOLE_FORMAT, use_colors=True)
            console_handler.setFormatter(console_formatter)
            
            # 包装去重处理器
            dedup_handler = DedupHandler(console_handler)
            dedup_handler.setLevel(logging.INFO)
            root_logger.addHandler(dedup_handler)
        
        # 添加文件handler
        if log_file:
            try:
                log_path = Path(log_file)
                log_path.parent.mkdir(parents=True, exist_ok=True)
                
                file_handler = RotatingFileHandler(
                    log_file,
                    maxBytes=max_bytes,
                    backupCount=backup_count,
                    encoding='utf-8',
                )
                file_handler.setLevel(logging.DEBUG)
                file_formatter = logging.Formatter(cls.FILE_FORMAT)
                file_handler.setFormatter(file_formatter)
                root_logger.addHandler(file_handler)
                
            except Exception as e:
                root_logger.error(f"Failed to create file handler: {e}")
        
        cls._root_configured = True
    
    @classmethod
    def configure_from_config(cls, config_dict: dict):
        """
        从配置字典配置根logger
        
        Args:
            config_dict: 配置字典，包含logging配置
        """
        cls.setup_root_logger(
            log_file=config_dict.get("log_file", "logs/campus_login.log"),
            level=config_dict.get("level", "INFO"),
            max_bytes=config_dict.get("max_bytes", 10485760),
            backup_count=config_dict.get("backup_count", 5),
            console_output=config_dict.get("console_output", True),
        )
    
    @classmethod
    def reset(cls):
        """重置logger配置（主要用于测试）"""
        cls._configured_loggers.clear()
        cls._root_configured = False
        logging.getLogger().handlers.clear()

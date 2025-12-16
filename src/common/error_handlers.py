"""
统一错误处理装饰器
解决57个错误处理重复问题
功能：
1. 网络错误统一处理
2. 配置错误统一处理
3. 错误日志标准化
4. 重试机制
"""

import functools
import logging
import time
from typing import Callable, Optional, Any
import requests


def handle_network_errors(
    max_retries: int = 3,
    base_delay: float = 1.0,
    exponential_backoff: bool = True,
    log_errors: bool = True,
    default_return: Any = None,
):
    """
    网络错误处理装饰器
    
    Args:
        max_retries: 最大重试次数
        base_delay: 基础延迟时间（秒）
        exponential_backoff: 是否使用指数退避
        log_errors: 是否记录错误日志
        default_return: 失败时的默认返回值
        
    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = logging.getLogger(func.__module__)
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                    
                except requests.exceptions.Timeout as e:
                    if log_errors:
                        logger.warning(
                            f"{func.__name__} timeout (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                    
                except requests.exceptions.ConnectionError as e:
                    if log_errors:
                        logger.warning(
                            f"{func.__name__} connection error (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                    
                except requests.exceptions.HTTPError as e:
                    if log_errors:
                        logger.error(
                            f"{func.__name__} HTTP error (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                    # HTTP错误通常不需要重试
                    if e.response and e.response.status_code >= 400:
                        break
                    
                except requests.exceptions.RequestException as e:
                    if log_errors:
                        logger.error(
                            f"{func.__name__} request error (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                
                except Exception as e:
                    if log_errors:
                        logger.error(
                            f"{func.__name__} unexpected error (attempt {attempt + 1}/{max_retries}): {e}",
                            exc_info=True
                        )
                    # 非网络错误不重试
                    break
                
                # 计算重试延迟
                if attempt < max_retries - 1:
                    if exponential_backoff:
                        delay = base_delay * (2 ** attempt)
                    else:
                        delay = base_delay
                    
                    logger.debug(f"Retrying {func.__name__} in {delay:.1f}s...")
                    time.sleep(delay)
            
            # 所有重试都失败
            if log_errors:
                logger.error(f"{func.__name__} failed after {max_retries} attempts")
            
            return default_return
        
        return wrapper
    return decorator


def handle_config_errors(
    log_errors: bool = True,
    raise_on_error: bool = False,
    default_return: Any = None,
):
    """
    配置错误处理装饰器
    
    Args:
        log_errors: 是否记录错误日志
        raise_on_error: 是否在错误时抛出异常
        default_return: 失败时的默认返回值
        
    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = logging.getLogger(func.__module__)
            
            try:
                return func(*args, **kwargs)
                
            except (KeyError, ValueError, TypeError) as e:
                if log_errors:
                    logger.error(f"{func.__name__} configuration error: {e}")
                
                if raise_on_error:
                    raise
                
                return default_return
                
            except Exception as e:
                if log_errors:
                    logger.error(
                        f"{func.__name__} unexpected error: {e}",
                        exc_info=True
                    )
                
                if raise_on_error:
                    raise
                
                return default_return
        
        return wrapper
    return decorator


def handle_io_errors(
    log_errors: bool = True,
    raise_on_error: bool = False,
    default_return: Any = None,
):
    """
    IO错误处理装饰器
    
    Args:
        log_errors: 是否记录错误日志
        raise_on_error: 是否在错误时抛出异常
        default_return: 失败时的默认返回值
        
    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = logging.getLogger(func.__module__)
            
            try:
                return func(*args, **kwargs)
                
            except (IOError, OSError) as e:
                if log_errors:
                    logger.error(f"{func.__name__} IO error: {e}")
                
                if raise_on_error:
                    raise
                
                return default_return
                
            except Exception as e:
                if log_errors:
                    logger.error(
                        f"{func.__name__} unexpected error: {e}",
                        exc_info=True
                    )
                
                if raise_on_error:
                    raise
                
                return default_return
        
        return wrapper
    return decorator


def retry_on_failure(
    max_retries: int = 3,
    base_delay: float = 1.0,
    exponential_backoff: bool = True,
    exceptions: tuple = (Exception,),
):
    """
    通用重试装饰器
    
    Args:
        max_retries: 最大重试次数
        base_delay: 基础延迟时间（秒）
        exponential_backoff: 是否使用指数退避
        exceptions: 需要重试的异常类型
        
    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = logging.getLogger(func.__module__)
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                    
                except exceptions as e:
                    logger.debug(
                        f"{func.__name__} failed (attempt {attempt + 1}/{max_retries}): {e}"
                    )
                    
                    if attempt < max_retries - 1:
                        if exponential_backoff:
                            delay = base_delay * (2 ** attempt)
                        else:
                            delay = base_delay
                        
                        logger.debug(f"Retrying in {delay:.1f}s...")
                        time.sleep(delay)
                    else:
                        logger.error(f"{func.__name__} failed after {max_retries} attempts")
                        raise
            
        return wrapper
    return decorator


class ErrorContext:
    """错误上下文管理器"""
    
    def __init__(
        self,
        error_msg: str,
        logger: Optional[logging.Logger] = None,
        raise_on_error: bool = False,
        default_return: Any = None,
    ):
        """
        初始化错误上下文
        
        Args:
            error_msg: 错误消息前缀
            logger: 日志记录器
            raise_on_error: 是否在错误时抛出异常
            default_return: 失败时的默认返回值
        """
        self.error_msg = error_msg
        self.logger = logger or logging.getLogger(__name__)
        self.raise_on_error = raise_on_error
        self.default_return = default_return
        self.exception = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.exception = exc_val
            self.logger.error(f"{self.error_msg}: {exc_val}")
            
            if self.raise_on_error:
                return False  # 重新抛出异常
            else:
                return True  # 抑制异常
        
        return False

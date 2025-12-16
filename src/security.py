"""
安全凭据管理模块
功能：
1. Fernet对称加密凭据存储
2. 内存安全清理机制
3. 密钥生成和管理
"""

import os
import gc
from typing import Optional
from cryptography.fernet import Fernet
from pathlib import Path

from common.logger_factory import LoggerFactory


class SecurityManager:
    """安全管理器 - 负责凭据加密和密钥管理"""

    def __init__(self, key_path: str = "config/.key"):
        """
        初始化安全管理器

        Args:
            key_path: 加密密钥文件路径
        """
        self.key_path = Path(key_path)
        self.logger = LoggerFactory.get_logger(__name__)
        self._cipher: Optional[Fernet] = None
        self._ensure_key_exists()

    def _ensure_key_exists(self):
        """确保加密密钥存在，不存在则生成新密钥"""
        if not self.key_path.exists():
            self.logger.info("生成新的加密密钥...")
            self.key_path.parent.mkdir(parents=True, exist_ok=True)

            # 生成密钥
            key = Fernet.generate_key()

            # 保存密钥并设置安全权限
            self.key_path.write_bytes(key)

            # Windows平台设置文件只读属性
            if os.name == "nt":
                try:
                    os.chmod(self.key_path, 0o400)
                except Exception as e:
                    self.logger.warning(f"无法设置密钥文件权限: {e}")

            self.logger.info(f"密钥已保存到: {self.key_path}")
        else:
            self.logger.debug("使用现有加密密钥")

    def _get_cipher(self) -> Fernet:
        """获取Fernet密码器实例"""
        if self._cipher is None:
            key = self.key_path.read_bytes()
            self._cipher = Fernet(key)
        return self._cipher

    def encrypt_password(self, password: str) -> str:
        """
        加密密码

        Args:
            password: 明文密码

        Returns:
            加密后的密码(Base64字符串)
        """
        try:
            cipher = self._get_cipher()
            encrypted = cipher.encrypt(password.encode())
            return encrypted.decode()
        except Exception as e:
            self.logger.error(f"密码加密失败: {e}")
            raise

    def decrypt_password(self, encrypted_password: str) -> str:
        """
        解密密码

        Args:
            encrypted_password: 加密的密码

        Returns:
            明文密码
        """
        try:
            cipher = self._get_cipher()
            decrypted = cipher.decrypt(encrypted_password.encode())
            return decrypted.decode()
        except Exception as e:
            self.logger.error(f"密码解密失败: {e}")
            raise

    @staticmethod
    def secure_delete(data: str) -> None:
        """
        安全删除内存中的敏感数据

        Args:
            data: 要删除的字符串数据
        """
        # Python字符串是不可变的，无法直接覆盖
        # 这里通过删除引用并强制垃圾回收来尽量清理
        del data
        gc.collect()

    def rotate_key(self, new_key_path: Optional[str] = None) -> bool:
        """
        轮换加密密钥

        Args:
            new_key_path: 新密钥路径，None则使用默认路径

        Returns:
            是否成功
        """
        try:
            # 生成新密钥
            new_key = Fernet.generate_key()

            # 备份旧密钥
            if self.key_path.exists():
                backup_path = self.key_path.with_suffix(".key.bak")
                self.key_path.rename(backup_path)
                self.logger.info(f"旧密钥已备份到: {backup_path}")

            # 保存新密钥
            target_path = Path(new_key_path) if new_key_path else self.key_path
            target_path.write_bytes(new_key)

            # 更新密码器
            self._cipher = None

            self.logger.info("密钥轮换成功")
            return True

        except Exception as e:
            self.logger.error(f"密钥轮换失败: {e}")
            return False

    def validate_key(self) -> bool:
        """
        验证密钥有效性

        Returns:
            密钥是否有效
        """
        try:
            cipher = self._get_cipher()
            # 尝试加密解密测试数据
            test_data = "test"
            encrypted = cipher.encrypt(test_data.encode())
            decrypted = cipher.decrypt(encrypted).decode()
            return test_data == decrypted
        except Exception as e:
            self.logger.error(f"密钥验证失败: {e}")
            return False

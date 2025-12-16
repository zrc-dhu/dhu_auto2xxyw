"""
DHU校园网自动登录 - 统一启动器
集成初始化和主程序，可独立打包成exe，无需Python环境
"""

import json
import sys
import os
from pathlib import Path
from getpass import getpass

# 添加src目录到路径
if getattr(sys, 'frozen', False):
    # 如果是打包后的exe
    application_path = Path(sys.executable).parent
    # exe 模式下，所有模块都已经打包在一起，不需要额外添加路径
else:
    # 如果是Python脚本运行（launcher.py在根目录）
    application_path = Path(__file__).parent
    # 添加src目录到Python路径
    sys.path.insert(0, str(application_path / "src"))

os.chdir(application_path)

from security import SecurityManager
from main import CampusAutoLogin


def get_config_path():
    """获取配置文件路径"""
    return application_path / "config" / "default.json"


def create_default_config():
    """创建默认配置文件"""
    default_config = {
        "credentials": {
            "username": "",
            "password_encrypted": "",
            "encryption_key_path": "config/.key"
        },
        "campus_network": {
            "portal_urls": [],
            "portal_base_domains": [
                "portal.dhu.edu.cn",
                "portal1.dhu.edu.cn",
                "portal2.dhu.edu.cn"
            ],
            "detection_url": "http://1.2.3.4",
            "detection_timeout": 5,
            "login_timeout": 10
        },
        "network_monitor": {
            "check_interval": 5,
            "offline_threshold": 3,
            "max_retries": 3,
            "retry_interval": 10
        },
        "security": {
            "session_file": "config/.session"
        },
        "logging": {
            "level": "INFO",
            "log_file": "logs/campus_login.log",
            "console_output": True,
            "max_bytes": 10485760,
            "backup_count": 5
        }
    }
    
    config_file = get_config_path()
    config_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(default_config, f, indent=2, ensure_ascii=False)
    
    return default_config


def check_initialized():
    """检查是否已初始化"""
    # 优先检查user_config.json
    user_config = application_path / "config" / "user_config.json"
    if user_config.exists():
        try:
            with open(user_config, "r", encoding="utf-8") as f:
                config = json.load(f)
            username = config.get("credentials", {}).get("username", "")
            password_encrypted = config.get("credentials", {}).get("password_encrypted", "")
            # 排除占位符
            if username and password_encrypted and username != "your_username" and password_encrypted != "encrypted_password_here":
                return True
        except:
            pass
    
    # 再检查default.json
    config_file = get_config_path()
    if not config_file.exists():
        return False
    
    try:
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        username = config.get("credentials", {}).get("username", "")
        password_encrypted = config.get("credentials", {}).get("password_encrypted", "")
        
        # 排除占位符,default.json 不应该包含真实凭据
        if username and password_encrypted and username != "your_username" and password_encrypted != "encrypted_password_here":
            return True
        return False
    except:
        return False


def run_initialization():
    """运行初始化向导"""
    print("=" * 60)
    print("DHU Campus Network Auto-Login - Initialization Wizard")
    print("=" * 60)
    print()
    print("First time setup detected. Please configure your credentials.")
    print()
    
    config_file = get_config_path()
    
    # 如果配置文件不存在，自动创建默认配置
    if not config_file.exists():
        print("Creating default configuration...")
        config = create_default_config()
        print(f"Default config created at: {config_file}")
        print()
    else:
        # 加载配置
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
    
    # 获取账号密码
    print("Please enter your campus network credentials:")
    print()
    
    while True:
        username = input("Username (Student ID): ").strip()
        if username:
            break
        print("Error: Username cannot be empty!")
    
    while True:
        password = getpass("Password: ").strip()
        if password:
            # 二次确认密码
            password_confirm = getpass("Confirm Password: ").strip()
            if password == password_confirm:
                break
            else:
                print("Error: Passwords do not match! Please try again.")
        else:
            print("Error: Password cannot be empty!")
    
    # 加密密码
    print()
    print("Encrypting credentials...")
    
    key_path = config["credentials"]["encryption_key_path"]
    security_manager = SecurityManager(key_path)
    encrypted_password = security_manager.encrypt_password(password)
    
    # 更新配置
    config["credentials"]["username"] = username
    config["credentials"]["password_encrypted"] = encrypted_password
    
    # 保存配置（创建user_config.json）
    user_config_file = application_path / "config" / "user_config.json"
    user_config_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(user_config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print()
    print("=" * 60)
    print("✅ Initialization completed successfully!")
    print("=" * 60)
    print()
    print(f"Username: {username}")
    print(f"Config saved to: {user_config_file}")
    print()
    print("Starting auto-login service...")
    print("=" * 60)
    print()


def run_main_service():
    """运行主服务"""
    try:
        # 检查是否使用user_config.json
        user_config = application_path / "config" / "user_config.json"
        if user_config.exists():
            config_path = str(user_config)
        else:
            config_path = str(get_config_path())
        
        # 启动主程序
        app = CampusAutoLogin(config_path=config_path)
        app.start()
        
    except KeyboardInterrupt:
        print()
        print("Service stopped by user (Ctrl+C)")
        print()
    except Exception as e:
        print()
        print("=" * 60)
        print("ERROR: Service terminated abnormally")
        print("=" * 60)
        print(f"Error details: {e}")
        print()
        import traceback
        traceback.print_exc()
        print()
        input("Press Enter to exit...")
        sys.exit(1)


def main():
    """主入口"""
    try:
        # 显示欢迎信息
        print()
        print("=" * 60)
        print("       DHU Campus Network Auto-Login System")
        print("       东华大学校园网自动登录系统 v2.0")
        print("=" * 60)
        print()
        
        # 检查是否已初始化
        if not check_initialized():
            # 首次运行，执行初始化
            run_initialization()
        else:
            # 已初始化，直接启动
            print("Configuration found. Starting service...")
            print()
        
        # 运行主服务
        run_main_service()
        
    except Exception as e:
        print()
        print("=" * 60)
        print("CRITICAL ERROR")
        print("=" * 60)
        print(f"Error: {e}")
        print()
        import traceback
        traceback.print_exc()
        print()
        input("Press Enter to exit...")
        sys.exit(1)


if __name__ == "__main__":
    main()

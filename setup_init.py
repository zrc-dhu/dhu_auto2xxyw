"""
Initialization Script
Quick setup wizard for CampusAutoLogin system
"""

import json
import sys
import subprocess
from pathlib import Path

# Import SecurityManager for password encryption
sys.path.insert(0, str(Path(__file__).parent / "src"))
from security import SecurityManager


def init_setup():
    """Initialization setup wizard"""
    print("=" * 50)
    print("CampusAutoLogin - Initialization Wizard")
    print("=" * 50)
    print()

    # Check config file
    config_file = Path("config/default.json")
    if not config_file.exists():
        print("Error: Config file not found")
        sys.exit(1)

    # Load config
    with open(config_file, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Get username and password together
    print("Please enter campus network credentials:")
    print()
    username = input("Username: ").strip()
    password = input("Password: ").strip()

    if not username:
        print("Error: Username cannot be empty")
        sys.exit(1)
    
    if not password:
        print("Error: Password cannot be empty")
        sys.exit(1)

    # Initialize security manager and encrypt password
    print()
    print("Encrypting password...")
    key_path = config["credentials"]["encryption_key_path"]
    security_manager = SecurityManager(key_path)
    encrypted_password = security_manager.encrypt_password(password)

    # Update config
    config["credentials"]["username"] = username
    config["credentials"]["password_encrypted"] = encrypted_password

    # Save config
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print()
    print("✅ Initialization completed!")
    print()
    print("Starting CampusAutoLogin...")
    print("=" * 50)
    print()

    # Auto-start main.py
    try:
        subprocess.run([sys.executable, "src/main.py"], check=True)
    except KeyboardInterrupt:
        print()
        print("Service stopped by user")
    except Exception as e:
        print(f"Error starting service: {e}")
        sys.exit(1)


if __name__ == "__main__":
    init_setup()

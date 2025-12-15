"""
打包脚本 - 使用PyInstaller将程序打包成exe
"""
import PyInstaller.__main__
import shutil
import os
import time
from pathlib import Path

def build():
    """执行打包"""
    
    # 清理之前的构建
    print("Cleaning previous builds...")
    for path in ['build', 'dist']:
        if Path(path).exists():
            try:
                shutil.rmtree(path)
            except PermissionError:
                print(f"Warning: Cannot delete {path}, it may be in use.")
                print("Please close any running DHU_AutoLogin.exe and try again.")
                input("Press Enter to continue or Ctrl+C to exit...")
                time.sleep(1)
                try:
                    shutil.rmtree(path)
                except:
                    print(f"Error: Still cannot delete {path}. Exiting...")
                    return
    
    print("Building executable...")
    
    # PyInstaller参数
    PyInstaller.__main__.run([
        'src/launcher.py',                  # 统一启动器入口（集成初始化+主程序）
        '--name=DHU_AutoLogin',             # 可执行文件名称
        '--onefile',                        # 打包成单个文件
        '--console',                        # 显示控制台窗口（方便查看日志）
        '--icon=NONE',                      # 图标（可选）
        
        # 不再打包config文件，程序会自动创建
        # '--add-data=config/default.json;config',
        
        # 隐藏导入（确保所有模块都被打包）
        '--hidden-import=requests',
        '--hidden-import=cryptography',
        '--hidden-import=colorlog',
        '--hidden-import=watchdog',
        '--hidden-import=getpass',
        
        # 排除不需要的模块（减小体积）
        '--exclude-module=tkinter',
        '--exclude-module=matplotlib',
        '--exclude-module=PIL',
        
        # 清理
        '--clean',
        
        # 工作目录
        '--workpath=build',
        '--distpath=dist',
        '--specpath=build',
    ])
    
    print("\n" + "="*60)
    print("Build completed!")
    print("="*60)
    print(f"Executable location: {Path('dist/DHU_AutoLogin.exe').absolute()}")
    print("\nUsage:")
    print("1. First run: dist\\DHU_AutoLogin.exe")
    print("   → Auto-create default config")
    print("   → Run initialization wizard")
    print("   → Start service")
    print()
    print("2. Subsequent runs: dist\\DHU_AutoLogin.exe")
    print("   → Auto-start service")
    print("\nFeatures:")
    print("✅ No Python environment required")
    print("✅ Auto-create configuration on first run")
    print("✅ Auto initialization wizard")
    print("✅ Standalone exe file (~15MB)")
    print("="*60)

if __name__ == '__main__':
    build()

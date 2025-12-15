# DHU校园网自动登录系统 - 使用说明

## 📦 独立exe版本（推荐）

### 🚀 首次使用（一步到位）

1. **直接运行exe文件**
   ```bash
   dist\DHU_AutoLogin.exe
   ```

2. **首次运行会自动进入初始化向导**
   - 输入用户名（学号）
   - 输入密码（两次确认）
   - 自动加密保存
   - 自动启动服务

3. **后续运行**
   ```bash
   dist\DHU_AutoLogin.exe
   ```
   直接启动，无需重新配置

### ✨ 特性

✅ **零依赖** - 无需安装Python环境  
✅ **自动初始化** - 首次运行自动配置  
✅ **单文件** - 仅一个exe文件，约15MB  
✅ **便携式** - 可直接拷贝到其他电脑使用  

### 3. 开机自启动（可选）

1. 按 `Win+R` 打开运行窗口
2. 输入 `shell:startup` 并回车
3. 在打开的文件夹中创建快捷方式，指向：
   ```
   D:\Workflow\AutoScripts\08CustomScript\auto2xyw\dist\DHU_AutoLogin.exe
   ```

## 🔧 开发者模式（需要Python环境）

### 运行Python脚本

**方式1：使用launcher（推荐）**
```bash
python src\launcher.py
```

**方式2：使用main.py**
```bash
# 先运行初始化
python setup_init.py
# 再运行主程序
python src\main.py
```

## 🔧 核心功能

✅ **自动登录** - POST /post.php 完全按照浏览器行为  
✅ **智能检测** - 已在线时跳过登录，避免重复  
✅ **动态Portal** - 支持 portal0/1/2.dhu.edu.cn 自动切换  
✅ **断网重连** - 5秒检测离线，30秒内自动重连  
✅ **7×24运行** - 低资源占用，持续监控网络状态  

## 📊 运行日志说明

### 正常登录流程

```
INFO - Detecting Portal address...
INFO - Using Portal: https://portal1.dhu.edu.cn/.../Login.html
INFO - Logging in: 1252055@https://portal1.dhu.edu.cn/post.php
INFO - Login success: redirected to switch.php?p=status
INFO - Login successful!
```

### 已在线情况

```
INFO - Login success: user already online
```

### 状态检测

```
INFO - Network status: online
INFO - Portal status: ONLINE (user already online)
```

## 🛠️ 配置文件

### config/user_config.json
```json
{
  "credentials": {
    "username": "1252055",
    "password_encrypted": "gAAAAA...",
    "encryption_key_path": "config/.key"
  },
  "campus_network": {
    "portal_urls": [],
    "portal_base_domains": [
      "portal0.dhu.edu.cn",
      "portal1.dhu.edu.cn",
      "portal2.dhu.edu.cn"
    ],
    "detection_url": "http://1.2.3.4"
  }
}
```

## 🔒 安全说明

- ✅ 密码使用 AES-256 加密存储
- ✅ 密钥与配置文件分离
- ✅ Session会话持久化，减少登录次数
- ✅ 不记录明文密码到日志

## ❓ 常见问题

### Q1: 提示"Login failed after 3 attempts"
**A:** 检查：
1. 是否在校园网环境内
2. 账号密码是否正确（重新运行 setup_init.py）
3. 查看日志中的具体错误信息

### Q2: 日志显示"用户已在线"但仍然重试
**A:** 这个问题已在最新版本修复，302跳转到"用户已在线"现在会正确识别为成功。

### Q3: Query.html 返回 404
**A:** 这个问题已修复，现在会自动从重定向链中获取正确的Login.html路径。

### Q4: 如何查看详细日志？
**A:** 日志文件保存在：`logs/campus_login.log`

### Q5: 如何更新密码？
**A:** 重新运行 `python setup_init.py` 即可。

## 📝 版本更新记录

### v2.0 (2024-12-15)
- ✅ 修复：正确识别"用户已在线"状态
- ✅ 修复：Query.html路径404问题
- ✅ 修复：从switch_hmsj.php正确跳转到Login.html
- ✅ 优化：登录成功后不再依赖状态查询确认
- ✅ 新增：exe打包支持

### v1.0
- 初始版本

## 📞 技术支持

如遇问题，请检查：
1. `logs/campus_login.log` - 运行日志
2. `config/user_config.json` - 配置文件
3. 是否在校园网环境内

---

**开发语言**: Python 3.10+  
**核心依赖**: requests, cryptography, watchdog, colorlog  
**系统要求**: Windows 10/11

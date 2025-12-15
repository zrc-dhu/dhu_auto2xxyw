# DHU校园网自动登录系统 v2.0

> 东华大学校园网7×24小时智能自动登录工具

## 🚀 快速开始

### 第一步：下载exe文件
直接使用打包好的可执行文件：`dist/DHU_AutoLogin.exe`

### 第二步：运行程序
```bash
# 双击或命令行运行
dist\DHU_AutoLogin.exe
```

### 第三步：首次配置（自动触发）
程序会自动检测是否首次运行，引导你完成配置：
1. 输入用户名（学号）
2. 输入密码（隐藏输入）
3. 确认密码
4. 自动加密保存
5. 自动启动服务

### 第四步：享受自动登录
- ✅ 自动检测网络状态
- ✅ 断网5秒内检测
- ✅ 30秒内自动重连
- ✅ 7×24小时运行

## ✨ 核心特性

### 🔐 安全可靠
- AES-256加密存储密码
- 密钥与配置文件分离
- Session会话持久化
- 不记录明文密码

### 🌐 智能检测
- 动态Portal URL检测（portal0/1/2）
- 自动识别"用户已在线"状态
- 避免重复登录
- 支持动态page参数

### ⚡ 高效稳定
- 断网5秒检测
- 30秒内自动重连
- 低资源占用（<50MB内存）
- 智能重试机制

### 📦 独立部署
- ✅ 无需Python环境
- ✅ 单文件exe（约15MB）
- ✅ 首次运行自动初始化
- ✅ 可直接拷贝使用

## 📊 技术实现

### 核心登录流程
```
1. 检测网络 → 访问 http://1.2.3.4
2. 捕获重定向 → 获取Portal URL
3. 提取参数 → switchip, ip, wlanacname
4. POST登录 → /post.php (username/password/savePWD=on)
5. 处理响应 → 302跳转到switch.php?p=status = 成功
6. 状态监控 → 持续监控网络状态
```

### 技术栈
- **开发语言**: Python 3.10+
- **核心依赖**: requests, cryptography, watchdog, colorlog
- **打包工具**: PyInstaller 6.17+
- **运行平台**: Windows 10/11

### 文件结构
```
auto2xyw/
├── dist/
│   └── DHU_AutoLogin.exe        ← 可执行文件（推荐使用）
├── src/
│   ├── launcher.py              ← 统一启动器（集成初始化）
│   ├── main.py                  ← 主程序逻辑
│   ├── authenticator.py         ← 认证核心
│   ├── portal_detector.py       ← Portal检测
│   ├── network_watcher.py       ← 网络监控
│   └── security.py              ← 加密管理
├── config/
│   ├── default.json             ← 默认配置
│   └── user_config.json         ← 用户配置（自动生成）
├── USAGE.md                     ← 详细使用说明
├── CHANGELOG.md                 ← 更新日志
└── README.md                    ← 本文件
```

## 🎯 使用场景

### 场景1：个人使用
```bash
# 直接运行exe
dist\DHU_AutoLogin.exe
# 首次配置账号密码
# 后台持续运行
```

### 场景2：开机自启
```bash
# 1. Win+R → shell:startup
# 2. 创建快捷方式指向 DHU_AutoLogin.exe
# 3. 开机自动运行
```

### 场景3：便携使用
```bash
# 直接拷贝 DHU_AutoLogin.exe 到U盘
# 在任何校园网电脑上运行
# 首次运行配置账号
```

## ❓ 常见问题

### Q1: 提示"Configuration not found"
**A**: 首次运行会自动进入初始化向导，按提示输入账号密码即可。

### Q2: 如何修改密码？
**A**: 删除 `config/user_config.json`，重新运行exe会自动进入初始化。

### Q3: 提示"Login failed"
**A**: 检查：
1. 是否在校园网环境内
2. 账号密码是否正确
3. 查看日志：`logs/campus_login.log`

### Q4: 如何查看运行状态？
**A**: 运行时会显示控制台窗口，实时显示运行日志。

### Q5: 占用资源多吗？
**A**: 非常少：
- 内存：<50MB
- CPU：几乎为0（仅5秒检测一次）
- 网络：仅登录时发送请求

## 📝 更新日志

### v2.0 (2024-12-15)
- ✅ 集成初始化功能到exe
- ✅ 无需Python环境，独立运行
- ✅ 首次运行自动配置
- ✅ 修复Query.html 404问题
- ✅ 修复"用户已在线"误判
- ✅ 优化登录成功判定逻辑

### v1.0
- 初始版本

## 📞 技术支持

**如遇问题，请检查**：
1. `logs/campus_login.log` - 运行日志
2. `config/user_config.json` - 配置文件
3. 是否在校园网环境内

**详细文档**：
- [USAGE.md](USAGE.md) - 完整使用说明
- [CHANGELOG.md](CHANGELOG.md) - 详细更新记录

---

**开发者**: DHU在校生  
**版本**: v2.0  
**更新时间**: 2024-12-15  
**License**: MIT  

**⭐ 如果觉得有用，欢迎Star！**

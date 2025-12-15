# 🚀 快速启动指南

## 环境要求
- Python 3.10 或更高版本
- Windows 10/11 操作系统
- 校园网环境

## 快速开始

### 步骤1: 安装依赖
```bash
pip install -r requirements.txt
```

### 步骤2: 初始化配置
```bash
python setup_init.py
```
按提示输入你的校园网用户名。

### 步骤3: 首次运行
```bash
cd src
python main.py
```
首次运行会要求输入密码，密码会被自动加密存储。

### 步骤4: 验证运行
程序启动后会:
1. ✅ 检测可用的Portal地址
2. ✅ 尝试自动登录
3. ✅ 启动网络监控
4. ✅ 自动处理断网重连

## 配置说明

### 基本配置 (config/default.json)
```json
{
  "campus_network": {
    "portal_urls": [
      "https://portal1.dhu.edu.cn",
      "https://portal2.dhu.edu.cn"
    ]
  },
  "credentials": {
    "username": "你的学号"
  },
  "network_monitor": {
    "check_interval": 30  // 网络检查间隔(秒)
  }
}

## 完整的工作流程

```plaintext
1. Portal检测 (http://1.2.3.4 触发重定向)
   ↓
2. 提取动态Portal URL (portal0/1/2, page/2/11)
   ↓
3. 访问 Login.html (获取PHPSESSID)
   ↓
4. POST /post.php (真实登录)
   ↓
5. Query.html?p=status (确认在线)
   ↓
6. 持续监控网络状态
   ↓
7. 离线时自动重新登录
```


## 常见问题

### Q1: 如何修改密码?
删除配置文件中的 `password_encrypted` 字段，重新运行程序即可重新设置。

### Q2: 程序占用资源高吗?
不会。CPU使用率 < 1%，内存占用 < 50MB。

### Q3: 如何查看日志?
日志文件位于: `logs/campus_login.log`

### Q4: 支持开机自启动吗?
支持。请参考 `docs/` 目录中的部署文档。

## 安全提示
⚠️ **重要**: 
- 请妥善保管 `config/.key` 文件
- 不要将配置文件上传到公共代码仓库
- 建议定期更换密码

## 停止程序
按 `Ctrl+C` 即可优雅停止程序。

## 需要帮助?
查看完整文档: [README.md](../README.md)

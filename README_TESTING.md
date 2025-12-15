# 校园网自动登录系统 - 测试说明

## 系统状态总结 System Status Summary

### ✅ 已实现的功能

1. **完整的浏览器模拟**
   - 17个标准HTTP请求头（Chrome 143）
   - Cookie管理（myusername, pwd, PHPSESSID）
   - 符合浏览器行为的请求流程

2. **智能在线状态检测**
   - 优先检查Login页面"用户已在线"提示
   - 辅助使用Query.html?p=status查询
   - 识别URL中的 `error=%E7%94%A8%E6%88%B7%E5%B7%B2%E5%9C%A8%E7%BA%BF`
   - 识别页面内容中的"用户已在线"文本

3. **真实登录流程**
   - 访问Login.html获取PHPSESSID
   - POST到/post.php执行登录
   - 表单: username, password, savePWD=on
   - 正确的Referer头

4. **动态Portal支持**
   - portal0/1/2域名自动识别
   - page/2, page/11等动态路径
   - 从HTTP重定向自动提取

5. **用户体验优化**
   - setup_init.py同时输入账号密码
   - 初始化后自动启动main.py
   - 所有日志英文输出，注释中文

### ⚠️ 当前环境限制

由于当前可能不在校园网内或已登录状态：
- 无法通过http://1.2.3.4触发真实Portal重定向
- 无法获得服务器下发的PHPSESSID
- 服务器返回"no_session_found"错误

## 在真实校园网环境中的使用方法

### 方法1：完整初始化流程（推荐首次使用）

```bash
# 1. 连接到DHU校园网WiFi（未登录状态）

# 2. 运行初始化脚本
python setup_init.py

# 3. 输入账号和密码
Username: 1252055
Password: ********

# 4. 系统将自动：
#    - 加密并保存密码
#    - 启动main.py
#    - 检测Portal地址（通过http://1.2.3.4重定向）
#    - 自动登录
#    - 开始7×24小时监控
```

### 方法2：直接运行主程序（已初始化）

```bash
# 1. 连接到DHU校园网WiFi

# 2. 直接运行
python src/main.py

# 3. 系统将自动完成所有步骤
```

## 预期的工作流程

```
用户操作                    系统行为
├─ 连接校园网WiFi       →  自动检测网络状态
├─ 打开任意网页         →  被重定向到Portal
├─ (系统自动)           →  检测到重定向URL
│                          提取Portal地址和参数
│                          获取PHPSESSID
├─ (系统自动)           →  POST登录到/post.php
├─ (系统自动)           →  检测在线状态
│                          ✅ "用户已在线" → 登录成功
│                          或查询Query.html确认
├─ (系统自动)           →  开始持续监控
│                          每30秒检查一次
└─ 断网后              →  5秒内检测到离线
                           自动重新登录
```

## 关键改进点

### 1. 在线状态检测增强

之前的实现：
```python
# 只查询Query.html
check_portal_status() -> Query.html?p=status
```

现在的实现：
```python
# 优先检查Login页面的"用户已在线"提示
check_portal_status():
    1. 访问Login.html
    2. 检查URL: error=%E7%94%A8%E6%88%B7%E5%B7%B2%E5%9C%A8%E7%BA%BF
    3. 检查内容: "用户已在线" / "user already online"
    4. 如无明确标识，再查询Query.html
    5. 仍无法判断，返回offline
```

### 2. 登录成功标识

现在识别以下所有情况为成功：
- 响应内容包含"登录成功"
- 响应内容包含"用户已在线"  ← **新增**
- 响应内容包含"user already online"
- Query.html状态查询显示"在线"

### 3. 避免重复登录

如果检测到"用户已在线"：
- ✅ 直接判定为在线状态
- ✅ 不再尝试POST登录
- ✅ 直接进入监控模式

## 测试脚本说明

### test_login.py
- 完整流程测试
- 包含Portal检测 + 登录 + 状态验证
- ⚠️ 需要真实校园网环境

### test_login_direct.py  
- 跳过Portal检测
- 直接使用已知Portal URL
- ⚠️ 需要真实校园网环境

### test_online_status.py
- 只测试在线状态检测
- 模拟已设置Cookie的情况
- ⚠️ 无PHPSESSID时无法完全验证

### debug_response.py
- 查看服务器实际返回内容
- 用于调试登录流程
- 可在任何网络环境运行

## 关键配置文件

### config/default.json
```json
{
  "campus_network": {
    "portal_base_domains": [
      "portal0.dhu.edu.cn",  // 动态域名支持
      "portal1.dhu.edu.cn",
      "portal2.dhu.edu.cn"
    ],
    "portal_urls": [],  // 从重定向动态获取
    "detection_url": "http://1.2.3.4",  // 触发重定向
    "detection_timeout": 5,
    "login_timeout": 10
  },
  "network_monitor": {
    "check_interval": 30,  // 每30秒检查一次
    "offline_threshold": 5,  // 5秒判定为离线
    "retry_interval": 10,
    "max_retries": 3
  }
}
```

## 常见问题解决

### Q1: "no_session_found" 错误
**原因**: 没有有效的PHPSESSID  
**解决**: 
- 确保在校园网内
- 让系统先访问http://1.2.3.4触发重定向
- PHPSESSID会在重定向时自动获取

### Q2: 无法检测到Portal
**原因**: 当前已登录或不在校园网内  
**解决**:
- 确认连接到DHU校园网WiFi
- 断开当前连接确保未登录状态
- 重新运行程序

### Q3: 显示offline但实际已在线
**原因**: 可能是Query.html响应格式变化  
**解决**:
- 查看日志中的响应内容
- 检查响应中的实际文本
- 必要时调整关键字匹配逻辑

## 下一步计划

1. **完整的真实环境测试**
   - 在DHU校园网内运行
   - 验证从未登录到登录的完整流程
   - 验证断网重连功能

2. **可选增强功能**
   - Windows开机自启动配置
   - 系统托盘图标显示状态
   - 更详细的日志记录
   - 邮件/微信通知登录状态

3. **性能优化**
   - 减少不必要的网络请求
   - 优化检测间隔
   - 降低资源占用

---

**注意**: 本系统设计用于DHU校园网Portal认证，基于实际抓包数据实现。
在其他学校或网络环境可能需要根据实际情况调整。

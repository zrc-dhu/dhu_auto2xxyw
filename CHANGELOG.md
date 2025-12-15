# 更新日志

## v2.0 (2024-12-15) - 重大修复版本

### 🐛 Bug修复

1. **修复 Query.html 404错误**
   - 问题：当 portal_url 为 `switch_hmsj.php` 时，构造的 Query.html 路径不正确
   - 修复：在 `_build_status_query_url()` 中添加路径检测逻辑
   - 影响文件：`src/authenticator.py` (第113-127行)

2. **修复"用户已在线"误判为失败**
   - 问题：302重定向到 `switch.php?p=login&error=用户已在线` 被当作失败
   - 修复：在 `perform_login()` 中添加"用户已在线"识别逻辑
   - 影响文件：`src/authenticator.py` (第328-340行)

3. **修复 portal_url 不是 Login.html 的问题**
   - 问题：从重定向获取的是 `switch_hmsj.php` 而不是 `Login.html`
   - 修复：在 `extract_portal_from_redirect()` 中跟随重定向链
   - 影响文件：`src/portal_detector.py` (第83-156行)

4. **优化登录成功判定逻辑**
   - 问题：依赖 Query.html 状态确认，但 Query.html 可能404
   - 修复：302到 `switch.php?p=status` 即视为成功，不再强制确认
   - 影响文件：`src/authenticator.py` (第299-341行)

### ✨ 新功能

1. **exe打包支持**
   - 新增 `build_exe.py` 打包脚本
   - 使用 PyInstaller 打包成单文件 exe
   - 输出文件：`dist/DHU_AutoLogin.exe` (约14.9MB)

2. **使用文档**
   - 新增 `USAGE.md` 详细使用说明
   - 包含常见问题解答
   - 包含开机自启动配置方法

### 📝 代码改进

**src/authenticator.py:**
```python
# 修复前（第113-122行）
def _build_status_query_url(self) -> str:
    parsed = urlparse(self.portal_url)
    base_path = parsed.path.rsplit("/", 1)[0]  # 直接拆分，可能错误
    ...

# 修复后（第113-127行）
def _build_status_query_url(self) -> str:
    parsed = urlparse(self.portal_url)
    # 如果portal_url不包含完整路径，则构造默认路径
    if '/Login.html' in parsed.path or '/page/' in parsed.path:
        base_path = parsed.path.rsplit("/", 1)[0]
    else:
        base_path = "/portalcloud/page/2/PC/chn"
    ...
```

```python
# 修复前（第299-329行）
if "switch.php?p=status" in location:
    # 登录成功后依赖 check_portal_status() 确认
    if self.check_portal_status():  # 可能因为404而失败
        return True
    else:
        return False  # 误判为失败
else:
    return False  # 所有其他跳转都当失败

# 修复后（第306-341行）
if "switch.php?p=status" in location:
    # 直接视为成功，不再依赖状态查询
    self._save_session()
    return True
elif "switch.php?p=login" in location and "error" in location:
    # 检查是否为"用户已在线"
    if ("用户已在线" in location or "already" in location.lower()):
        self.logger.info("Login success: user already online")
        return True
    else:
        # 其他错误
        return False
```

**src/portal_detector.py:**
```python
# 修复前（第104-108行）
if is_known_domain:
    # 直接使用重定向URL
    portal_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    # 可能是 switch_hmsj.php 而不是 Login.html
    ...

# 修复后（第104-136行）
if is_known_domain:
    # 如果是 switch_hmsj.php，跟随重定向获取 Login.html
    if 'switch_hmsj.php' in parsed.path or 'switch.php' in parsed.path:
        response = requests.get(redirect_url, allow_redirects=True)
        final_url = response.url
        if 'Login.html' in final_url:
            portal_url = final_url  # 使用最终的 Login.html
    ...
```

### 🧪 测试验证

新增测试文件：
- `test_fixes.py` - 验证修复逻辑的单元测试
- 所有测试用例通过 ✅

### 📦 打包文件

- `build_exe.py` - PyInstaller打包脚本
- `dist/DHU_AutoLogin.exe` - 可执行文件（14.9MB）

### 🔄 影响范围

**影响的核心流程：**
1. Portal URL 检测 → 现在会正确获取 Login.html
2. 状态查询 → 避免404错误
3. 登录判定 → 正确识别"已在线"和"登录成功"
4. 重试逻辑 → 减少不必要的重试

**向后兼容性：**
- ✅ 配置文件格式不变
- ✅ API接口不变
- ✅ 现有用户无需修改配置

---

## v1.0 (初始版本)

### ✨ 核心功能

- 🔐 AES-256加密存储密码
- 🌐 动态Portal检测（portal0/1/2）
- 🔄 智能重试机制
- 📊 网络状态监控
- 💾 会话持久化

### 📝 实现模块

- `src/authenticator.py` - 认证核心
- `src/portal_detector.py` - Portal检测
- `src/network_watcher.py` - 网络监控
- `src/security.py` - 加密管理
- `src/main.py` - 主程序入口
- `setup_init.py` - 初始化配置

---

**技术栈**: Python 3.10+, requests, cryptography, watchdog, colorlog  
**开发平台**: Windows 10/11

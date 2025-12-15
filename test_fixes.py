"""
快速验证脚本 - 测试修复后的代码逻辑
"""
from urllib.parse import urlparse

# 测试1: _build_status_query_url 路径修复
print("=" * 60)
print("测试1: Query.html 路径构造")
print("=" * 60)

test_cases = [
    "https://portal1.dhu.edu.cn/switch_hmsj.php",
    "https://portal1.dhu.edu.cn/portalcloud/page/2/PC/chn/Login.html?switchip=192.168.5.2",
    "https://portal2.dhu.edu.cn/portalcloud/page/11/PC/chn/Login.html",
]

for portal_url in test_cases:
    parsed = urlparse(portal_url)
    
    # 修复后的逻辑
    if '/Login.html' in parsed.path or '/page/' in parsed.path:
        base_path = parsed.path.rsplit("/", 1)[0]
    else:
        base_path = "/portalcloud/page/2/PC/chn"
    
    query_url = f"{parsed.scheme}://{parsed.netloc}{base_path}/Query.html?p=status&account=1252055&s=1234567890"
    
    print(f"\nPortal URL: {portal_url}")
    print(f"Query URL:  {query_url}")
    print(f"✅ 正确" if "/portalcloud/page/" in query_url else "❌ 错误")

# 测试2: 302重定向处理
print("\n" + "=" * 60)
print("测试2: 302 重定向识别")
print("=" * 60)

redirect_cases = [
    ("switch.php?p=status", "登录成功 ✅"),
    ("switch.php?p=login&error=%E7%94%A8%E6%88%B7%E5%B7%B2%E5%9C%A8%E7%BA%BF", "用户已在线 ✅"),
    ("switch.php?p=login&error=用户已在线", "用户已在线 ✅"),
    ("switch.php?p=login&error=password_error", "密码错误 ❌"),
]

for location, expected in redirect_cases:
    print(f"\nLocation: {location}")
    
    # 修复后的逻辑
    if "switch.php?p=status" in location:
        result = "登录成功 ✅"
    elif "switch.php?p=login" in location and "error" in location:
        if ("%E7%94%A8%E6%88%B7%E5%B7%B2%E5%9C%A8%E7%BA%BF" in location 
            or "用户已在线" in location
            or "already" in location.lower()):
            result = "用户已在线 ✅"
        else:
            result = "其他错误 ❌"
    else:
        result = "未知跳转 ⚠️"
    
    print(f"预期: {expected}")
    print(f"结果: {result}")
    print("✅ 正确" if result == expected else "❌ 不匹配")

print("\n" + "=" * 60)
print("验证完成！")
print("=" * 60)

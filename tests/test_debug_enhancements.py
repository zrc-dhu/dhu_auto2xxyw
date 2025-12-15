#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试增强功能测试脚本
测试 network_watcher.py 和 authenticator.py 的修改
"""

import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
import logging

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from network_watcher import NetworkWatcher
from authenticator import CampusAuthenticator


class TestDebugEnhancements(unittest.TestCase):
    """测试调试增强功能"""
    
    def setUp(self):
        """测试前准备"""
        # 设置日志级别为DEBUG以捕获所有调试信息
        logging.basicConfig(level=logging.DEBUG)
        
    def test_network_watcher_connectivity_logic(self):
        """测试网络监控器的连接判定逻辑"""
        print("\n=== 测试网络监控器连接判定逻辑 ===")
        
        with patch('requests.get') as mock_get:
            watcher = NetworkWatcher()
            
            # 测试场景1：返回200 - 应该认为是校园网连接成功
            print("测试场景1：1.2.3.4 返回200")
            mock_response = Mock()
            mock_response.status_code = 200
            mock_get.return_value = mock_response
            
            result = watcher.check_connectivity()
            self.assertTrue(result, "返回200应该认为是校园网连接成功")
            print("✅ 返回200正确识别为校园网连接成功")
            
            # 测试场景2：返回302重定向 - 应该认为需要登录
            print("\n测试场景2：1.2.3.4 返回302重定向")
            mock_response.status_code = 302
            mock_get.return_value = mock_response
            
            result = watcher.check_connectivity()
            self.assertFalse(result, "返回302应该认为需要登录")
            print("✅ 返回302正确识别为需要登录")
            
            # 测试场景3：返回404 - 应该认为需要登录
            print("\n测试场景3：1.2.3.4 返回404")
            mock_response.status_code = 404
            mock_get.return_value = mock_response
            
            result = watcher.check_connectivity()
            self.assertFalse(result, "返回404应该认为需要登录")
            print("✅ 返回404正确识别为需要登录")
            
            # 测试场景4：网络异常 - 应该认为完全离线
            print("\n测试场景4：网络异常")
            import requests
            mock_get.side_effect = requests.RequestException("Network error")
            
            result = watcher.check_connectivity()
            self.assertFalse(result, "网络异常应该认为完全离线")
            print("✅ 网络异常正确识别为完全离线")
    
    def test_authenticator_debug_output(self):
        """测试认证器的调试输出"""
        print("\n=== 测试认证器调试输出 ===")
        
        with patch('requests.Session') as mock_session_class:
            # 创建模拟session
            mock_session = Mock()
            mock_session_class.return_value = mock_session
            
            # 模拟 cookies 对象（需要 set 方法）
            mock_cookies = MagicMock()
            mock_cookies.__contains__ = Mock(return_value=False)
            mock_cookies.get = Mock(return_value=None)
            mock_session.cookies = mock_cookies
            
            # 创建模拟响应
            mock_response = Mock()
            mock_response.status_code = 302
            mock_response.text = "Success! Login completed. Session established."
            mock_response.headers = {"Content-Type": "text/html", "location": "switch.php?p=status"}
            mock_response.url = "http://test.portal.com/Login.html"
            mock_session.get.return_value = mock_response
            mock_session.post.return_value = mock_response
            
            # 创建认证器实例（提供必需参数）
            auth = CampusAuthenticator(
                username="test_user",
                password="test_pass", 
                portal_url="http://test.portal.com"
            )
            
            # 测试成功登录的调试输出
            print("测试场景：成功登录")
            result = auth.perform_login()
            self.assertTrue(result, "登录应该成功")
            print("✅ 成功登录的调试输出正常")
    
    def test_integration(self):
        """集成测试：网络监控与认证配合"""
        print("\n=== 集成测试 ===")
        
        with patch('requests.get') as mock_network_get, \
             patch('requests.Session') as mock_session_class:
            
            # 模拟网络状态：需要登录（返回302）
            mock_network_response = Mock()
            mock_network_response.status_code = 302
            mock_network_get.return_value = mock_network_response
            
            # 模拟登录成功
            mock_session = Mock()
            mock_session_class.return_value = mock_session
            mock_login_response = Mock()
            mock_login_response.status_code = 302
            mock_login_response.text = "Success! Login completed."
            mock_login_response.headers = {"location": "switch.php?p=status"}
            mock_login_response.url = "http://test.portal.com/Login.html"
            mock_session.get.return_value = mock_login_response
            mock_session.post.return_value = mock_login_response
            # 模拟 cookies 对象
            mock_cookies = MagicMock()
            mock_cookies.__contains__ = Mock(return_value=False)
            mock_cookies.get = Mock(return_value=None)
            mock_session.cookies = mock_cookies
            
            # 创建组件
            watcher = NetworkWatcher()
            auth = CampusAuthenticator(
                username="test_user",
                password="test_pass", 
                portal_url="http://test.portal.com"
            )
            
            # 测试流程
            print("1. 检查网络状态")
            is_connected = watcher.check_connectivity()
            self.assertFalse(is_connected, "应该检测到需要登录")
            print("✅ 正确检测到需要登录")
            
            print("2. 执行登录")
            login_result = auth.perform_login()
            self.assertTrue(login_result, "登录应该成功")
            print("✅ 登录成功")
            
            print("3. 再次检查网络状态")
            mock_network_response.status_code = 200  # 登录后返回200
            is_connected = watcher.check_connectivity()
            self.assertTrue(is_connected, "登录后应该检测到连接成功")
            print("✅ 登录后正确检测到连接成功")


def main():
    """运行所有测试"""
    print("🚀 开始调试增强功能测试")
    print("=" * 50)
    
    # 创建测试套件
    suite = unittest.TestLoader().loadTestsFromTestCase(TestDebugEnhancements)
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出测试结果
    print("\n" + "=" * 50)
    if result.wasSuccessful():
        print("🎉 所有测试通过！调试增强功能工作正常")
    else:
        print("❌ 部分测试失败，需要检查")
        for failure in result.failures:
            print(f"失败: {failure[0]}")
            print(f"原因: {failure[1]}")
        for error in result.errors:
            print(f"错误: {error[0]}")
            print(f"原因: {error[1]}")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

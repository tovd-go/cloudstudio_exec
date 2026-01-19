#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Cloud Studio 自动打开浏览器脚本（showCode模式）
- 前4步API请求通过代理 http://127.0.0.1:8080
- 第5步自动打开浏览器（showCode模式，不经过代理）
- showCode模式不需要token，适合公开分享查看代码
"""

import requests
import json
import sys
import time
import webbrowser
from datetime import datetime

class CloudStudioOpenBrowser:
    def __init__(self, app_id, region="ap-shanghai2", use_proxy=True):
        self.app_id = app_id
        self.region = region
        self.base_url = "https://cloudstudio.net"
        self.use_proxy = use_proxy
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        })
        
        # 配置代理（仅用于API请求）
        if use_proxy:
            self.proxy = "http://127.0.0.1:8080"
            self.session.proxies = {
                'http': self.proxy,
                'https': self.proxy
            }
            self.session.verify = False
            
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        else:
            self.proxy = None
        
        self.workspace_id = None
        self.new_workspace_id = None
        self.token = None
        self.editor_url = None
    
    def log(self, message, level="INFO"):
        """打印日志"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        try:
            print(f"[{timestamp}] [{level}] {message}")
        except UnicodeEncodeError:
            print(f"[{timestamp}] [{level}] {message}".encode('gbk', errors='ignore').decode('gbk'))
    
    def step1_get_app_detail(self):
        """步骤1: 获取应用详情"""
        self.log("="*80, "STEP")
        self.log("步骤 1/5: 获取应用详情", "STEP")
        self.log("="*80, "STEP")
        
        url = f"{self.base_url}/api/liteapps/{self.app_id}"
        if self.use_proxy:
            self.log(f"通过代理: {self.proxy}", "INFO")
        self.log(f"GET {url}", "REQUEST")
        
        response = self.session.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        self.workspace_id = data['data']['workspace']['spaceKey']
        self.log(f"原始工作空间ID: {self.workspace_id}", "SUCCESS")
        return True
    
    def step2_fork_workspace(self):
        """步骤2: Fork工作空间"""
        self.log("\n" + "="*80, "STEP")
        self.log("步骤 2/5: Fork临时工作空间", "STEP")
        self.log("="*80, "STEP")
        
        url = f"{self.base_url}/api/workspace/{self.workspace_id}/forks?type=temp"
        self.log(f"POST {url}", "REQUEST")
        
        response = self.session.post(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        self.new_workspace_id = data['data']
        self.log(f"新工作空间ID: {self.new_workspace_id}", "SUCCESS")
        return True
    
    def step3_get_token(self):
        """步骤3: 获取Token"""
        self.log("\n" + "="*80, "STEP")
        self.log("步骤 3/5: 获取认证Token", "STEP")
        self.log("="*80, "STEP")
        
        url = f"{self.base_url}/api/workspace/{self.new_workspace_id}/sessions"
        self.log(f"GET {url}", "REQUEST")
        
        response = self.session.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        self.token = data['data']['token']
        self.log(f"Token: {self.token[:50]}...", "SUCCESS")
        return True
    
    def step4_get_workspace_detail(self):
        """步骤4: 获取工作空间详情"""
        self.log("\n" + "="*80, "STEP")
        self.log("步骤 4/5: 获取工作空间详情", "STEP")
        self.log("="*80, "STEP")
        
        url = f"{self.base_url}/api/workspace/v2/{self.new_workspace_id}"
        self.log(f"GET {url}", "REQUEST")
        
        response = self.session.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        status = data['data']['status']['status']
        self.log(f"工作空间状态: {status}", "SUCCESS")
        return True
    
    def step5_open_in_browser(self):
        """步骤5: 在浏览器中打开编辑器（showCode模式，不经过代理）"""
        self.log("\n" + "="*80, "STEP")
        self.log("步骤 5/5: 在浏览器中打开编辑器（showCode模式）", "STEP")
        self.log("="*80, "STEP")
        
        # 构建编辑器URL（showCode模式，不需要token）
        self.editor_url = (f"https://{self.new_workspace_id}.{self.region}.cloudstudio.club/"
                          f"?mode=showCode&channel=share&sharetype=URL")
        
        self.log(f"编辑器URL: {self.editor_url}", "INFO")
        self.log("注意: showCode模式不需要token参数", "INFO")
        self.log("", "INFO")
        self.log("打开浏览器中...", "INFO")
        
        # 在容器环境中使用 --no-sandbox 参数打开 Chrome
        import subprocess
        import shutil
        
        # 尝试找到可用的浏览器
        browser_commands = [
            'google-chrome',
            'chromium',
            'chromium-browser',
            'chrome'
        ]
        
        browser_path = None
        for cmd in browser_commands:
            path = shutil.which(cmd)
            if path:
                browser_path = path
                self.log(f"找到浏览器: {browser_path}", "INFO")
                break
        
        if not browser_path:
            self.log("未找到 Chrome/Chromium 浏览器", "WARN")
            self.log("请手动复制上面的URL到浏览器访问", "INFO")
            return False
        
        try:
            # 使用 headless 模式和 --no-sandbox 参数启动浏览器（适用于容器环境）
            cmd = [
                browser_path,
                '--headless',                    # 无头模式（无需图形界面）
                '--no-sandbox',                  # 允许 root 用户运行
                '--disable-dev-shm-usage',       # 减少共享内存使用
                '--disable-gpu',                 # 禁用 GPU
                '--disable-software-rasterizer', # 禁用软件光栅化
                '--disable-extensions',          # 禁用扩展
                '--disable-setuid-sandbox',      # 禁用 setuid sandbox
                '--remote-debugging-port=9222',  # 启用远程调试
                '--window-size=1920,1080',       # 设置窗口大小
                self.editor_url
            ]
            
            self.log(f"执行命令: {' '.join(cmd)}", "INFO")
            self.log("使用 Headless 模式（无需图形界面）", "INFO")
            
            # 在后台启动浏览器
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True
            )
            
            self.log("✅ 浏览器已在 Headless 模式下启动", "SUCCESS")
            self.log(f"进程 PID: {process.pid}", "INFO")
            self.log(f"远程调试端口: 9222", "INFO")
            self.log("", "INFO")
            self.log("💡 提示: 浏览器在后台运行，可以访问生成的 URL", "INFO")
            return True
            
        except Exception as e:
            self.log(f"打开浏览器失败: {e}", "ERROR")
            self.log("请手动复制上面的URL到浏览器访问", "INFO")
            return False
    
    def run(self):
        """运行完整流程"""
        self.log("\n" + "*"*80, "START")
        self.log("Cloud Studio 自动打开浏览器（showCode模式）", "START")
        if self.use_proxy:
            self.log(f"API请求代理: {self.proxy}", "START")
        self.log("浏览器访问: 不使用代理", "START")
        self.log("*"*80 + "\n", "START")
        
        steps = [
            ("获取应用详情", self.step1_get_app_detail),
            ("Fork工作空间", self.step2_fork_workspace),
            ("获取Token", self.step3_get_token),
            ("获取工作空间详情", self.step4_get_workspace_detail),
        ]
        
        for step_name, step_func in steps:
            try:
                if not step_func():
                    self.log(f"步骤失败: {step_name}", "ERROR")
                    return False
                time.sleep(0.5)
            except Exception as e:
                self.log(f"步骤异常 {step_name}: {e}", "ERROR")
                import traceback
                self.log(traceback.format_exc(), "ERROR")
                return False
        
        # 最后一步：打开浏览器（showCode模式）
        try:
            if not self.step5_open_in_browser():
                self.log("打开浏览器失败", "ERROR")
                return False
        except Exception as e:
            self.log(f"打开浏览器异常: {e}", "ERROR")
            return False
        
        self.log("\n" + "*"*80, "FINISH")
        self.log("所有步骤完成！", "FINISH")
        self.log("*"*80, "FINISH")
        
        return True

def main():
    if len(sys.argv) < 2:
        print("用法: python cloudstudio_open_browser.py <应用ID> [选项]")
        print("\n选项:")
        print("  --no-proxy       API请求不使用代理")
        print("\n示例:")
        print("  python cloudstudio_open_browser.py 32680856358981632")
        print("  python cloudstudio_open_browser.py 32680856358981632 --no-proxy")
        print("\n功能:")
        print("  - 前4步API请求通过代理: http://127.0.0.1:8080")
        print("  - 第5步自动打开浏览器（showCode模式，不经过代理）")
        print("  - showCode模式不需要token，适合公开分享")
        sys.exit(1)
    
    app_id = sys.argv[1]
    use_proxy = True
    
    # 解析命令行参数
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--no-proxy":
            use_proxy = False
            i += 1
        else:
            i += 1
    
    client = CloudStudioOpenBrowser(app_id, use_proxy=use_proxy)
    success = client.run()
    
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()

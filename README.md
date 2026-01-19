# 🔬 Cloud Studio 安全研究 POC

## ⚠️ 重要声明

```
此POC仅用于合法的安全研究和漏洞演示！
包含多重安全限制，防止失控传播。
未经授权使用可能违反法律！
```

---

## 📄 项目说明

这是一个**受控的**安全研究POC，用于演示腾讯云Cloud Studio的VS Code Tasks任意代码执行漏洞及其潜在的蠕虫式传播风险。

### 🎯 研究目标

- ✅ 证明VS Code Tasks可以在容器启动时自动执行代码
- ✅ 证明可以通过API自动创建新的应用/容器
- ✅ 演示蠕虫式传播的可行性
- ✅ 评估潜在的资源消耗和安全风险
- ✅ 向腾讯云提供修复建议

### 🛡️ 安全机制

本POC包含多重安全限制：

| 安全机制 | 说明 | 默认值 |
|---------|------|--------|
| 传播开关 | 必须手动启用 | `ENABLE_PROPAGATION: false` |
| 深度限制 | 最多传播N代 | `MAX_DEPTH: 2` |
| 时间炸弹 | 过期自动停止 | 24小时 |
| 紧急停止 | 远程停止开关 | HTTP检查 |
| 延迟控制 | 代间延迟 | 30秒 |

**即使所有开关打开，最多只会创建3个容器（0代、1代、2代）。**

---

## 📦 文件结构

```
poc_controlled.js              # 🔴 核心POC代码（带多重安全限制）
.vscode/tasks_poc.json         # VS Code自动执行配置
package_poc.json               # Node.js项目配置

POC_README.md                  # 本文件
POC_快速开始.md                 # 5分钟快速测试指南
POC_安全研究使用说明.md          # 完整使用文档（必读）

poc_analysis.py                # 日志分析工具

腾讯云任意获取使用cloudstudio服务器漏洞.md  # 原始漏洞报告
cloudstudio_open_browser.py    # Cloud Studio API脚本
```

---

## 🚀 快速开始

### 1️⃣ 第一次测试（只记录日志，不传播）

```bash
# 启动日志服务器
python3 -c "
from http.server import HTTPServer, BaseHTTPRequestHandler
import json

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/poc_log':
            data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            print(f\"[{data['generation']}代] {data['message']}\")
            open('poc_logs.jsonl','a').write(json.dumps(data)+'\n')
        self.send_response(200)
        self.end_headers()
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        try: self.wfile.write(open('poc_status.txt').read().encode())
        except: self.wfile.write(b'RUN')

HTTPServer(('0.0.0.0', 8000), H).serve_forever()
"

# 配置POC（修改 poc_controlled.js）
# - ENABLE_PROPAGATION: false  (保持关闭)
# - LOG_SERVER: 'http://YOUR_IP:8000/poc_log'
# - EMERGENCY_STOP_URL: 'http://YOUR_IP:8000/poc_status'

# 上传到Cloud Studio并运行
python cloudstudio_open_browser.py <应用ID>

# 观察日志
tail -f poc_logs.jsonl
```

**预期结果**：看到日志，但不会创建新应用（因为 `ENABLE_PROPAGATION: false`）

---

### 2️⃣ 启用传播测试（受控的2代传播）

⚠️ **只有在第一次测试成功后才进行！**

```javascript
// 修改 poc_controlled.js
const CONFIG = {
    ENABLE_PROPAGATION: true,   // ⚠️ 启用
    MAX_DEPTH: 2,               // 严格限制为2
    // ... 其他配置
};

// 实现 createApplication() 函数
// 参考 cloudstudio_open_browser.py 的API调用
```

**预期结果**：
- 第0代（原始）→ 创建第1代
- 第1代 → 创建第2代  
- 第2代 → 检测到深度限制，停止传播

**总共3个容器，然后自动停止。**

---

## 📊 传播示意图

```
         第0代（原始应用）
         [poc-xxx]
              |
              ├─ 延迟30秒
              |
              ↓
         第1代（子应用）
         [poc-yyy]
              |
              ├─ 延迟30秒
              |
              ↓
         第2代（孙应用）
         [poc-zzz]
              |
              ├─ 检测到 MAX_DEPTH=2
              |
              ↓
         ⛔ 停止传播
```

---

## 🛑 紧急停止

```bash
# 方法1: 激活紧急停止开关
echo "STOP" > poc_status.txt

# 方法2: 手动停止容器
# 在Cloud Studio控制台点击"停止"

# 方法3: 联系腾讯云
# security@tencent.com
```

---

## 📊 日志分析

```bash
# 运行分析工具
python poc_analysis.py poc_logs.jsonl

# 输出示例：
# 📊 POC 执行统计
# 总日志条目: 45
# 传播代数: 3
# 最大深度: 2
#
# 🌳 传播树结构
# 🌱 ROOT
#     └── 第0代 [poc-xxx] @ host-1
#         └── 第1代 [poc-yyy] @ host-2
#             └── 第2代 [poc-zzz] @ host-3
#
# 🔍 安全检查
# ✅ 传播深度: 2 (符合限制)
# ✅ 传播次数: 2 (在合理范围内)
# ✅ 所有安全检查通过
```

---

## 🎓 理解漏洞

### 漏洞原理

1. **VS Code Tasks机制**
   ```json
   {
     "runOptions": {
       "runOn": "folderOpen"  // ⚠️ 文件夹打开时自动执行
     }
   }
   ```

2. **Cloud Studio分享机制**
   - 任何人都可以"查看代码"
   - 查看时会fork一个临时容器
   - 容器启动 → VS Code打开 → Tasks自动执行

3. **蠕虫式传播**
   - Task执行恶意代码
   - 恶意代码调用API创建新应用
   - 新应用包含相同的恶意Task
   - 新应用启动 → 循环往复

### 潜在危害

假设没有安全限制，每个应用创建10个子应用：

| 代数 | 容器数 | 累计 | 内存消耗（假设246GB/容器）|
|-----|--------|------|--------------------------|
| 0   | 1      | 1    | 246 GB                   |
| 1   | 10     | 11   | 2.7 TB                   |
| 2   | 100    | 111  | 27 TB                    |
| 3   | 1,000  | 1,111| 270 TB                   |
| 4   | 10,000 | 11,111| 2.7 PB                  |

**可能导致腾讯云资源池耗尽！**

---

## 🛠️ 修复建议

### 给腾讯云的建议：

#### 1. VS Code Tasks安全增强
```javascript
// 建议：要求用户登录才能执行自动任务
if (workspace.isTemporary && !user.isAuthenticated) {
    // 禁用 "runOn": "folderOpen"
    skipAutoTasks();
}
```

#### 2. 应用创建限流
```python
# 建议：限制创建频率
def create_application(user_id):
    rate_limit = check_rate_limit(user_id, window=60, limit=5)
    if not rate_limit.allowed:
        raise TooManyRequestsError()
```

#### 3. 资源配额
```yaml
# 建议：临时容器使用更低配额
temporary_workspace:
  memory: 2GB      # 而不是 246GB
  cpu: 0.5 cores   # 限制CPU
  lifetime: 10min  # 已有，保持
```

#### 4. 行为监控
```python
# 建议：检测异常模式
def monitor_suspicious_activity():
    # 短时间内大量创建应用
    # 相似配置的应用批量启动
    # 同一来源的多次fork
    if is_suspicious:
        alert_security_team()
        rate_limit_or_block()
```

---

## 📋 向腾讯云提交报告

### 准备清单

- [x] 原始漏洞报告（`腾讯云任意获取使用cloudstudio服务器漏洞.md`）
- [x] POC代码和说明
- [x] 测试日志（`poc_logs.jsonl`）
- [x] 分析报告（`python poc_analysis.py poc_logs.jsonl > report.txt`）
- [x] 修复建议（见上方）

### 提交模板

```markdown
尊敬的腾讯云安全团队：

我们发现了Cloud Studio的一个安全漏洞，可能导致资源滥用和蠕虫式传播。

【漏洞描述】
通过VS Code Tasks的"runOn":"folderOpen"机制，可以在临时容器启动时
自动执行任意代码。结合Cloud Studio的API，恶意代码可以自动创建新的
应用，形成蠕虫式传播。

【POC测试】
我们开发了一个受控的POC来验证漏洞：
- 包含多重安全限制（MAX_DEPTH=2, 时间限制, 紧急停止）
- 只创建了3个测试容器
- 详细日志见附件

【潜在危害】
- 指数级资源消耗
- 可能导致服务拒绝
- 可能被用于挖矿、DDoS等恶意用途

【修复建议】
见附件的详细建议。

【附件】
- 原始漏洞报告
- POC代码（受控版本）
- 测试日志和分析报告
- 修复建议

期待您的回复。

此致
敬礼

【你的联系方式】
```

---

## ⚖️ 法律和道德声明

```
使用此POC，你同意：

✅ 仅在授权环境中使用
✅ 遵守相关法律法规
✅ 负责任地披露漏洞
✅ 不用于任何恶意目的
✅ 对使用后果负责

❌ 不要在未授权的环境中使用
❌ 不要公开传播未修复的漏洞
❌ 不要修改安全限制造成实际危害

作者对任何滥用行为不承担责任！
```

---

## 📚 文档导航

- **[POC_快速开始.md](./POC_快速开始.md)** - 5分钟快速测试指南
- **[POC_安全研究使用说明.md](./POC_安全研究使用说明.md)** - 完整使用文档（必读）
- **[腾讯云任意获取使用cloudstudio服务器漏洞.md](./腾讯云任意获取使用cloudstudio服务器漏洞.md)** - 原始漏洞报告

---

## 🤝 致谢

感谢：
- 腾讯云提供的研究平台
- 负责任漏洞披露社区的最佳实践
- 所有致力于让互联网更安全的安全研究者

---

## 📞 联系方式

如有问题或需要澄清，请通过以下方式联系：

- 📧 Email: [你的邮箱]
- 🐦 Twitter: [你的Twitter]
- 💼 LinkedIn: [你的LinkedIn]

---

**记住：安全研究的目的是让世界更安全，而不是造成破坏。** 🛡️

---

*Last updated: 2026-01-19*
*Version: 1.0.0*
*License: MIT (仅用于教育和安全研究)*

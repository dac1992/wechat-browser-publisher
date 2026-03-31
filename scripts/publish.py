# -*- coding: utf-8 -*-
"""
微信公众号草稿发布工具（浏览器自动化版）

依赖：agent-browser（npm install -g agent-browser && agent-browser install）
用法：python publish.py "D:\\article.html" ["标题"]
"""
import subprocess
import sys
import os
import re
import time
import tempfile
import glob

# 找 agent-browser 路径
AGENT_BROWSER_EXE = None
for pattern in [
    os.path.join(os.environ.get("LOCALAPPDATA",""), "npm", "node_modules", "agent-browser", "bin", "agent-browser-win32-x64.exe"),
    os.path.join(os.environ.get("APPDATA",""), "npm", "node_modules", "agent-browser", "bin", "agent-browser-win32-x64.exe"),
]:
    if os.path.exists(pattern):
        AGENT_BROWSER_EXE = pattern
        break
if not AGENT_BROWSER_EXE:
    # 搜索 node_modules
    for root in [os.environ.get("APPDATA",""), os.environ.get("LOCALAPPDATA","")]:
        match = glob.glob(os.path.join(root, "npm", "node_modules", "agent-browser", "bin", "*.exe"))
        if match:
            AGENT_BROWSER_EXE = match[0]
            break
if not AGENT_BROWSER_EXE:
    print("[ERROR] agent-browser 未找到，请先运行: npm install -g agent-browser && agent-browser install")
    sys.exit(1)

HTML_FILE = sys.argv[1] if len(sys.argv) > 1 else None
TITLE_ARG = sys.argv[2] if len(sys.argv) > 2 else None
WAIT_LOGIN = 90

WECHAT_URL = "https://mp.weixin.qq.com"
EDITOR_URL = "https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit_v2&action=edit&type=10"

def run(cmd, wait=2):
    """执行 agent-browser 命令"""
    args = cmd.split()
    result = subprocess.run(
        [AGENT_BROWSER_EXE] + args,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        shell=False
    )
    time.sleep(wait)
    return result.stdout + result.stderr

def snapshot():
    return run("snapshot", wait=1)

def eval_js(js_code):
    """通过 agent-browser 执行 JS 代码"""
    return run(f'eval "{js_code}"', wait=2)

# ---- 前置检查 ----
if not HTML_FILE:
    print("用法: python publish.py <HTML文件路径> [标题]")
    sys.exit(1)

if not os.path.exists(HTML_FILE):
    print(f"[ERROR] 文件不存在: {HTML_FILE}")
    sys.exit(1)

with open(HTML_FILE, "r", encoding="utf-8") as f:
    html_content = f.read()

# 提取标题
title = TITLE_ARG
if not title:
    m = re.search(r'<h1[^>]*>(.*?)</h1>', html_content, re.DOTALL)
    if m:
        title = re.sub(r'<[^>]+>', '', m.group(1)).strip()
    else:
        title = "未命名文章"

# 提取正文（body 内容）
body = html_content
m = re.search(r'<body[^>]*>(.*?)</body>', html_content, re.DOTALL)
if m:
    body = m.group(1).strip()
# 去掉 script/style
body = re.sub(r'<script[^>]*>.*?</script>', '', body, flags=re.DOTALL)
body = re.sub(r'<style[^>]*>.*?</style>', '', body, flags=re.DOTALL)

print("")
print("=" * 46)
print("  微信公众号草稿发布工具")
print("=" * 46)
print(f"  文件: {HTML_FILE}")
print(f"  标题: {title}")
print("")

# ---- 步骤1: 打开后台 ----
print("[1/6] 打开微信公众号后台...")
run(f'open {WECHAT_URL}', wait=3)

# ---- 步骤2: 扫码登录 ----
print("[2/6] 等待扫码登录（用微信扫码确认）...")
logged_in = False

for i in range(0, WAIT_LOGIN, 5):
    time.sleep(5)
    snap = snapshot()
    if any(k in snap for k in ["新的创作", "图文消息", "素材管理", "发表", "首页", "功能面板", "草稿箱"]):
        logged_in = True
        print("  ✓ 登录成功！")
        break
    if i > 0 and i % 25 == 0:
        print(f"  等待中... 请在微信中点击确认 ({i+5}s)")

if not logged_in:
    print("[ERROR] 登录超时。请确保二维码可见且扫码后已确认。")
    sys.exit(1)

# ---- 步骤3: 进入编辑页 ----
print("[3/6] 进入图文编辑页...")
run(f'open "{EDITOR_URL}"', wait=5)
run(f'screenshot "{tempfile.gettempdir()}\\wechat_step1.png"', wait=1)

# ---- 步骤4: 填标题 ----
print(f'[4/6] 填入标题: "{title}"')

title_js = f"""(function(){{
    var t = '{title.replace("'", "\\'")}';
    var el = document.querySelector('input[id=title]') ||
             document.querySelector('input[name=title]') ||
             document.querySelector('#title') ||
             document.querySelector('.weui-desktop-editor-article-title input');
    if(el){{el.focus();el.value=t;el.dispatchEvent(new Event('input',{{bubbles:true}}));el.dispatchEvent(new Event('change',{{bubbles:true}}));return 'TITLE_OK';}}
    return 'TITLE_NOT_FOUND';
}})()"""

run(f'eval "{title_js}"', wait=2)

# ---- 步骤5: 粘贴内容 ----
print("[5/6] 粘贴文章内容...")

# 点击激活编辑器 iframe
focus_js = """(function(){
    var iframe = document.querySelector('#edui1_iframeholder iframe') ||
                 document.querySelector('iframe[id*=ueditor]') ||
                 document.querySelector('.edit_area iframe');
    if(iframe){{iframe.click();return 'iframe_ok';}}
    var ed = document.querySelector('[contenteditable]');
    if(ed){{ed.click();return 'contenteditable_ok';}}
    return 'nothing_clickable';
})()"""
run(f'eval "{focus_js}"', wait=2)

# Ctrl+A 全选，Ctrl+V 粘贴
run("press Control+a", wait=1)
run("press Control+v", wait=3)

run(f'screenshot "{tempfile.gettempdir()}\\wechat_step2.png"', wait=1)

# 备用: JS 直接注入 body.innerHTML
# 先把 body 内容写到临时文件，避免引号问题
inject_js_file = os.path.join(tempfile.gettempdir(), "wechat_inject.js")
# 转义单引号
body_escaped = body.replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "")
# 限制长度，避免 JS 字符串过长
if len(body_escaped) > 8000:
    body_escaped = body_escaped[:8000] + "...[内容过长已截断]"

inject_js = f"""(function(){{
    var selectors = ['#edui1_iframeholder iframe','iframe[id*=ueditor]','.edit_area iframe'];
    for(var i=0;i<selectors.length;i++){{
        try{{
            var iframe = document.querySelector(selectors[i]);
            if(iframe && iframe.contentDocument && iframe.contentDocument.body){{
                iframe.contentDocument.body.innerHTML = '{body_escaped}';
                return 'JS_INJECT_OK: '+selectors[i];
            }}
        }}catch(e){{}}
    }}
    var ed = document.querySelector('[contenteditable]');
    if(ed){{ed.innerHTML = '{body_escaped}';return 'JS_INJECT: contenteditable';}}
    return 'JS_INJECT_FAILED';
}})()"""

result = run(f'eval "{inject_js}"', wait=3)
print(f"  JS注入: {result.strip()}")
run(f'screenshot "{tempfile.gettempdir()}\\wechat_step3.png"', wait=1)

# ---- 步骤6: 保存草稿 ----
print("[6/6] 保存到草稿箱...")

save_js = """(function(){
    var els = document.querySelectorAll('button, a, [role=button]');
    for(var i=0;i<els.length;i++){
        var t = (els[i].innerText||'').trim();
        if(t.indexOf('保存')>-1||t.indexOf('存草稿')>-1||t.indexOf('保存到')>-1||t.indexOf('存为草稿')>-1){
            els[i].click();
            return 'SAVED: '+t;
        }
    }
    return 'SAVE_NOT_FOUND';
})()"""
save_result = run(f'eval "{save_js}"', wait=4)
print(f"  {save_result.strip()}")

run(f'screenshot "{tempfile.gettempdir()}\\wechat_final.png"', wait=2)

# ---- 结果 ----
final_snap = snapshot()
print("")
if any(k in final_snap for k in ["保存成功", "已保存", "草稿保存成功", "操作成功"]):
    print("✅ 成功！文章已保存到草稿箱")
else:
    print("⚠️  请在浏览器中手动确认是否保存成功")
    print(f"   截图: {tempfile.gettempdir()}\\wechat_final.png")

print("")
print("=" * 46)
print(f"  截图: {tempfile.gettempdir()}\\wechat_step*.png")
print("=" * 46)

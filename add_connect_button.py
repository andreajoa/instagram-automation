with open('automation.py', 'r') as f:
    content = f.read()

# Find and replace the dashboard HTML section
old_section = '''<div class="row">Status: <strong class="ok">online</strong></div>
                <div class="row">Instagram: <strong class="{connected_class}">{connected_label}</strong></div>'''

new_section = '''<div class="row">Status: <strong class="ok">online</strong></div>
                <div class="row">Instagram: <strong class="{connected_class}">{connected_label}</strong></div>
                <div class="row" style="margin-top: 16px;">
                    <a href="/auth/instagram" style="display:inline-block;padding:10px 20px;background:#0095f6;color:white;text-decoration:none;border-radius:4px;font-weight:bold;">Conectar conta Instagram</a>
                </div>'''

if old_section in content:
    content = content.replace(old_section, new_section)
    with open('automation.py', 'w') as f:
        f.write(content)
    print("✅ Added 'Conectar conta' button to dashboard")
else:
    print("❌ Could not find section to update")

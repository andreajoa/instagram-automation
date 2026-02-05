import re

with open('automation.py', 'r') as f:
    content = f.read()

# Find and replace the @app.get("/webhook") section
old_webhook = '''@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = None, hub_challenge: str = None, hub_verify_token: str = None
):
    verify_token = os.getenv("VERIFY_TOKEN", "").strip()
    if hub_mode == "subscribe" and hub_verify_token == verify_token and hub_challenge:
        return PlainTextResponse(hub_challenge)
    raise HTTPException(status_code=403, detail="Token de verificação inválido")'''

new_webhook = '''@app.get("/webhook")
async def verify_webhook(
    request: Request,
    hub_mode: str = None,
    hub_challenge: str = None, 
    hub_verify_token: str = None
):
    """Meta webhook verification - receives query params with dots in names"""
    # Get params with dots (hub.mode, hub.challenge, hub.verify_token)
    params = dict(request.query_params)
    hub_mode = params.get("hub.mode") or hub_mode
    hub_challenge = params.get("hub.challenge") or hub_challenge
    hub_verify_token = params.get("hub.verify_token") or hub_verify_token
    
    verify_token = os.getenv("VERIFY_TOKEN", "").strip()
    
    print(f"🔍 Webhook verification attempt:")
    print(f"   hub.mode = {hub_mode}")
    print(f"   hub.verify_token = {hub_verify_token}")
    print(f"   expected_token = {verify_token}")
    print(f"   hub.challenge = {hub_challenge}")
    
    if hub_mode == "subscribe" and hub_verify_token == verify_token and hub_challenge:
        print("✅ Webhook verification SUCCESS")
        return PlainTextResponse(hub_challenge)
    
    print("❌ Webhook verification FAILED")
    raise HTTPException(status_code=403, detail="Token de verificação inválido")'''

# Replace
content = content.replace(old_webhook, new_webhook)

with open('automation.py', 'w') as f:
    f.write(content)

print("✅ Fixed webhook handler in automation.py")

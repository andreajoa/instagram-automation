"""
Instagram Token Generator - Web Interface
Run this to get your access token through OAuth
"""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
import os
import secrets
import urllib.parse
import requests
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Instagram Token Generator")

# Store state temporarily
oauth_state = {"state": None, "token": None, "ig_user_id": None}


@app.get("/", response_class=HTMLResponse)
async def home():
    """Home page with instructions"""
    return """
    <html>
        <head>
            <title>Instagram Token Generator</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    max-width: 800px;
                    margin: 50px auto;
                    padding: 20px;
                    background: #f5f5f5;
                }
                .container {
                    background: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }
                h1 { color: #E1306C; }
                .btn {
                    display: inline-block;
                    background: #E1306C;
                    color: white;
                    padding: 15px 30px;
                    text-decoration: none;
                    border-radius: 5px;
                    margin: 20px 0;
                    font-size: 18px;
                }
                .btn:hover { background: #C13584; }
                .step {
                    background: #f9f9f9;
                    padding: 15px;
                    margin: 10px 0;
                    border-left: 4px solid #E1306C;
                }
                .token-box {
                    background: #f0f0f0;
                    padding: 15px;
                    border-radius: 5px;
                    font-family: monospace;
                    word-break: break-all;
                    margin: 20px 0;
                }
                .success { color: #00C853; }
                .error { color: #D32F2F; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🚀 Instagram Token Generator</h1>
                <p><strong>Account:</strong> @vastarastore</p>
                
                <h2>📋 Prerequisites</h2>
                <div class="step">
                    <strong>1.</strong> Instagram must be a <strong>Business or Creator</strong> account
                </div>
                <div class="step">
                    <strong>2.</strong> Connected to a Facebook Page
                </div>
                <div class="step">
                    <strong>3.</strong> Facebook Page must be added to Meta App (ID: 811638708595161)
                </div>
                
                <h2>🔐 Generate Token</h2>
                <p>Click the button below to authorize the app and get your access token:</p>
                
                <a href="/auth/start" class="btn">🔑 Connect Instagram Account</a>
                
                <h2>⚠️ Important Notes</h2>
                <ul>
                    <li>You'll be redirected to Facebook to authorize</li>
                    <li>Make sure you're logged into the Facebook account that manages @vastarastore</li>
                    <li>Grant ALL permissions when asked</li>
                    <li>After authorization, you'll be redirected back here with your token</li>
                </ul>
                
                <hr>
                <p style="color: #666; font-size: 14px;">
                    <strong>Need help?</strong> Check TOKEN_SETUP_GUIDE.md or contact support.
                </p>
            </div>
        </body>
    </html>
    """


@app.get("/auth/start")
async def start_oauth():
    """Start OAuth flow"""
    app_id = os.getenv("META_APP_ID", "811638708595161")
    redirect_uri = "http://localhost:8000/auth/callback"
    
    state = secrets.token_urlsafe(16)
    oauth_state["state"] = state
    
    params = {
        "client_id": app_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": ",".join([
            "instagram_basic",
            "instagram_manage_messages",
            "instagram_manage_comments",
            "pages_show_list",
            "pages_read_engagement",
            "pages_manage_metadata",
        ]),
        "state": state,
    }
    
    auth_url = "https://www.facebook.com/v19.0/dialog/oauth?" + urllib.parse.urlencode(params)
    return RedirectResponse(url=auth_url)


@app.get("/auth/callback")
async def oauth_callback(code: str = None, state: str = None, error: str = None):
    """Handle OAuth callback"""
    
    if error:
        return HTMLResponse(f"""
        <html>
            <head><title>Error</title></head>
            <body style="font-family: Arial; max-width: 800px; margin: 50px auto; padding: 20px;">
                <h1 style="color: #D32F2F;">❌ Authorization Failed</h1>
                <p><strong>Error:</strong> {error}</p>
                <p>Please try again or check your app permissions.</p>
                <a href="/" style="color: #E1306C;">← Go Back</a>
            </body>
        </html>
        """)
    
    if not code or not state or state != oauth_state["state"]:
        return HTMLResponse("""
        <html>
            <head><title>Error</title></head>
            <body style="font-family: Arial; max-width: 800px; margin: 50px auto; padding: 20px;">
                <h1 style="color: #D32F2F;">❌ Invalid Request</h1>
                <p>State mismatch or missing code. Please try again.</p>
                <a href="/" style="color: #E1306C;">← Go Back</a>
            </body>
        </html>
        """)
    
    try:
        # Exchange code for token
        app_id = os.getenv("META_APP_ID", "811638708595161")
        app_secret = os.getenv("META_APP_SECRET", "138c72df8c5cbfc73bab434794a19a2d")
        redirect_uri = "http://localhost:8000/auth/callback"
        
        token_response = requests.get(
            "https://graph.facebook.com/v19.0/oauth/access_token",
            params={
                "client_id": app_id,
                "client_secret": app_secret,
                "redirect_uri": redirect_uri,
                "code": code,
            },
            timeout=30
        )
        token_data = token_response.json()
        
        if "error" in token_data:
            raise Exception(token_data["error"].get("message", "Unknown error"))
        
        access_token = token_data["access_token"]
        
        # Get Instagram Business Account
        pages_response = requests.get(
            "https://graph.facebook.com/v19.0/me/accounts",
            params={
                "fields": "instagram_business_account,access_token,name",
                "access_token": access_token
            },
            timeout=30
        )
        pages_data = pages_response.json()
        
        if "error" in pages_data:
            raise Exception(pages_data["error"].get("message", "No pages found"))
        
        # Find Instagram Business Account
        ig_user_id = None
        page_token = None
        page_name = None
        
        for page in pages_data.get("data", []):
            ig_account = page.get("instagram_business_account")
            if ig_account:
                ig_user_id = ig_account["id"]
                page_token = page["access_token"]
                page_name = page["name"]
                break
        
        if not ig_user_id or not page_token:
            raise Exception("No Instagram Business Account found on any page")
        
        # Save to state
        oauth_state["token"] = page_token
        oauth_state["ig_user_id"] = ig_user_id
        
        # Update .env file
        env_lines = []
        with open(".env", "r") as f:
            for line in f:
                if line.startswith("IG_ACCESS_TOKEN="):
                    env_lines.append(f"IG_ACCESS_TOKEN={page_token}\n")
                elif line.startswith("IG_USER_ID="):
                    env_lines.append(f"IG_USER_ID={ig_user_id}\n")
                else:
                    env_lines.append(line)
        
        with open(".env", "w") as f:
            f.writelines(env_lines)
        
        return HTMLResponse(f"""
        <html>
            <head>
                <title>Success!</title>
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        max-width: 800px;
                        margin: 50px auto;
                        padding: 20px;
                        background: #f5f5f5;
                    }}
                    .container {{
                        background: white;
                        padding: 30px;
                        border-radius: 10px;
                        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    }}
                    .success {{ color: #00C853; }}
                    .token-box {{
                        background: #f0f0f0;
                        padding: 15px;
                        border-radius: 5px;
                        font-family: monospace;
                        word-break: break-all;
                        margin: 20px 0;
                        font-size: 12px;
                    }}
                    .btn {{
                        display: inline-block;
                        background: #00C853;
                        color: white;
                        padding: 15px 30px;
                        text-decoration: none;
                        border-radius: 5px;
                        margin: 20px 10px 20px 0;
                    }}
                    .step {{
                        background: #f9f9f9;
                        padding: 15px;
                        margin: 10px 0;
                        border-left: 4px solid #00C853;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1 class="success">✅ Success! Instagram Connected</h1>
                    
                    <div class="step">
                        <strong>Page:</strong> {page_name}
                    </div>
                    <div class="step">
                        <strong>Instagram User ID:</strong> {ig_user_id}
                    </div>
                    
                    <h2>🔑 Access Token (Page Token)</h2>
                    <div class="token-box">{page_token}</div>
                    
                    <h2>✅ Configuration Updated</h2>
                    <p>Your <code>.env</code> file has been automatically updated with:</p>
                    <ul>
                        <li><strong>IG_ACCESS_TOKEN:</strong> {page_token[:20]}...{page_token[-10:]}</li>
                        <li><strong>IG_USER_ID:</strong> {ig_user_id}</li>
                    </ul>
                    
                    <h2>🚀 Next Steps</h2>
                    <div class="step">
                        <strong>1.</strong> Run verification:
                        <code>python3 setup_instagram.py</code>
                    </div>
                    <div class="step">
                        <strong>2.</strong> Start automation:
                        <code>python3 instagram_engagement.py</code>
                    </div>
                    <div class="step">
                        <strong>3.</strong> Monitor activity and enjoy! 🎉
                    </div>
                    
                    <a href="/" class="btn">← Back to Home</a>
                    
                    <hr>
                    <p style="color: #666; font-size: 14px;">
                        <strong>⚠️ Keep your token secure!</strong> Never share it or commit it to git.
                    </p>
                </div>
            </body>
        </html>
        """)
    
    except Exception as e:
        return HTMLResponse(f"""
        <html>
            <head><title>Error</title></head>
            <body style="font-family: Arial; max-width: 800px; margin: 50px auto; padding: 20px;">
                <h1 style="color: #D32F2F;">❌ Error</h1>
                <p><strong>Error:</strong> {str(e)}</p>
                <p>Please check:</p>
                <ul>
                    <li>Instagram account is Business/Creator</li>
                    <li>Connected to a Facebook Page</li>
                    <li>Page is added to your Meta App</li>
                    <li>App has correct permissions</li>
                </ul>
                <a href="/" style="color: #E1306C;">← Go Back</a>
            </body>
        </html>
        """)


if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*60)
    print("🚀 INSTAGRAM TOKEN GENERATOR")
    print("="*60)
    print("\n📱 Account: @vastarastore")
    print("🌐 Open in browser: http://localhost:8000")
    print("\n⚠️  Make sure you're logged into Facebook with the account")
    print("    that manages @vastarastore before clicking 'Connect'")
    print("\n" + "="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")

"""
Instagram Setup Script
Gets your Instagram User ID and verifies your access token
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

def get_instagram_user_id():
    """Get Instagram User ID from access token"""
    access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    
    if not access_token:
        print("❌ Error: IG_ACCESS_TOKEN not found in .env")
        return None
    
    print("🔍 Fetching Instagram User ID...")
    print(f"📝 Using token: {access_token[:20]}...{access_token[-10:]}")
    
    try:
        # First, try to get pages
        print("\n1️⃣ Getting Facebook Pages...")
        response = requests.get(
            "https://graph.facebook.com/v19.0/me/accounts",
            params={
                "fields": "id,name,instagram_business_account,access_token",
                "access_token": access_token
            },
            timeout=30
        )
        
        print(f"Response Status: {response.status_code}")
        data = response.json()
        
        if "error" in data:
            print(f"❌ Error: {data['error'].get('message', 'Unknown error')}")
            print(f"   Error Code: {data['error'].get('code', 'N/A')}")
            print(f"   Error Type: {data['error'].get('type', 'N/A')}")
            
            # Token might be user token, try to get IG account directly
            print("\n2️⃣ Trying alternative method...")
            response2 = requests.get(
                "https://graph.facebook.com/v19.0/me",
                params={
                    "fields": "id,name",
                    "access_token": access_token
                },
                timeout=30
            )
            
            data2 = response2.json()
            print(f"User Data: {data2}")
            
            if "error" not in data2:
                print("\n✅ Token is valid!")
                print(f"   User ID: {data2.get('id')}")
                print(f"   Name: {data2.get('name')}")
                
                print("\n📝 To get Instagram Business Account:")
                print("   1. Go to https://developers.facebook.com/apps/811638708595161/settings/basic/")
                print("   2. Click 'Add Platform' and select 'Website'")
                print("   3. Go to Instagram Graph API settings")
                print("   4. Make sure your Instagram account is connected")
                print("   5. Generate a new Page Access Token")
            
            return None
        
        print(f"\n✅ Found {len(data.get('data', []))} Facebook Page(s)")
        
        # Look for Instagram Business Account
        for page in data.get("data", []):
            print(f"\n📄 Page: {page.get('name')}")
            print(f"   Page ID: {page.get('id')}")
            
            ig_account = page.get("instagram_business_account")
            if ig_account:
                ig_user_id = ig_account.get("id")
                page_access_token = page.get("access_token")
                
                print(f"   ✅ Instagram Business Account Found!")
                print(f"   Instagram User ID: {ig_user_id}")
                
                # Update .env file
                print(f"\n💾 Updating .env file...")
                
                env_content = []
                with open(".env", "r") as f:
                    for line in f:
                        if line.startswith("IG_USER_ID="):
                            env_content.append(f"IG_USER_ID={ig_user_id}\n")
                        elif line.startswith("IG_ACCESS_TOKEN="):
                            # Use page access token for better permissions
                            env_content.append(f"IG_ACCESS_TOKEN={page_access_token}\n")
                        else:
                            env_content.append(line)
                
                with open(".env", "w") as f:
                    f.writelines(env_content)
                
                print(f"✅ Updated .env with:")
                print(f"   IG_USER_ID={ig_user_id}")
                print(f"   IG_ACCESS_TOKEN={page_access_token[:20]}...{page_access_token[-10:]}")
                
                return ig_user_id
            else:
                print(f"   ⚠️ No Instagram Business Account connected to this page")
        
        print("\n❌ No Instagram Business Account found on any page")
        print("\n📝 To connect Instagram:")
        print("   1. Go to https://business.facebook.com/")
        print("   2. Select your business")
        print("   3. Go to 'Instagram accounts'")
        print("   4. Connect your @vastarastore account")
        print("   5. Run this script again")
        
        return None
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def verify_instagram_permissions():
    """Verify that the token has correct permissions"""
    access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    
    print("\n🔐 Verifying token permissions...")
    
    try:
        response = requests.get(
            "https://graph.facebook.com/v19.0/me/permissions",
            params={"access_token": access_token},
            timeout=30
        )
        
        data = response.json()
        
        if "error" in data:
            print(f"❌ Error: {data['error'].get('message')}")
            return False
        
        permissions = {p["permission"]: p["status"] for p in data.get("data", [])}
        
        required_permissions = [
            "instagram_basic",
            "instagram_manage_messages",
            "instagram_manage_comments",
            "pages_show_list",
            "pages_read_engagement"
        ]
        
        print("\n📋 Permission Status:")
        all_granted = True
        for perm in required_permissions:
            status = permissions.get(perm, "missing")
            icon = "✅" if status == "granted" else "❌"
            print(f"   {icon} {perm}: {status}")
            if status != "granted":
                all_granted = False
        
        if all_granted:
            print("\n✅ All required permissions granted!")
        else:
            print("\n⚠️ Some permissions are missing")
            print("   Go to: https://developers.facebook.com/apps/811638708595161/")
            print("   And add the missing permissions")
        
        return all_granted
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    print("="*60)
    print("🚀 INSTAGRAM SETUP - @vastarastore")
    print("="*60)
    
    ig_user_id = get_instagram_user_id()
    
    if ig_user_id:
        verify_instagram_permissions()
        print("\n" + "="*60)
        print("✅ SETUP COMPLETE!")
        print("="*60)
        print("\n📝 Next steps:")
        print("   1. Run: python instagram_engagement.py")
        print("   2. The bot will automatically:")
        print("      - Respond to DMs")
        print("      - Reply to comments")
        print("      - Like mentions")
        print("      - Auto-engage with followers")
        print("\n⚠️  IMPORTANT: Keep this script running 24/7")
        print("   Consider using: screen, tmux, or pm2")
    else:
        print("\n" + "="*60)
        print("⚠️  SETUP INCOMPLETE")
        print("="*60)
        print("\nPlease follow the instructions above to:")
        print("   1. Connect Instagram Business Account")
        print("   2. Get proper access token")
        print("   3. Run this script again")

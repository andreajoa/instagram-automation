#!/usr/bin/env python3
"""
Quick token updater
Run this after getting your token from Graph API Explorer
"""

import os

print("\n" + "="*60)
print("🔑 TOKEN UPDATER")
print("="*60 + "\n")

print("Paste your PAGE access token:")
token = input("> ").strip()

print("\nPaste your Instagram User ID:")
user_id = input("> ").strip()

if not token or not user_id:
    print("\n❌ Both token and user ID are required!")
    exit(1)

# Update .env file
env_lines = []
updated = False

if os.path.exists(".env"):
    with open(".env", "r") as f:
        for line in f:
            if line.startswith("IG_ACCESS_TOKEN="):
                env_lines.append(f"IG_ACCESS_TOKEN={token}\n")
                updated = True
            elif line.startswith("IG_USER_ID="):
                env_lines.append(f"IG_USER_ID={user_id}\n")
            else:
                env_lines.append(line)
    
    with open(".env", "w") as f:
        f.writelines(env_lines)
    
    print("\n✅ Updated .env file!")
    print(f"   Token: {token[:20]}...{token[-10:]}")
    print(f"   User ID: {user_id}")
    
    print("\n🚀 Next step:")
    print("   python3 setup_instagram.py")
else:
    print("\n❌ .env file not found!")
    exit(1)

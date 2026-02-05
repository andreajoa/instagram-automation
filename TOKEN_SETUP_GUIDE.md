# 🚀 Instagram Access Token Setup Guide for @vastarastore

## ⚠️ Your Current Token is Invalid/Expired

The token you provided is no longer valid. You need to generate a new one.

---

## 📋 Step-by-Step: Get a New Access Token

### Option 1: Use Graph API Explorer (Recommended - Quick & Easy)

1. **Go to Graph API Explorer**
   - URL: https://developers.facebook.com/tools/explorer/
   - Make sure you're logged into the Facebook account connected to @vastarastore

2. **Select Your App**
   - In the top right, click the app dropdown
   - Select: "APP AGENT INSTAGRAM" (ID: 811638708595161)

3. **Select Permissions**
   - Click "Generate Access Token" button
   - Make sure these permissions are selected:
     - ✅ instagram_basic
     - ✅ instagram_manage_messages
     - ✅ instagram_manage_comments
     - ✅ instagram_manage_insights
     - ✅ pages_show_list
     - ✅ pages_read_engagement
     - ✅ pages_manage_metadata
   - Click "Generate Access Token"

4. **Get Page Access Token (IMPORTANT!)**
   - After generating the user token, you need a PAGE token
   - In the Graph API Explorer, make this request:
     ```
     GET /me/accounts?fields=name,access_token,instagram_business_account
     ```
   - Look for your Facebook Page in the response
   - Find the `instagram_business_account` object
   - Copy BOTH:
     - Page `access_token` (this is what you need!)
     - Instagram `id` (this is your IG_USER_ID)

5. **Update Your .env File**
   - Replace `IG_ACCESS_TOKEN=` with the PAGE access token
   - Replace `IG_USER_ID=` with the Instagram ID

---

### Option 2: Use Access Token Debugger (To Check Current Token)

1. **Go to Access Token Debugger**
   - URL: https://developers.facebook.com/tools/debug/accesstoken/
   
2. **Paste Your Token**
   - Paste your current token
   - It will show you:
     - ❌ If it's expired
     - ❌ If permissions are missing
     - ✅ When it expires
     - ✅ What permissions it has

3. **Extend Token Expiration (if valid)**
   - User tokens expire in ~60 days
   - Page tokens can be permanent
   - Click "Extend Access Token" to get a longer-lived token

---

### Option 3: OAuth Flow (Most Secure - For Production)

Your app is already configured with OAuth. To use it:

1. **Start Your Server**
   ```bash
   cd ~/Desktop/instagram-automation
   python3 automation.py
   ```

2. **Open Browser**
   ```
   http://localhost:10000/auth/instagram
   ```

3. **Authorize**
   - You'll be redirected to Facebook
   - Login with the account that manages @vastarastore
   - Grant all permissions
   - You'll be redirected back to your app
   - Token will be automatically saved!

4. **Check Dashboard**
   ```
   http://localhost:10000/dashboard
   ```
   - Should show "conectado" (connected)

---

## 🔑 What Each Token Type Does

| Token Type | Lifespan | Use Case |
|------------|----------|----------|
| **User Access Token** | ~60 days | Getting pages, initial setup |
| **Page Access Token** | Can be permanent | Instagram API calls (THIS IS WHAT YOU NEED) |
| **Long-Lived Token** | ~60 days | Extended user token |

---

## ⚠️ Common Issues & Solutions

### Issue 1: "Invalid OAuth access token"
**Solution:** Token is expired. Generate a new one using Option 1 above.

### Issue 2: "Instagram account not connected"
**Solution:** 
1. Go to https://business.facebook.com/
2. Select your business
3. Go to "Instagram accounts" 
4. Connect @vastarastore
5. Make sure it's set as a "Business Account"

### Issue 3: "Permissions not granted"
**Solution:**
1. Go to https://developers.facebook.com/apps/811638708595161/permissions/review/
2. Check that all Instagram permissions are approved
3. If not approved, submit for review (can take 1-7 days)

### Issue 4: "Cannot parse access token"
**Solution:** Token format is wrong. Make sure you're using:
- **PAGE access token** (not user token)
- No extra spaces or characters
- Full token (they're usually 200+ characters)

---

## 🧪 Test Your Setup

After updating .env, run:

```bash
cd ~/Desktop/instagram-automation
python3 setup_instagram.py
```

You should see:
```
✅ Instagram Business Account Found!
   Instagram User ID: [YOUR_ID]
✅ All required permissions granted!
✅ SETUP COMPLETE!
```

---

## 📞 Still Having Issues?

If you're still stuck, I can help you debug. Just tell me:

1. Did you complete Graph API Explorer steps?
2. What does the Access Token Debugger say?
3. Is @vastarastore definitely connected to a Facebook Page?
4. Is the Facebook Page connected to your Meta App?

---

## 🚀 Once Setup is Complete

You'll be able to run:

```bash
# Start engagement automation
python3 instagram_engagement.py
```

This will automatically:
- ✅ Respond to DMs
- ✅ Reply to comments on your posts
- ✅ Like posts where you're mentioned
- ✅ Auto-engage with followers

---

**Need help?** Let me know which option you want to try, and I'll guide you through it! 🎯

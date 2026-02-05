# 🤖 Instagram Engagement Automation Bot

**Account:** @vastarastore  
**Purpose:** Auto-respond to DMs, comments, mentions + auto-like/comment on posts  
**AI Engine:** GLM-4.7 (optional) + Rule-based fallbacks  
**API:** Instagram Graph API (Official)

---

## 📁 Project Structure

```
instagram-automation/
├── automation.py                  # Main webhook bot (DM responses)
├── instagram_engagement.py        # NEW: Engagement automation
├── setup_instagram.py             # Setup & verification script
├── TOKEN_SETUP_GUIDE.md           # How to get access token
├── .env                           # Configuration (DO NOT COMMIT)
├── requirements.txt               # Python dependencies
└── session_*.json                 # Instagram session files
```

---

## 🚀 Quick Start

### 1. **Get Access Token** (REQUIRED FIRST)
```bash
# Read the guide
open TOKEN_SETUP_GUIDE.md

# Or follow these steps:
# 1. Go to: https://developers.facebook.com/tools/explorer/
# 2. Select app: "APP AGENT INSTAGRAM" (811638708595161)
# 3. Generate token with permissions:
#    - instagram_basic
#    - instagram_manage_messages
#    - instagram_manage_comments
#    - pages_show_list
#    - pages_read_engagement
# 4. Get PAGE access token (not user token!)
# 5. Update .env file
```

### 2. **Verify Setup**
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

### 3. **Start Automation**

#### Option A: Engagement Bot (NEW - Recommended)
```bash
# Responds to DMs, comments, mentions + auto-likes
python3 instagram_engagement.py
```

#### Option B: Webhook Bot (Original)
```bash
# Only responds to DMs via webhook
python3 automation.py
```

---

## ⚙️ Configuration (.env)

```bash
# Instagram Account
IG_USERNAME=vastarastore
IG_PASSWORD=Joalalmeida25

# Meta/Facebook App
META_APP_ID=811638708595161
META_APP_SECRET=138c72df8c5cbfc73bab434794a19a2d
META_REDIRECT_URI=https://your-domain.com/auth/instagram/callback

# Instagram Graph API
IG_ACCESS_TOKEN=YOUR_PAGE_ACCESS_TOKEN_HERE
IG_USER_ID=YOUR_INSTAGRAM_USER_ID_HERE
VERIFY_TOKEN=my_secure_verify_token_2024
GRAPH_API_VERSION=v19.0

# AI Response (Optional - Leave blank for rule-based)
GLM_API_KEY=
GLM_API_URL=https://open.bigmodel.cn/api/paas/v4/chat/completions
GLM_MODEL=glm-4.7

# Rate Limiting (to avoid bans)
MAX_MESSAGES_PER_HOUR_PER_LEAD=30
MESSAGES_PER_DAY=50
MIN_DELAY_SECONDS=120
MAX_DELAY_SECONDS=300

# Business Settings
CALENDAR_LINK=
PRICING_HINT=Tenho opções de R$X até R$Y.
ESCALATION_WEBHOOK_URL=
```

---

## 🎯 Features

### ✅ Current Features

| Feature | Status | Script |
|---------|--------|--------|
| **Respond to DMs** | ✅ Working | `automation.py` or `instagram_engagement.py` |
| **Reply to Comments** | ✅ NEW | `instagram_engagement.py` |
| **Like Mentions** | ✅ NEW | `instagram_engagement.py` |
| **Auto-like Posts** | ✅ NEW | `instagram_engagement.py` |
| **AI Responses (GLM)** | ✅ Optional | Both scripts |
| **Rate Limiting** | ✅ Safe | Both scripts |
| **Human-like Delays** | ✅ Random | Both scripts |
| **Activity Logging** | ✅ Tracked | `instagram_engagement.py` |

### 🔜 Planned Features

- [ ] Auto-follow back
- [ ] Story reactions
- [ ] Scheduled posts
- [ ] Analytics dashboard
- [ ] Multi-account support

---

## 📊 How It Works

### Engagement Automation Flow

```
┌─────────────────────────────────────┐
│  Every 15 Minutes                   │
└─────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────┐
│  1. Check for New DMs               │
│     - Fetch unread conversations    │
│     - Generate AI/rule response     │
│     - Send reply (with delay)       │
└─────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────┐
│  2. Check for New Comments          │
│     - Get your recent posts         │
│     - Find unanswered comments      │
│     - Reply to each (with delay)    │
└─────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────┐
│  3. Check for Mentions              │
│     - Find posts you're tagged in   │
│     - Like each post (with delay)   │
│     - Optional: comment thanking    │
└─────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────┐
│  4. Activity Report                 │
│     - Show stats (likes/comments)   │
│     - Log all actions               │
│     - Check rate limits             │
└─────────────────────────────────────┘
          │
          ▼
    Wait 15 min → Repeat
```

---

## 🛡️ Rate Limiting & Safety

### Built-in Protections

| Action | Limit | Why |
|--------|-------|-----|
| **Likes** | 30/hour | Avoid Instagram spam detection |
| **Comments** | 15/hour | Lower limit for comments |
| **DMs** | 30/hour | Prevent message blocking |
| **Delays** | 60-180s | Random delays look human |

### Instagram's Limits (Don't Exceed!)

- **Follows:** 200/day
- **Likes:** 1000/day
- **Comments:** 180/day
- **DMs:** 50-100/day (varies)

**⚠️ Exceeding limits = temporary action blocks or account suspension**

---

## 🧪 Testing

### Test Individual Functions

```python
# Test DM sending
from instagram_engagement import InstagramEngagement, EngagementConfig
import os

config = EngagementConfig(
    access_token=os.getenv("IG_ACCESS_TOKEN"),
    ig_user_id=os.getenv("IG_USER_ID")
)

engagement = InstagramEngagement(config)

# Get conversations
convos = engagement.get_conversations()
print(f"Found {len(convos)} conversations")

# Get your posts
posts = engagement.get_user_media(limit=5)
print(f"Found {len(posts)} recent posts")
```

---

## 📈 Monitoring

### Check Activity Log

```python
# Inside instagram_engagement.py, the bot logs every action:
{
    "action": "like",
    "timestamp": 1674567890.123,
    "datetime": "2024-01-24T12:34:50"
}
```

### View Stats

```bash
# While bot is running, you'll see:
📊 Activity Report:
   Last Hour: {'likes': 5, 'comments': 2, 'dms': 3}
   Last 24h: {'likes': 45, 'comments': 18, 'dms': 27}
   Total Actions: 245
```

---

## 🐛 Troubleshooting

### Issue: "Invalid OAuth access token"
**Solution:** Token expired. Follow `TOKEN_SETUP_GUIDE.md`

### Issue: "Rate limit reached"
**Solution:** Bot automatically handles this. Just wait.

### Issue: "Permission denied"
**Solution:** 
```bash
python3 setup_instagram.py
# Check which permissions are missing
# Grant them in Facebook App settings
```

### Issue: Bot not responding
**Check:**
1. Is the bot running? (`ps aux | grep instagram`)
2. Is token valid? (run `setup_instagram.py`)
3. Are permissions granted? (check dashboard)
4. Check logs for errors

---

## 🔒 Security Best Practices

1. **Never commit .env** - Contains sensitive tokens
2. **Use Page tokens** - More stable than user tokens
3. **Rotate tokens** - Generate new ones every 60 days
4. **Monitor activity** - Check for suspicious behavior
5. **Keep dependencies updated** - `pip install -U -r requirements.txt`

---

## 🚀 Deployment

### Option 1: Local (Mac/Linux)
```bash
# Use screen or tmux to keep running
screen -S instagram-bot
python3 instagram_engagement.py
# Detach: Ctrl+A, then D
```

### Option 2: Cloud (Render/Railway/Heroku)
```bash
# Add Procfile:
worker: python instagram_engagement.py

# Deploy to Render:
1. Connect GitHub repo
2. Select "Worker" service
3. Add environment variables from .env
4. Deploy!
```

### Option 3: Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "instagram_engagement.py"]
```

---

## 📚 API Reference

### Instagram Graph API Endpoints Used

| Endpoint | Purpose |
|----------|---------|
| `/me/accounts` | Get Facebook Pages |
| `/{page-id}/instagram_business_account` | Get IG account |
| `/{ig-user-id}/conversations` | Get DM conversations |
| `/{conversation-id}/messages` | Get messages |
| `/me/messages` | Send DM |
| `/{media-id}/comments` | Get/post comments |
| `/{comment-id}/replies` | Reply to comment |
| `/{media-id}/likes` | Like/unlike media |
| `/{ig-user-id}/tags` | Get mentions |
| `/{ig-user-id}/media` | Get your posts |

**Documentation:** https://developers.facebook.com/docs/instagram-api

---

## 🤝 Contributing

Want to add features? Here's how:

1. **Fork the repo**
2. **Create feature branch:** `git checkout -b feature/auto-follow`
3. **Add your feature** to `instagram_engagement.py`
4. **Test thoroughly** - Don't want to get banned!
5. **Submit PR**

---

## 📞 Support

**Issues?** Open an issue or contact:
- GitHub: [Your GitHub]
- Email: [Your Email]

---

## 📄 License

This project is for educational purposes. Use responsibly and follow Instagram's Terms of Service.

---

## ⚠️ Disclaimer

**This bot uses Instagram's official Graph API.** However:
- Automation may violate Instagram's Terms of Service
- Use at your own risk
- Not responsible for account suspensions
- Test with a secondary account first
- Always respect rate limits
- Don't spam users

**Be a good digital citizen!** 🌍

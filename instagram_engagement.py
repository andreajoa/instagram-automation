"""
Instagram Engagement Automation Module
Handles: DM responses, likes, comments, shares, and mentions
Uses: Instagram Graph API (official) for business accounts
"""

import os
import time
import random
import asyncio
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests
from dotenv import load_dotenv

load_dotenv()


@dataclass
class EngagementConfig:
    """Configuration for engagement automation"""
    access_token: str
    ig_user_id: str
    graph_api_version: str = "v19.0"
    
    # Rate limiting (to avoid Instagram bans)
    max_likes_per_hour: int = 30
    max_comments_per_hour: int = 15
    max_dms_per_hour: int = 30
    
    # Delays (in seconds)
    min_delay: int = 60
    max_delay: int = 180
    
    # AI response settings
    use_ai_responses: bool = True
    glm_api_key: Optional[str] = None


class InstagramEngagement:
    """Instagram engagement automation handler"""
    
    def __init__(self, config: EngagementConfig):
        self.config = config
        self.base_url = f"https://graph.facebook.com/{config.graph_api_version}"
        
        # Rate limiting trackers
        self.likes_timestamps: List[float] = []
        self.comments_timestamps: List[float] = []
        self.dms_timestamps: List[float] = []
        
        # Activity log
        self.activity_log: List[Dict] = []
    
    def _can_perform_action(self, action_type: str) -> bool:
        """Check if we can perform an action based on rate limits"""
        now = time.time()
        hour_ago = now - 3600
        
        if action_type == "like":
            self.likes_timestamps = [t for t in self.likes_timestamps if t >= hour_ago]
            return len(self.likes_timestamps) < self.config.max_likes_per_hour
        
        elif action_type == "comment":
            self.comments_timestamps = [t for t in self.comments_timestamps if t >= hour_ago]
            return len(self.comments_timestamps) < self.config.max_comments_per_hour
        
        elif action_type == "dm":
            self.dms_timestamps = [t for t in self.dms_timestamps if t >= hour_ago]
            return len(self.dms_timestamps) < self.config.max_dms_per_hour
        
        return False
    
    def _mark_action_performed(self, action_type: str):
        """Mark that an action was performed"""
        now = time.time()
        
        if action_type == "like":
            self.likes_timestamps.append(now)
        elif action_type == "comment":
            self.comments_timestamps.append(now)
        elif action_type == "dm":
            self.dms_timestamps.append(now)
        
        self.activity_log.append({
            "action": action_type,
            "timestamp": now,
            "datetime": datetime.now().isoformat()
        })
    
    async def _human_delay(self):
        """Add random delay to simulate human behavior"""
        delay = random.uniform(self.config.min_delay, self.config.max_delay)
        await asyncio.sleep(delay)
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """Make authenticated request to Instagram Graph API"""
        url = f"{self.base_url}/{endpoint}"
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self.config.access_token}"
        
        response = requests.request(method, url, headers=headers, timeout=30, **kwargs)
        response.raise_for_status()
        return response.json()
    
    # ==================== INBOX & DM MANAGEMENT ====================
    
    def get_conversations(self, limit: int = 25) -> List[Dict]:
        """Get all conversations from inbox"""
        try:
            data = self._make_request(
                "GET",
                f"{self.config.ig_user_id}/conversations",
                params={"platform": "instagram", "limit": limit}
            )
            return data.get("data", [])
        except Exception as e:
            print(f"Error fetching conversations: {e}")
            return []
    
    def get_messages(self, conversation_id: str, limit: int = 25) -> List[Dict]:
        """Get messages from a specific conversation"""
        try:
            data = self._make_request(
                "GET",
                f"{conversation_id}/messages",
                params={"limit": limit}
            )
            return data.get("data", [])
        except Exception as e:
            print(f"Error fetching messages: {e}")
            return []
    
    def send_dm(self, recipient_id: str, message: str) -> Dict:
        """Send a direct message"""
        if not self._can_perform_action("dm"):
            raise Exception("DM rate limit reached. Try again later.")
        
        try:
            result = self._make_request(
                "POST",
                "me/messages",
                json={
                    "recipient": {"id": recipient_id},
                    "message": {"text": message}
                }
            )
            self._mark_action_performed("dm")
            return result
        except Exception as e:
            print(f"Error sending DM: {e}")
            raise
    
    # ==================== COMMENTS MANAGEMENT ====================
    
    def get_media_comments(self, media_id: str) -> List[Dict]:
        """Get comments on a specific media post"""
        try:
            data = self._make_request(
                "GET",
                f"{media_id}/comments",
                params={"fields": "id,text,username,timestamp,from"}
            )
            return data.get("data", [])
        except Exception as e:
            print(f"Error fetching comments: {e}")
            return []
    
    def reply_to_comment(self, comment_id: str, reply_text: str) -> Dict:
        """Reply to a comment"""
        if not self._can_perform_action("comment"):
            raise Exception("Comment rate limit reached. Try again later.")
        
        try:
            result = self._make_request(
                "POST",
                f"{comment_id}/replies",
                json={"message": reply_text}
            )
            self._mark_action_performed("comment")
            return result
        except Exception as e:
            print(f"Error replying to comment: {e}")
            raise
    
    def delete_comment(self, comment_id: str) -> bool:
        """Delete a comment"""
        try:
            self._make_request("DELETE", comment_id)
            return True
        except Exception as e:
            print(f"Error deleting comment: {e}")
            return False
    
    # ==================== LIKES MANAGEMENT ====================
    
    def like_media(self, media_id: str) -> bool:
        """Like a media post"""
        if not self._can_perform_action("like"):
            print("Like rate limit reached. Skipping.")
            return False
        
        try:
            self._make_request(
                "POST",
                f"{media_id}/likes"
            )
            self._mark_action_performed("like")
            return True
        except Exception as e:
            print(f"Error liking media: {e}")
            return False
    
    def unlike_media(self, media_id: str) -> bool:
        """Unlike a media post"""
        try:
            self._make_request(
                "DELETE",
                f"{media_id}/likes"
            )
            return True
        except Exception as e:
            print(f"Error unliking media: {e}")
            return False
    
    # ==================== MENTIONS MANAGEMENT ====================
    
    def get_mentions(self, limit: int = 25) -> List[Dict]:
        """Get posts where you were mentioned"""
        try:
            data = self._make_request(
                "GET",
                f"{self.config.ig_user_id}/tags",
                params={
                    "fields": "id,caption,media_type,media_url,timestamp,username",
                    "limit": limit
                }
            )
            return data.get("data", [])
        except Exception as e:
            print(f"Error fetching mentions: {e}")
            return []
    
    # ==================== MEDIA MANAGEMENT ====================
    
    def get_user_media(self, limit: int = 25) -> List[Dict]:
        """Get your own media posts"""
        try:
            data = self._make_request(
                "GET",
                f"{self.config.ig_user_id}/media",
                params={
                    "fields": "id,caption,media_type,media_url,timestamp,like_count,comments_count",
                    "limit": limit
                }
            )
            return data.get("data", [])
        except Exception as e:
            print(f"Error fetching media: {e}")
            return []
    
    # ==================== AI-POWERED RESPONSES ====================
    
    def generate_ai_response(self, message: str, context: str = "") -> str:
        """Generate AI response using GLM API"""
        if not self.config.glm_api_key:
            return self._get_fallback_response(message)
        
        try:
            response = requests.post(
                "https://open.bigmodel.cn/api/paas/v4/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.config.glm_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "glm-4.7",
                    "messages": [
                        {
                            "role": "system",
                            "content": f"You are a friendly Instagram engagement bot. Context: {context}"
                        },
                        {
                            "role": "user",
                            "content": message
                        }
                    ],
                    "temperature": 0.7,
                    "max_tokens": 150
                },
                timeout=30
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"AI response failed: {e}")
            return self._get_fallback_response(message)
    
    def _get_fallback_response(self, message: str) -> str:
        """Get a simple fallback response"""
        message_lower = message.lower()
        
        responses = {
            "obrigad": "De nada! 😊",
            "oi": "Oi! Como posso ajudar?",
            "olá": "Olá! Tudo bem?",
            "legal": "Que bom! 🎉",
            "top": "Demais! 🚀",
            "show": "Show de bola! ⚡",
        }
        
        for key, response in responses.items():
            if key in message_lower:
                return response
        
        return "Obrigado pela mensagem! 💙"
    
    # ==================== AUTO-ENGAGEMENT WORKFLOWS ====================
    
    async def auto_respond_to_dms(self):
        """Automatically respond to unread DMs"""
        print("🤖 Checking for new DMs...")
        conversations = self.get_conversations()
        
        for conv in conversations:
            try:
                messages = self.get_messages(conv["id"], limit=1)
                if not messages:
                    continue
                
                last_message = messages[0]
                
                # Check if it's from the other person (not us)
                if last_message.get("from", {}).get("id") != self.config.ig_user_id:
                    sender_id = last_message["from"]["id"]
                    message_text = last_message.get("message", "")
                    
                    # Generate response
                    response = self.generate_ai_response(
                        message_text,
                        context="Instagram DM conversation"
                    )
                    
                    # Send response
                    await self._human_delay()
                    self.send_dm(sender_id, response)
                    print(f"✅ Responded to {sender_id}: {response[:50]}...")
            
            except Exception as e:
                print(f"Error processing conversation {conv['id']}: {e}")
                continue
    
    async def auto_respond_to_comments(self):
        """Automatically respond to comments on your posts"""
        print("💬 Checking for new comments...")
        media_posts = self.get_user_media(limit=10)
        
        for post in media_posts:
            try:
                comments = self.get_media_comments(post["id"])
                
                for comment in comments:
                    # Skip our own comments
                    if comment.get("from", {}).get("id") == self.config.ig_user_id:
                        continue
                    
                    comment_text = comment.get("text", "")
                    
                    # Generate response
                    response = self.generate_ai_response(
                        comment_text,
                        context="Instagram post comment"
                    )
                    
                    # Reply to comment
                    await self._human_delay()
                    self.reply_to_comment(comment["id"], response)
                    print(f"✅ Replied to comment: {response[:50]}...")
            
            except Exception as e:
                print(f"Error processing comments for post {post['id']}: {e}")
                continue
    
    async def auto_like_mentions(self):
        """Automatically like posts where you were mentioned"""
        print("❤️ Checking for mentions to like...")
        mentions = self.get_mentions()
        
        for mention in mentions:
            try:
                await self._human_delay()
                if self.like_media(mention["id"]):
                    print(f"✅ Liked mention from @{mention.get('username', 'unknown')}")
            except Exception as e:
                print(f"Error liking mention {mention['id']}: {e}")
                continue
    
    async def run_full_engagement_cycle(self):
        """Run a complete engagement cycle"""
        print("\n" + "="*50)
        print(f"🚀 Starting engagement cycle at {datetime.now()}")
        print("="*50 + "\n")
        
        # Respond to DMs
        await self.auto_respond_to_dms()
        await asyncio.sleep(30)
        
        # Respond to comments
        await self.auto_respond_to_comments()
        await asyncio.sleep(30)
        
        # Like mentions
        await self.auto_like_mentions()
        
        print("\n" + "="*50)
        print(f"✅ Engagement cycle completed at {datetime.now()}")
        print("="*50 + "\n")
    
    def get_activity_report(self) -> Dict:
        """Get activity statistics"""
        now = time.time()
        hour_ago = now - 3600
        day_ago = now - 86400
        
        recent_activity = [a for a in self.activity_log if a["timestamp"] >= hour_ago]
        daily_activity = [a for a in self.activity_log if a["timestamp"] >= day_ago]
        
        return {
            "last_hour": {
                "likes": len([a for a in recent_activity if a["action"] == "like"]),
                "comments": len([a for a in recent_activity if a["action"] == "comment"]),
                "dms": len([a for a in recent_activity if a["action"] == "dm"]),
            },
            "last_24h": {
                "likes": len([a for a in daily_activity if a["action"] == "like"]),
                "comments": len([a for a in daily_activity if a["action"] == "comment"]),
                "dms": len([a for a in daily_activity if a["action"] == "dm"]),
            },
            "total_actions": len(self.activity_log)
        }


# ==================== MAIN EXECUTION ====================

async def main():
    """Main execution function"""
    
    # Load configuration
    config = EngagementConfig(
        access_token=os.getenv("IG_ACCESS_TOKEN", ""),
        ig_user_id=os.getenv("IG_USER_ID", ""),
        graph_api_version=os.getenv("GRAPH_API_VERSION", "v19.0"),
        glm_api_key=os.getenv("GLM_API_KEY")
    )
    
    if not config.access_token or not config.ig_user_id:
        print("❌ Error: IG_ACCESS_TOKEN and IG_USER_ID must be set in .env")
        return
    
    # Initialize engagement handler
    engagement = InstagramEngagement(config)
    
    # Run continuous engagement loop
    while True:
        try:
            await engagement.run_full_engagement_cycle()
            
            # Show activity report
            report = engagement.get_activity_report()
            print(f"\n📊 Activity Report:")
            print(f"   Last Hour: {report['last_hour']}")
            print(f"   Last 24h: {report['last_24h']}")
            print(f"   Total Actions: {report['total_actions']}\n")
            
            # Wait before next cycle (15 minutes)
            print("⏳ Waiting 15 minutes before next cycle...")
            await asyncio.sleep(900)
        
        except KeyboardInterrupt:
            print("\n👋 Stopping engagement automation...")
            break
        except Exception as e:
            print(f"❌ Error in main loop: {e}")
            await asyncio.sleep(300)  # Wait 5 minutes on error


if __name__ == "__main__":
    asyncio.run(main())

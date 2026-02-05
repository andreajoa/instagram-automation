#!/usr/bin/env python3
"""
Instagram DM Automation - Send first messages to target profiles
WARNING: This uses unofficial API and may violate Instagram ToS
Use at your own risk - account may get banned
"""
import os
import time
import random
from typing import List, Dict
from instagrapi import Client
from instagrapi.exceptions import LoginRequired, ChallengeRequired
from dotenv import load_dotenv

load_dotenv()

class InstagramDMBot:
    def __init__(self):
        self.username = os.getenv('IG_USERNAME', 'plannerpremiumultra@gmail.com')
        self.password = os.getenv('IG_PASSWORD', 'Joaoalmeida25')
        self.client = Client()
        self.session_file = 'instagram_session.json'
        
        # Message template
        self.first_message = (
            "Oi! Tudo bem? 😄\n"
            "Passei no seu perfil e vi um potencial muito grande ✨\n"
            "Eu trabalho com posicionamento e neuromarketing, e notei 2 pontos "
            "no seu Instagram que podem aumentar seu alcance bem rápido.\n"
            "Quer que eu te diga rapidinho? É bem direto 👇🔥"
        )
        
        # Safety settings
        self.messages_per_day = int(os.getenv('MESSAGES_PER_DAY', '50'))
        self.min_delay = int(os.getenv('MIN_DELAY_SECONDS', '120'))
        self.max_delay = int(os.getenv('MAX_DELAY_SECONDS', '300'))
        
    def login(self) -> bool:
        """Login to Instagram with session persistence"""
        try:
            # Try to load existing session
            if os.path.exists(self.session_file):
                print('📂 Loading existing session...')
                self.client.load_settings(self.session_file)
                self.client.login(self.username, self.password)
                print('✅ Logged in with saved session')
                return True
        except Exception as e:
            print(f'⚠️  Session load failed: {e}')
        
        # Fresh login
        try:
            print('🔐 Performing fresh login...')
            self.client.login(self.username, self.password)
            self.client.dump_settings(self.session_file)
            print('✅ Login successful! Session saved.')
            return True
        except ChallengeRequired as e:
            print('❌ Challenge required! Instagram needs verification.')
            print('   Please verify your account manually first.')
            return False
        except LoginRequired as e:
            print(f'❌ Login failed: {e}')
            return False
        except Exception as e:
            print(f'❌ Unexpected error: {e}')
            return False
    
    def search_target_profiles(self, keywords: List[str], limit: int = 100) -> List[Dict]:
        """Search for target profiles based on keywords"""
        print(f'🔍 Searching for profiles with keywords: {keywords}')
        targets = []
        
        for keyword in keywords:
            try:
                # Search users by keyword
                users = self.client.search_users(keyword, amount=limit)
                
                for user in users:
                    user_info = self.client.user_info(user.pk)
                    
                    # Filter criteria for Brazilian business/growth-focused profiles
                    is_business = user_info.is_business
                    is_brazilian = any(word in (user_info.biography or '').lower() 
                                     for word in ['brasil', 'brazil', 'são paulo', 'rio', 'sp', 'rj'])
                    
                    # Check if profile is relevant
                    if is_business or is_brazilian:
                        targets.append({
                            'user_id': user_info.pk,
                            'username': user_info.username,
                            'full_name': user_info.full_name,
                            'is_business': is_business,
                            'followers': user_info.follower_count,
                            'biography': user_info.biography
                        })
                        
                time.sleep(random.uniform(2, 5))  # Avoid rate limiting
                
            except Exception as e:
                print(f'⚠️  Error searching {keyword}: {e}')
                continue
        
        print(f'✅ Found {len(targets)} potential target profiles')
        return targets
    
    def send_dm(self, user_id: str, message: str) -> bool:
        """Send DM to a user"""
        try:
            self.client.direct_send(message, [user_id])
            return True
        except Exception as e:
            print(f'❌ Failed to send DM: {e}')
            return False
    
    def send_test_message(self, test_username: str) -> bool:
        """Send test message to specific profile"""
        try:
            print(f'📧 Sending test message to @{test_username}...')
            user_id = self.client.user_id_from_username(test_username)
            
            success = self.send_dm(user_id, self.first_message)
            
            if success:
                print(f'✅ Test message sent successfully to @{test_username}!')
                return True
            else:
                print(f'❌ Failed to send test message')
                return False
                
        except Exception as e:
            print(f'❌ Error sending test: {e}')
            return False
    
    def run_campaign(self, target_profiles: List[Dict], max_messages: int = None):
        """Run DM sending campaign"""
        if max_messages is None:
            max_messages = self.messages_per_day
        
        sent_count = 0
        failed_count = 0
        
        print(f'🚀 Starting campaign - Target: {max_messages} messages')
        print(f'⏱️  Delay between messages: {self.min_delay}-{self.max_delay}s')
        
        for profile in target_profiles[:max_messages]:
            if sent_count >= max_messages:
                break
            
            username = profile['username']
            user_id = profile['user_id']
            
            print(f'\n📨 [{sent_count + 1}/{max_messages}] Sending to @{username}...')
            
            success = self.send_dm(user_id, self.first_message)
            
            if success:
                sent_count += 1
                print(f'   ✅ Sent successfully')
            else:
                failed_count += 1
                print(f'   ❌ Failed')
            
            # Random delay to avoid detection
            if sent_count < max_messages:
                delay = random.uniform(self.min_delay, self.max_delay)
                print(f'   ⏳ Waiting {delay:.0f}s before next message...')
                time.sleep(delay)
        
        print(f'\n📊 Campaign finished!')
        print(f'   ✅ Sent: {sent_count}')
        print(f'   ❌ Failed: {failed_count}')
        print(f'   📈 Success rate: {(sent_count/(sent_count+failed_count)*100):.1f}%')


def main():
    """Main execution"""
    print('='*60)
    print('Instagram DM Automation Bot')
    print('='*60)
    
    bot = InstagramDMBot()
    
    # Login
    if not bot.login():
        print('❌ Cannot proceed without login. Exiting.')
        return
    
    # Send test message first
    print('\n' + '='*60)
    print('TEST MODE: Sending test message')
    print('='*60)
    
    test_username = input('Enter Instagram username for test (without @): ').strip()
    
    if test_username:
        bot.send_test_message(test_username)
    
    # Ask if user wants to run full campaign
    print('\n' + '='*60)
    run_campaign = input('\nDo you want to run the full campaign? (yes/no): ').strip().lower()
    
    if run_campaign == 'yes':
        # Search for target profiles
        keywords = [
            'marketing digital',
            'empreendedor',
            'negócios',
            'coach',
            'consultoria',
            'brasil',
            'são paulo'
        ]
        
        targets = bot.search_target_profiles(keywords, limit=200)
        
        if targets:
            max_msgs = int(input(f'How many messages to send? (max {bot.messages_per_day}): ') or bot.messages_per_day)
            bot.run_campaign(targets, max_messages=min(max_msgs, bot.messages_per_day))
        else:
            print('❌ No target profiles found')
    else:
        print('Campaign cancelled.')

if __name__ == '__main__':
    main()

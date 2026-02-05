#!/usr/bin/env python3
"""
Smart Agent - Multi-User Instagram Closer Bot
Supports multiple users/profiles acting as sales agents
"""
import os
import json
import time
import random
import importlib
import argparse
from typing import List, Dict, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

try:
    _instagrapi = importlib.import_module("instagrapi")
    _instagrapi_exceptions = importlib.import_module("instagrapi.exceptions")
    Client = getattr(_instagrapi, "Client")
    LoginRequired = getattr(_instagrapi_exceptions, "LoginRequired", Exception)
    ChallengeRequired = getattr(_instagrapi_exceptions, "ChallengeRequired", Exception)
    _INSTAGRAPI_AVAILABLE = True
except Exception:
    Client = None

    class LoginRequired(Exception):
        pass

    class ChallengeRequired(Exception):
        pass

    _INSTAGRAPI_AVAILABLE = False

class SmartAgent:
    def __init__(self, user_profile: Dict):
        if not _INSTAGRAPI_AVAILABLE:
            raise RuntimeError(
                "instagrapi não está disponível neste ambiente. "
                "Este projeto roda com FastAPI+pydantic v2; instagrapi exige pydantic v1 e "
                "não instala corretamente no Python atual. "
                "Para usar o SmartAgent (login por username/senha), crie um .venv separado com Python 3.11/3.12 "
                "e installe instagrapi lá."
            )
        self.profile = user_profile
        self.username = user_profile['instagram_username']
        self.password = user_profile['instagram_password']
        self.first_message = user_profile.get('first_message', self.default_message())

        # Configure client
        self.client = Client()
        self.session_file = f'session_{self.username}.json'
        
        # Safety settings
        self.messages_per_day = int(user_profile.get('messages_per_day', 50))
        self.min_delay = int(user_profile.get('min_delay', 120))
        self.max_delay = int(user_profile.get('max_delay', 300))
        
        # Tracking
        self.sent_today = 0
        self.last_reset = datetime.now().date()
    
    def default_message(self) -> str:
        return (
            "Oi! Tudo bem? 😄\n"
            "Passei no seu perfil e vi um potencial muito grande ✨\n"
            "Eu trabalho com posicionamento e neuromarketing, e notei 2 pontos "
            "no seu Instagram que podem aumentar seu alcance bem rápido.\n"
            "Quer que eu te diga rapidinho? É bem direto 👇🔥"
        )
    
    def login(self) -> bool:
        """Login with better error handling and challenge support"""
        # Try loading existing session first
        try:
            if os.path.exists(self.session_file):
                print(f'📂 [{self.username}] Loading saved session...')
                self.client.load_settings(self.session_file)
                self.client.login(self.username, self.password)
                print(f'✅ [{self.username}] Logged in via session')
                return True
        except Exception as e:
            print(f'⚠️  [{self.username}] Session login failed: {e}')
            # Remove invalid session file
            try:
                os.remove(self.session_file)
                print(f'🗑️  [{self.username}] Removed invalid session file')
            except:
                pass

        # Fresh login attempt
        try:
            print(f'🔐 [{self.username}] Attempting fresh login...')
            print(f'💡 Tip: Use a VPN or mobile hotspot if you get IP blocked')

            # Add delay before login to appear more human
            time.sleep(random.uniform(2, 4))

            self.client.login(self.username, self.password)
            self.client.dump_settings(self.session_file)
            print(f'✅ [{self.username}] Login successful!')
            print(f'💾 Session saved to {self.session_file}')
            return True

        except ChallengeRequired as e:
            print(f'\n🔒 [{self.username}] CHALLENGE REQUIRED')
            print(f'Instagram requires additional verification.')
            print(f'Error: {e}')
            print(f'\n💡 SOLUTIONS:')
            print(f'1. Try logging in via the Instagram app/website first to verify your account')
            print(f'2. Use a different IP address (VPN or mobile hotspot)')
            print(f'3. Wait a few hours before trying again')
            return False

        except Exception as e:
            error_msg = str(e)
            print(f'\n❌ [{self.username}] Login failed')

            # Check for specific error types
            if 'blacklist' in error_msg.lower() or 'ip' in error_msg.lower():
                print(f'\n🚫 IP BLOCK DETECTED')
                print(f'Your IP address has been blacklisted by Instagram.')
                print(f'\n💡 SOLUTIONS:')
                print(f'1. Connect to a VPN (preferably a residential VPN)')
                print(f'2. Use your mobile phone as a hotspot')
                print(f'3. Try from a different network location')
                print(f'4. Wait 24-48 hours for the block to expire')
            elif 'password' in error_msg.lower() or 'credentials' in error_msg.lower():
                print(f'\n🔑 CREDENTIAL ERROR')
                print(f'Please check your username and password in .env file')
            elif 'checkpoint' in error_msg.lower() or 'challenge' in error_msg.lower():
                print(f'\n🔒 SECURITY CHECKPOINT')
                print(f'Instagram has flagged this login attempt.')
                print(f'1. Login via Instagram app/website and complete verification')
                print(f'2. Use a VPN or different IP address')
            elif 'two-factor' in error_msg.lower() or '2fa' in error_msg.lower():
                print(f'\n🔐 TWO-FACTOR AUTHENTICATION')
                print(f'Your account has 2FA enabled.')
                print(f'The instagrapi library has limited 2FA support.')
                print(f'Consider temporarily disabling 2FA or using session files.')
            else:
                print(f'Error: {e}')

            return False
    
    def send_dm(self, username_or_id: str, message: Optional[str] = None) -> bool:
        try:
            msg = message or self.first_message
            
            # Check if it's username or ID
            if username_or_id.isdigit():
                user_id = username_or_id
            else:
                user_id = self.client.user_id_from_username(username_or_id)
            
            self.client.direct_send(msg, [user_id])
            self.sent_today += 1
            
            print(f'✅ [{self.username}] Message sent to {username_or_id}')
            return True
        except Exception as e:
            print(f'❌ [{self.username}] Failed to send: {e}')
            return False
    
    def search_targets(self, keywords: List[str], limit: int = 100) -> List[Dict]:
        print(f'🔍 [{self.username}] Searching profiles...')
        targets = []
        
        for keyword in keywords:
            try:
                users = self.client.search_users(keyword, amount=limit)
                
                for user in users:
                    user_info = self.client.user_info(user.pk)
                    
                    targets.append({
                        'user_id': str(user_info.pk),
                        'username': user_info.username,
                        'full_name': user_info.full_name or '',
                        'is_business': user_info.is_business,
                        'followers': user_info.follower_count,
                        'bio': user_info.biography or ''
                    })
                
                time.sleep(random.uniform(2, 5))
            except Exception as e:
                print(f'⚠️  Error searching {keyword}: {e}')
        
        print(f'✅ [{self.username}] Found {len(targets)} targets')
        return targets
    
    def run_campaign(self, max_messages: Optional[int] = None):
        if max_messages is None:
            max_messages = self.messages_per_day
        
        # Search targets
        keywords = [
            'marketing digital brasil',
            'empreendedor',
            'negócios',
            'coach brasil',
            'consultoria'
        ]
        
        targets = self.search_targets(keywords, limit=200)
        
        sent = 0
        for target in targets[:max_messages]:
            if sent >= max_messages:
                break
            
            success = self.send_dm(target['username'])
            
            if success:
                sent += 1
                
                if sent < max_messages:
                    delay = random.uniform(self.min_delay, self.max_delay)
                    print(f'⏳ Waiting {delay:.0f}s...')
                    time.sleep(delay)
        
        print(f'\n📊 Campaign finished: {sent} messages sent')
        return sent


class MultiUserBot:
    def __init__(self):
        self.users_file = 'users.json'
        self.users = self.load_users()
    
    def load_users(self) -> List[Dict]:
        if os.path.exists(self.users_file):
            with open(self.users_file, 'r') as f:
                return json.load(f)
        return []
    
    def save_users(self):
        with open(self.users_file, 'w') as f:
            json.dump(self.users, f, indent=2)
    
    def add_user(self, user_profile: Dict):
        self.users.append(user_profile)
        self.save_users()
        print(f'✅ User {user_profile["instagram_username"]} added')
    
    def run_all_campaigns(self):
        print(f'🚀 Running campaigns for {len(self.users)} users...')
        
        for user_profile in self.users:
            agent = SmartAgent(user_profile)
            
            if agent.login():
                agent.run_campaign()
            else:
                print(f'❌ Skipping {user_profile["instagram_username"]}')


# Simple test function
def test_single_message(username: str, password: str, target: str):
    print('='*60)
    print('SMART AGENT - TEST MODE')
    print('='*60)
    
    profile = {
        'instagram_username': username,
        'instagram_password': password,
        'first_message': (
            "Oi! Tudo bem? 😄\n"
            "Passei no seu perfil e vi um potencial muito grande ✨\n"
            "Eu trabalho com posicionamento e neuromarketing, e notei 2 pontos "
            "no seu Instagram que podem aumentar seu alcance bem rápido.\n"
            "Quer que eu te diga rapidinho? É bem direto 👇🔥"
        ),
        'messages_per_day': 50,
        'min_delay': 120,
        'max_delay': 300
    }
    
    agent = SmartAgent(profile)
    
    print(f'\n🔐 Logging in as {username}...')
    if agent.login():
        print(f'\n📧 Sending test message to @{target}...')
        success = agent.send_dm(target)
        
        if success:
            print(f'\n✅ SUCCESS! Message sent to @{target}')
            print(f'\n💬 Message content:')
            print('-'*60)
            print(profile['first_message'])
            print('-'*60)
            return True
        else:
            print(f'\n❌ Failed to send message')
            return False
    else:
        print(f'\n❌ Login failed')
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-login", action="store_true")
    parser.add_argument("--send-test", action="store_true")
    parser.add_argument("--username", default=os.getenv("IG_USERNAME", "").strip())
    parser.add_argument("--password", default=os.getenv("IG_PASSWORD", "").strip())
    parser.add_argument("--target", default=os.getenv("IG_TARGET_USERNAME", "").strip())
    args = parser.parse_args()

    username = args.username.strip()
    password = args.password.strip()
    target = args.target.strip()

    if args.check_login:
        if not username or not password:
            raise SystemExit("Defina IG_USERNAME e IG_PASSWORD no .env ou via --username/--password")
        profile = {
            "instagram_username": username,
            "instagram_password": password,
        }
        agent = SmartAgent(profile)
        ok = agent.login()
        print("LOGIN_OK" if ok else "LOGIN_FAIL")
        raise SystemExit(0 if ok else 1)

    if args.send_test:
        if not username or not password or not target:
            raise SystemExit("Defina IG_USERNAME, IG_PASSWORD e IG_TARGET_USERNAME no .env ou via args")
        ok = test_single_message(username, password, target)
        raise SystemExit(0 if ok else 1)

    if not username or not password or not target:
        raise SystemExit("Defina IG_USERNAME, IG_PASSWORD e IG_TARGET_USERNAME no .env")

    test_single_message(username, password, target)

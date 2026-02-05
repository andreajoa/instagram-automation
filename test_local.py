#!/usr/bin/env python3
import os
from smart_agent import test_single_message
from dotenv import load_dotenv

load_dotenv()

print("""
╔════════════════════════════════════════════════════════════╗
║          SMART AGENT - LOCAL TEST                         ║
╚════════════════════════════════════════════════════════════╝
""")

username = os.getenv('IG_USERNAME', 'plannerpremiumultra@gmail.com')
password = os.getenv('IG_PASSWORD', 'Joaoalmeida25')

print(f"Account: {username}")
print(f"Target: @ajoaandre")
print("")

input("Press ENTER to start test...")

test_single_message(username, password, 'ajoaandre')

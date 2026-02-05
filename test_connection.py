#!/usr/bin/env python3
"""
Teste rápido de conexão Instagram (sem tokens)
"""

import os
from instagrapi import Client
from dotenv import load_dotenv

load_dotenv()

username = os.getenv("IG_USERNAME", "vastarastore")
password = os.getenv("IG_PASSWORD", "Joalalmeida25")

print("\n" + "="*60)
print("🧪 TESTE DE CONEXÃO INSTAGRAM")
print("="*60 + "\n")

print(f"👤 Usuário: {username}")
print(f"🔐 Senha: {'*' * len(password)}")

print("\n🔌 Tentando conectar...")

client = Client()

try:
    session_file = f"session_{username}.json"
    
    # Tentar com sessão salva
    if os.path.exists(session_file):
        print("📱 Carregando sessão salva...")
        client.load_settings(session_file)
        client.login(username, password)
        try:
            client.get_timeline_feed()
            print("✅ Conectado com sessão salva!")
        except:
            print("⚠️ Sessão expirada, fazendo novo login...")
            os.remove(session_file)
            client = Client()
            client.login(username, password)
            client.dump_settings(session_file)
    else:
        # Login novo
        print("🔑 Fazendo login...")
        client.login(username, password)
        client.dump_settings(session_file)
    
    print("\n✅ LOGIN BEM-SUCEDIDO!")
    
    # Pegar informações da conta
    user_info = client.account_info()
    print(f"\n📊 Informações da conta:")
    print(f"   Nome: {user_info.full_name}")
    print(f"   Username: @{user_info.username}")
    print(f"   Seguidores: {user_info.follower_count}")
    print(f"   Seguindo: {user_info.following_count}")
    print(f"   Posts: {user_info.media_count}")
    print(f"   Biografia: {user_info.biography[:50]}...")
    
    print("\n✅ TESTE CONCLUÍDO COM SUCESSO!")
    print("\n🚀 Próximo passo:")
    print("   python3 instagram_bot_simple.py")
    
except Exception as e:
    print(f"\n❌ ERRO: {e}")
    print("\n⚠️ Possíveis causas:")
    print("   1. Usuário ou senha incorretos")
    print("   2. Instagram pediu verificação de segurança")
    print("   3. Conta bloqueada temporariamente")
    print("\n💡 Solução:")
    print("   1. Verifique usuário e senha no .env")
    print("   2. Faça login no Instagram pelo celular")
    print("   3. Tente novamente")

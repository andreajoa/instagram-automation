"""
Instagram Bot usando Instagrapi
SEM PRECISAR de tokens ou Facebook Developer!
Apenas usuário e senha da conta @vastarastore
"""

import os
import time
import random
import asyncio
from typing import List, Dict
from datetime import datetime
from instagrapi import Client
from instagrapi.exceptions import LoginRequired, ChallengeRequired
from dotenv import load_dotenv

load_dotenv()


class InstagramBotSimple:
    """Bot de Instagram sem precisar de tokens - usa Instagrapi"""
    
    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self.client = Client()
        self.session_file = f"session_{username}.json"
        
        # Rate limiting
        self.actions_count = {
            'likes': [],
            'comments': [],
            'dms': []
        }
        
        # Configurações de segurança
        self.max_likes_per_hour = 30
        self.max_comments_per_hour = 15
        self.max_dms_per_hour = 30
        self.min_delay = 60
        self.max_delay = 180
    
    def login(self):
        """Faz login no Instagram"""
        print("🔐 Fazendo login no Instagram...")
        
        try:
            # Tentar carregar sessão salva
            if os.path.exists(self.session_file):
                print("📱 Carregando sessão salva...")
                self.client.load_settings(self.session_file)
                self.client.login(self.username, self.password)
                
                # Verificar se sessão é válida
                try:
                    self.client.get_timeline_feed()
                    print("✅ Login com sessão salva bem-sucedido!")
                    return True
                except LoginRequired:
                    print("⚠️ Sessão expirada, fazendo novo login...")
                    os.remove(self.session_file)
            
            # Login novo
            print("🔑 Fazendo login com usuário e senha...")
            self.client.login(self.username, self.password)
            
            # Salvar sessão
            self.client.dump_settings(self.session_file)
            print("✅ Login bem-sucedido! Sessão salva.")
            return True
            
        except ChallengeRequired as e:
            print("⚠️ DESAFIO DO INSTAGRAM DETECTADO!")
            print("   Instagram pediu verificação de segurança.")
            print("   Solução:")
            print("   1. Abra o Instagram no seu celular")
            print("   2. Confirme que é você")
            print("   3. Rode este script novamente")
            return False
            
        except Exception as e:
            print(f"❌ Erro no login: {e}")
            return False
    
    def _can_perform_action(self, action_type: str) -> bool:
        """Verifica se pode executar ação (rate limiting)"""
        now = time.time()
        hour_ago = now - 3600
        
        # Limpar ações antigas
        self.actions_count[action_type] = [
            t for t in self.actions_count[action_type] if t >= hour_ago
        ]
        
        # Verificar limite
        limits = {
            'likes': self.max_likes_per_hour,
            'comments': self.max_comments_per_hour,
            'dms': self.max_dms_per_hour
        }
        
        return len(self.actions_count[action_type]) < limits[action_type]
    
    def _mark_action(self, action_type: str):
        """Marca que uma ação foi executada"""
        self.actions_count[action_type].append(time.time())
    
    async def _human_delay(self):
        """Delay aleatório para parecer humano"""
        delay = random.uniform(self.min_delay, self.max_delay)
        print(f"⏳ Aguardando {delay:.0f}s (comportamento humano)...")
        await asyncio.sleep(delay)
    
    # ==================== RESPOSTAS AUTOMÁTICAS ====================
    
    def get_ai_response(self, message: str) -> str:
        """Gera resposta baseada em regras (sem precisar de API)"""
        message_lower = message.lower()
        
        # Saudações
        if any(word in message_lower for word in ['oi', 'olá', 'ola', 'hey', 'hi']):
            return random.choice([
                "Oi! Tudo bem? Como posso ajudar? 😊",
                "Olá! Em que posso te ajudar hoje?",
                "Oi! Seja bem-vindo(a)! 💙"
            ])
        
        # Agradecimentos
        if any(word in message_lower for word in ['obrigad', 'valeu', 'thanks']):
            return random.choice([
                "De nada! Estou aqui para ajudar! 😊",
                "Por nada! Precisando, é só chamar! 💙",
                "Disponha! 🙂"
            ])
        
        # Perguntas sobre produto
        if any(word in message_lower for word in ['preço', 'preco', 'valor', 'quanto']):
            return "Ótima pergunta! Me chama no direct que te passo todos os detalhes e valores. Tem WhatsApp? 📱"
        
        # Interesse
        if any(word in message_lower for word in ['quero', 'interessado', 'interesse', 'comprar']):
            return "Show! Vou te mandar as informações completas na DM. Só um momento! 🚀"
        
        # Dúvidas
        if any(word in message_lower for word in ['como', 'duvida', 'dúvida', 'ajuda']):
            return "Claro! Me explica melhor sua dúvida que te ajudo! 😊"
        
        # Negativo
        if any(word in message_lower for word in ['não', 'nao', 'não quero']):
            return "Sem problemas! Qualquer coisa, estou por aqui! 😊"
        
        # Resposta padrão
        return "Recebi sua mensagem! Te respondo já já! 😊"
    
    # ==================== DIRECT MESSAGES ====================
    
    def get_unread_messages(self) -> List[Dict]:
        """Pega mensagens não lidas"""
        try:
            print("📨 Verificando mensagens não lidas...")
            threads = self.client.direct_threads(amount=20)
            
            unread = []
            for thread in threads:
                if thread.messages and thread.messages[0].user_id != self.client.user_id:
                    # Última mensagem não é nossa
                    unread.append({
                        'thread_id': thread.id,
                        'user_id': thread.users[0].pk,
                        'username': thread.users[0].username,
                        'message': thread.messages[0].text,
                        'timestamp': thread.messages[0].timestamp
                    })
            
            return unread
        except Exception as e:
            print(f"❌ Erro ao pegar mensagens: {e}")
            return []
    
    def send_dm(self, user_id: int, message: str) -> bool:
        """Envia DM para um usuário"""
        if not self._can_perform_action('dms'):
            print("⚠️ Limite de DMs atingido. Aguardando...")
            return False
        
        try:
            self.client.direct_send(message, [user_id])
            self._mark_action('dms')
            print(f"✅ DM enviada para user_id {user_id}")
            return True
        except Exception as e:
            print(f"❌ Erro ao enviar DM: {e}")
            return False
    
    async def auto_respond_dms(self):
        """Responde automaticamente DMs não lidas"""
        print("\n💬 Verificando DMs não respondidas...")
        
        unread = self.get_unread_messages()
        print(f"📬 {len(unread)} mensagens não lidas")
        
        for msg in unread:
            try:
                print(f"\n👤 @{msg['username']}: {msg['message'][:50]}...")
                
                # Gerar resposta
                response = self.get_ai_response(msg['message'])
                print(f"🤖 Resposta: {response[:50]}...")
                
                # Delay humano
                await self._human_delay()
                
                # Enviar resposta
                if self.send_dm(msg['user_id'], response):
                    print(f"✅ Respondido @{msg['username']}")
                
            except Exception as e:
                print(f"❌ Erro ao processar mensagem: {e}")
                continue
    
    # ==================== COMENTÁRIOS ====================
    
    def get_my_recent_posts(self, amount: int = 10) -> List:
        """Pega seus posts recentes"""
        try:
            user_id = self.client.user_id
            medias = self.client.user_medias(user_id, amount)
            return medias
        except Exception as e:
            print(f"❌ Erro ao pegar posts: {e}")
            return []
    
    def get_post_comments(self, media_id: str) -> List:
        """Pega comentários de um post"""
        try:
            comments = self.client.media_comments(media_id)
            return comments
        except Exception as e:
            print(f"❌ Erro ao pegar comentários: {e}")
            return []
    
    def reply_to_comment(self, comment_id: str, message: str) -> bool:
        """Responde um comentário"""
        if not self._can_perform_action('comments'):
            print("⚠️ Limite de comentários atingido. Aguardando...")
            return False
        
        try:
            self.client.comment_reply(comment_id, message)
            self._mark_action('comments')
            print(f"✅ Comentário respondido")
            return True
        except Exception as e:
            print(f"❌ Erro ao responder comentário: {e}")
            return False
    
    async def auto_respond_comments(self):
        """Responde automaticamente comentários nos seus posts"""
        print("\n💬 Verificando comentários não respondidos...")
        
        posts = self.get_my_recent_posts(amount=5)
        print(f"📸 Analisando {len(posts)} posts recentes")
        
        for post in posts:
            try:
                comments = self.get_post_comments(post.id)
                
                for comment in comments:
                    # Pular seus próprios comentários
                    if comment.user.pk == self.client.user_id:
                        continue
                    
                    # Verificar se já respondeu
                    # (Instagrapi não tem jeito fácil de verificar isso, então vamos responder todos)
                    
                    print(f"\n👤 @{comment.user.username}: {comment.text[:50]}...")
                    
                    # Gerar resposta
                    response = self.get_ai_response(comment.text)
                    print(f"🤖 Resposta: {response[:50]}...")
                    
                    # Delay humano
                    await self._human_delay()
                    
                    # Responder
                    if self.reply_to_comment(comment.pk, response):
                        print(f"✅ Respondido @{comment.user.username}")
                
            except Exception as e:
                print(f"❌ Erro ao processar post: {e}")
                continue
    
    # ==================== LIKES ====================
    
    def like_media(self, media_id: str) -> bool:
        """Curte um post"""
        if not self._can_perform_action('likes'):
            print("⚠️ Limite de likes atingido. Aguardando...")
            return False
        
        try:
            self.client.media_like(media_id)
            self._mark_action('likes')
            return True
        except Exception as e:
            print(f"❌ Erro ao curtir: {e}")
            return False
    
    def get_user_medias(self, username: str, amount: int = 10) -> List:
        """Pega posts de um usuário"""
        try:
            user_id = self.client.user_id_from_username(username)
            medias = self.client.user_medias(user_id, amount)
            return medias
        except Exception as e:
            print(f"❌ Erro ao pegar posts de @{username}: {e}")
            return []
    
    async def auto_like_mentions(self):
        """Curte posts onde você foi mencionado"""
        print("\n❤️ Verificando menções para curtir...")
        
        # Instagrapi não tem método direto para menções
        # Alternativa: pegar notificações recentes
        # Por enquanto, vamos pular esta funcionalidade
        print("⚠️ Funcionalidade de menções ainda não implementada no Instagrapi")
    
    # ==================== CICLO COMPLETO ====================
    
    async def run_engagement_cycle(self):
        """Executa um ciclo completo de engajamento"""
        print("\n" + "="*60)
        print(f"🚀 Iniciando ciclo de engajamento - {datetime.now()}")
        print("="*60)
        
        try:
            # 1. Responder DMs
            await self.auto_respond_dms()
            await asyncio.sleep(30)
            
            # 2. Responder comentários
            await self.auto_respond_comments()
            await asyncio.sleep(30)
            
            # 3. Curtir menções (quando implementado)
            # await self.auto_like_mentions()
            
            print("\n" + "="*60)
            print(f"✅ Ciclo concluído - {datetime.now()}")
            print("="*60)
            
        except Exception as e:
            print(f"❌ Erro no ciclo: {e}")
    
    def get_stats(self) -> Dict:
        """Retorna estatísticas de ações"""
        now = time.time()
        hour_ago = now - 3600
        
        stats = {}
        for action_type in ['likes', 'comments', 'dms']:
            recent = [t for t in self.actions_count[action_type] if t >= hour_ago]
            stats[f'{action_type}_last_hour'] = len(recent)
            stats[f'{action_type}_total'] = len(self.actions_count[action_type])
        
        return stats


# ==================== MAIN ====================

async def main():
    """Função principal"""
    
    # Carregar credenciais
    username = os.getenv("IG_USERNAME", "vastarastore")
    password = os.getenv("IG_PASSWORD", "Joalalmeida25")
    
    if not username or not password:
        print("❌ Configure IG_USERNAME e IG_PASSWORD no .env")
        return
    
    print("\n" + "="*60)
    print("🤖 INSTAGRAM BOT - SEM TOKENS!")
    print(f"👤 Conta: @{username}")
    print("="*60 + "\n")
    
    # Criar bot
    bot = InstagramBotSimple(username, password)
    
    # Fazer login
    if not bot.login():
        print("❌ Falha no login. Verifique usuário e senha.")
        return
    
    print("\n✅ Bot conectado e pronto!")
    print("🔄 Iniciando automação...\n")
    
    # Loop infinito
    while True:
        try:
            # Executar ciclo de engajamento
            await bot.run_engagement_cycle()
            
            # Mostrar estatísticas
            stats = bot.get_stats()
            print(f"\n📊 Estatísticas:")
            print(f"   Última hora: {stats['dms_last_hour']} DMs, {stats['comments_last_hour']} comentários, {stats['likes_last_hour']} likes")
            print(f"   Total: {stats['dms_total']} DMs, {stats['comments_total']} comentários, {stats['likes_total']} likes")
            
            # Aguardar 15 minutos
            print(f"\n⏳ Próximo ciclo em 15 minutos...")
            await asyncio.sleep(900)  # 15 minutos
            
        except KeyboardInterrupt:
            print("\n\n👋 Bot encerrado pelo usuário")
            break
        except Exception as e:
            print(f"\n❌ Erro: {e}")
            print("⏳ Aguardando 5 minutos antes de tentar novamente...")
            await asyncio.sleep(300)


if __name__ == "__main__":
    asyncio.run(main())

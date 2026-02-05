# 🔑 COMO PEGAR O TOKEN CORRETO - PASSO A PASSO

## ⚠️ IMPORTANTE: Você precisa do PAGE TOKEN, não do USER TOKEN!

---

## 📱 MÉTODO 1: Graph API Explorer (RECOMENDADO)

### PASSO 1: Abrir o Graph API Explorer
```
https://developers.facebook.com/tools/explorer/
```

### PASSO 2: Selecionar Seu App
- No canto superior direito, clique no dropdown "Meta App"
- Selecione: **"APP AGENT INSTAGRAM"** (ID: 811638708595161)

### PASSO 3: Gerar User Access Token (Temporário)
- Clique no botão **"Generate Access Token"**
- Marque TODAS estas permissões:
  ```
  ✅ instagram_basic
  ✅ instagram_manage_messages
  ✅ instagram_manage_comments
  ✅ instagram_manage_insights
  ✅ pages_show_list
  ✅ pages_read_engagement
  ✅ pages_manage_metadata
  ✅ pages_read_user_content
  ```
- Clique **"Generate Access Token"**
- Faça login no Facebook (conta que gerencia @vastarastore)
- Autorize todas as permissões

### PASSO 4: ⚠️ CRÍTICO - Obter o PAGE TOKEN (Não use o token do topo!)

**NÃO copie o token que aparece no topo da tela!** Esse é o User Token e NÃO funciona!

Faça isso:

1. No campo de query (onde está escrito "me"), **APAGUE** e cole:
   ```
   /me/accounts?fields=id,name,access_token,instagram_business_account
   ```

2. Clique no botão **"Submit"**

3. Você verá uma resposta JSON assim:
   ```json
   {
     "data": [
       {
         "id": "123456789",
         "name": "Nome da Sua Página",
         "access_token": "EAAxxxx...", ← ESTE É O TOKEN QUE VOCÊ QUER!
         "instagram_business_account": {
           "id": "987654321" ← ESTE É O IG_USER_ID!
         }
       }
     ]
   }
   ```

4. **COPIE DOIS VALORES:**
   - `access_token` da página (token LONGO, começa com EAA geralmente)
   - `id` dentro de `instagram_business_account`

### PASSO 5: Verificar se Pegou o Token Correto

O PAGE TOKEN geralmente:
- ✅ Começa com `EAA` (não `IGA`)
- ✅ Tem 200+ caracteres
- ✅ Não expira rapidamente (pode ser permanente)

O USER TOKEN geralmente:
- ❌ Começa com `IGA`
- ❌ Expira em 1-2 horas
- ❌ NÃO funciona com Instagram API

### PASSO 6: Atualizar o .env

Depois de copiar os dois valores, rode:

```bash
cd ~/Desktop/instagram-automation
python3 update_token.py
```

Cole o **PAGE ACCESS TOKEN** e o **IG_USER_ID** quando solicitado.

---

## 🔍 MÉTODO 2: Access Token Tool (Alternativo)

Se o método acima não funcionar:

1. Vá para: https://developers.facebook.com/tools/accesstoken/

2. Procure por: **"APP AGENT INSTAGRAM"**

3. Clique em **"Get User Access Token"**

4. Marque as permissões (mesmas do método 1)

5. Depois de autorizar, você verá um token

6. **IMPORTANTE:** Esse ainda é um User Token! Você precisa convertê-lo:

   ```bash
   curl -G https://graph.facebook.com/v19.0/me/accounts \
     -d "fields=access_token,name,instagram_business_account" \
     -d "access_token=SEU_USER_TOKEN_AQUI"
   ```

7. Copie o `access_token` da resposta (Page Token)

---

## 📞 MÉTODO 3: OAuth Flow do Bot (Automático)

Se você tem dificuldade com os métodos acima:

```bash
cd ~/Desktop/instagram-automation
python3 get_token.py
```

Abra: http://localhost:8000

Clique em "Connect Instagram Account" e siga o fluxo.

---

## ✅ COMO VERIFICAR SE O TOKEN ESTÁ CORRETO

Depois de obter o token, teste:

```bash
curl "https://graph.facebook.com/v19.0/me?access_token=SEU_TOKEN_AQUI"
```

Se funcionar, você verá:
```json
{
  "name": "Nome da Página",
  "id": "123456789"
}
```

Se NÃO funcionar, você verá:
```json
{
  "error": {
    "message": "Invalid OAuth access token",
    "code": 190
  }
}
```

---

## 🚨 ERROS COMUNS

### Erro: "Cannot parse access token"
**Causa:** Token mal formatado ou tipo errado
**Solução:** Pegue o PAGE TOKEN, não o USER TOKEN

### Erro: "Invalid OAuth access token"
**Causa:** Token expirado ou revogado
**Solução:** Gere um novo token seguindo os passos acima

### Erro: "No Instagram Business Account found"
**Causa:** Instagram não conectado à página
**Solução:** 
1. Vá para: https://business.facebook.com/
2. Conecte @vastarastore a uma página do Facebook
3. Adicione a página ao seu app

---

## 📱 CHECKLIST FINAL

Antes de tentar novamente:

- [ ] Minha conta @vastarastore é Business ou Creator?
- [ ] Está conectada a uma Página do Facebook?
- [ ] A página está no Meta App (APP AGENT INSTAGRAM)?
- [ ] Peguei o PAGE TOKEN (não o user token)?
- [ ] Marquei TODAS as permissões do Instagram?
- [ ] Copiei também o IG_USER_ID?

---

## 🎯 DEPOIS DE PEGAR O TOKEN CORRETO

```bash
cd ~/Desktop/instagram-automation

# Atualizar .env
python3 update_token.py

# Verificar conexão
python3 setup_instagram.py

# Se tudo OK, iniciar bot
python3 instagram_engagement.py
```

---

**Dúvidas?** Me mande uma mensagem mostrando:
1. Screenshot da resposta de `/me/accounts`
2. Primeiros e últimos 10 caracteres do token
3. Onde você pegou o token

Isso me ajuda a diagnosticar o problema! 🔍

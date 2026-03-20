# ⚖️ LEXFLOW — Gestão Jurídica

Sistema profissional de gestão de processos jurídicos com 1.000 processos,
3 advogados, sistema de pontuação, agenda semanal e relatórios PDF.

---

## 🚀 Como publicar no Render (passo a passo)

### 1. Criar conta no GitHub
Acesse https://github.com e crie uma conta gratuita (se ainda não tiver).

### 2. Criar repositório no GitHub
- Clique em **"New repository"**
- Nome: `projetoadvocacia`
- Deixe **Public**
- Clique em **"Create repository"**

### 3. Enviar os arquivos para o GitHub
No PowerShell, dentro da pasta `projetoadvocacia`:

```powershell
git init
git add .
git commit -m "primeiro commit"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/projetoadvocacia.git
git push -u origin main
```

### 4. Publicar no Render
- Acesse https://render.com e crie conta gratuita
- Clique em **"New +"** → **"Web Service"**
- Conecte sua conta do GitHub
- Selecione o repositório `projetoadvocacia`
- Preencha:
  - **Name:** projetoadvocacia
  - **Runtime:** Python
  - **Build Command:** `pip install -r requirements.txt`
  - **Start Command:** `gunicorn app:app`
- Clique em **"Create Web Service"**

Aguarde ~2 minutos e seu sistema estará online com uma URL pública!

---

## 💻 Rodar localmente

```bash
pip install -r requirements.txt
python app.py
```
Acesse: http://localhost:5000

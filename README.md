# Misterio em Cena - Automacao 100% Gratuita para YouTube

Este repositorio roda automaticamente todo dia no **GitHub Actions** sem precisar manter nenhum computador ou navegador ligado.

## O Que o Robo Faz:
1. Acorda todo dia as 12:00 (horario de Brasilia).
2. Escolhe ou gera uma nova historia inedita de misterio.
3. Cria a narracao de alta fidelidade usando **Edge-TTS** (Voz do Antonio, gratuita e natural).
4. Monta o video em formato Shorts (1080x1920) com **FFmpeg**.
5. Publica diretamente no seu canal do YouTube.

## Como Ativar:
1. Va em **Settings** > **Secrets and variables** > **Actions** neste repositorio.
2. Adicione as variaveis:
   - : Seu Client ID do Google Cloud
   - : Seu Client Secret do Google Cloud
   - : O token de conexao do seu canal

# -*- coding: utf-8 -*-
import os
import sys
import json
import time
import random
import asyncio
import subprocess
import requests

import edge_tts
from PIL import Image, ImageDraw, ImageFont
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

HISTORIAS = [
    {
        "id": "causo_porteira_antenor",
        "titulo": "O Causo da Porteira: O Que Bateu no Sítio #shorts",
        "titulo_thumb": "O QUE BATEU NO SÍTIO?",
        "descricao": "O relato aterrorizante de um senhorzinho no interior que presenciou o que nunca deveria ter visto no meio da noite.\n\nVocê teria coragem de morar sozinho no sertão ouvindo passos na madrugada?\n\nInscreva-se no canal para causos diários de mistério e lendas urbanas.\n\n#terror #shorts #lendasurbanas #historiasdeterror #causos #misterio #assombracao #contosdeterror",
        "tags": [
            "terror",
            "lendas urbanas",
            "causos",
            "historias de terror",
            "assombracao",
            "shorts",
            "causo de interior",
            "misterio"
        ],
        "cenas": [
            {
                "texto": "Seu Antenor vivia há mais de quarenta anos sozinho num casebre de madeira no interior de Minas Gerais.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Ele sempre avisava aos mais jovens da vila: depois que a neblina desce sobre a estrada de terra, ninguém deve olhar pro mato.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Mas numa terça-feira chuvosa, exatamente às duas da madrugada, os três cachorros de guarda começaram a ganir desesperados.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Não era latido de briga comum. Era um choro de pavor puro, recuando em direção à varanda da casa.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "O velho acendeu a lamparina de querosene, pegou a espingarda de chumbo e caminhou em passos lentos até a sala.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "Pela fresta da janela de madeira bruta, ele viu a porteira da entrada balançando, mesmo trancada com corrente pesada.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Foi quando a névoa se abriu no terreiro. Uma criatura com mais de dois metros e meio de altura estava imóvel.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "A criatura não possuía traços humanos no rosto. Dois olhos amarelados brilhavam no breu fitando a janela do velho.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "Passos lentos e pesados começaram a estalar no cascalho úmido, vindo em direção à porta de entrada da casa.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "O velho prendeu a respiração e sentiu um frio congelante atravessar as frestas do assoalho de tábua corrida.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "Três batidas secas e lentas ecoaram na madeira da porta: uma, duas, três vezes seguidas.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Seu Antenor caiu de joelhos com o terço na mão e rezou sem parar até os primeiros raios de sol surgirem no morro.",
                "img": "https://images.unsplash.com/photo-1516339901601-2e1b62dc0c45?w=1080&q=80"
            },
            {
                "texto": "Quando a manhã clareou, os cachorros haviam sumido e pegadas com três dedos profundos cobriam todo o terreiro.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Você teria coragem de passar uma noite sozinho nesse sítio? Comente o que você faria e se inscreva para mais causos.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            }
        ]
    },
    {
        "id": "causo_curva_caroneiro",
        "titulo": "A Curva da Noite: O Caroneiro Sem Rosto #shorts",
        "titulo_thumb": "O CARONEIRO DA SERRA",
        "descricao": "Um motorista experiente da serra antiga dá carona para alguém que nunca deveria ter subido na cabine.\n\nJá pegou carona ou deu carona de madrugada numa estrada deserta?\n\nInscreva-se no canal para não perder os causos de terror diários!\n\n#terror #shorts #lendasurbanas #estradadeterror #misterio #assombracao #historiasreais",
        "tags": [
            "terror",
            "lendas urbanas",
            "estrada",
            "caroneiro",
            "misterio",
            "shorts",
            "assombracao"
        ],
        "cenas": [
            {
                "texto": "Quem dirige de madrugada por rodovias estaduais abandonadas sabe que a solidão da estrada prega peças perigosas na mente.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Valdir era caminhoneiro há vinte anos e conhecia cada palmo da serra antiga, famosa pelo número de acidentes fatais.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Por volta das três da manhã, em meio a uma neblina tão grossa que mal se via a linha do asfalto, o farol iluminou alguém.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Era uma mulher vestida de sobretudo escuro, parada no acostamento íngreme dando sinal com o braço estendido.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Com pena de deixá-la no frio congelante da serra, Valdir encostou o caminhão e abriu a porta do passageiro.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "A mulher subiu em silêncio absoluto, mantendo a cabeça baixa sob um capuz úmido que cobria todo o seu rosto.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "O motorista tentou puxar assunto, perguntando para onde ela ia, mas só ouvia a respiração pesada e gélida ao seu lado.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "De repente, o rádio começou a chiar loucamente e o painel elétrico do caminhão piscou em tons avermelhados.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Ao olhar pelo espelho retrovisor interno, Valdir viu que por baixo do capuz não havia olhos nem boca, apenas uma cavidade oca.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Uma voz sussurrada ecoou direto na mente dele: Não passe da curva da figueira, foi lá que eu perdi minha vida.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Apavorado, Valdir pisou com força no freio. Quando o caminhão parou, o banco do passageiro estava completamente vazio.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Cinquenta metros à frente, exatamente na curva da figueira, uma barreira de pedras gigantes havia desmoronado sobre a pista.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Se ele não tivesse parado a tempo, o abismo teria sido o seu fim. A alma da serra o salvou ou o marcou para sempre?",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Deixe seu like se arrepiou e comente se você já teve uma experiência bizarra na estrada à noite.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            }
        ]
    },
    {
        "id": "causo_luz_mata_capoeirao",
        "titulo": "A Luz da Mata: O Encontro no Capoeirão #shorts",
        "titulo_thumb": "A LUZ DA MATA FECHADA",
        "descricao": "Um caçador solitário entra na mata de preservação e descobre que existem coisas na noite que o homem não pode desafiar.\n\nCausos e lendas do sertão brasileiro contados em detalhes.\n\nInscreva-se no canal para receber vídeos diários!\n\n#terror #shorts #causosrurais #lendasbrasileiras #matafechada #assombracao #misterio",
        "tags": [
            "terror",
            "causos",
            "lendas",
            "mata fechada",
            "assombracao",
            "shorts",
            "boitata",
            "curupira"
        ],
        "cenas": [
            {
                "texto": "Seu Tião conhecia as matas da bacia do Rio Doce como a palma da mão e nunca teve medo de bicho nem de escuridão.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Mas os antigos da redondeza sempre repetiam: na noite de lua minguante, a capoeira funda tem dono e ninguém deve caçar.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Confiante na sua pontaria, Tião embrenhou-se mata adentro por volta das onze da noite, acompanhado do seu cão farejador.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "Depois de uma hora de caminhada, o silêncio da floresta tornou-se absoluto. Nenhum grilo, nenhum sapo, nada cantava.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "O cachorro parou de repente, arrepiou o lombo inteiro e começou a chorar baixinho, colando o focinho nas pernas do dono.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Entre as copas das árvores centenárias, uma esfera de fogo azulada surgiu flutuando sem fazer ruído algum.",
                "img": "https://images.unsplash.com/photo-1516339901601-2e1b62dc0c45?w=1080&q=80"
            },
            {
                "texto": "O ar começou a esquentar rapidamente, trazendo um cheiro sufocante de cinzas quentes e folhas queimadas.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "A luz desceu até a altura dos arbustos e revelou uma silhueta de olhos incandescentes que encaravam direto na alma do caçador.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Tião tentou erguer o rifle, mas seus braços pesavam como chumbo fundido. Uma paralisia total tomou conta do seu corpo.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Um estalo ensurdecedor ecoou na mata, e a luz disparou em círculos pelas árvores, cercando os dois numa velocidade impossível.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "O caçador largou a arma no chão, fechou os olhos e recitou a Oração de São Bento em desespero profundo.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Quando reuniu forças para correr, cruzou a picada sem olhar para trás até bater os braços na porteira de saída.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Ele nunca mais pisou na mata à noite. E você, teria coragem de desafiar o dono da capoeira? Deixe seu comentário.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            }
        ]
    },
    {
        "id": "causo_poco_fundao",
        "titulo": "O Poço do Fundão: O Grito na Água Negra #shorts",
        "titulo_thumb": "O POÇO DO FUNDÃO",
        "descricao": "No fundo do pasto abandonado, um poço artesiano centenário esconde um segredo que acorda toda meia-noite.\n\nCausos reais e arrepiantes de fazendas antigas brasileiras.\n\nInscreva-se no canal para mais causos diários!\n\n#terror #shorts #causosassustadores #historiasdeterror #fazendaantiga #misterio #lendas",
        "tags": [
            "terror",
            "causos",
            "historias de terror",
            "poco artesiano",
            "fazenda",
            "shorts",
            "assombracao"
        ],
        "cenas": [
            {
                "texto": "Na velha fazenda Santa Rita, todos os peões sabiam: ninguém devia se aproximar do poço de pedra no fundo da invernada.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "O poço tinha mais de trinta metros de profundidade e foi lacrado com tábuas grossas após o trágico acidente de 1974.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Diziam que em noites frias de ventania, uma voz infantil chamava pelo nome das pessoas lá de dentro da água escura.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "O jovem caseiro Marcos, duvidando da conversa dos velhos, resolveu checar o local numa sexta-feira à noite.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Aproximando-se com a lanterna fraca, notou que a tampa de madeira havia sido empurrada de dentro para fora.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "A corrente de ferro pendurada estava esticada até o fundo, balançando em ritmo compassado sem vento nenhum.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Marcos inclinou o corpo com cuidado e apontou a luz para o fundo da escuridão do poço.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "Lá no fundo, a superfície da água negra refletiu dois olhos arregalados que subiam rapidamente pelas paredes de pedra.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "O som de dedos compridos arranhando a pedra molhada subiu num eco desesperador: clack, clack, clack.",
                "img": "https://images.unsplash.com/photo-1518709766631-a6a7f45921c3?w=1080&q=80"
            },
            {
                "texto": "Um grito agudo e abafado rasgou o silêncio da noite, congelando o sangue do rapaz dos pés à cabeça.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Ele recuou aos tropeços, caiu no chão de terra e correu em pânico até trancar todas as portas da sede.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Pela manhã, pegadas de mãos molhadas cobriam a borda do poço e seguiam até a janela do seu quarto.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Se você ouvisse seu nome num poço abandonado, você olharia? Deixe seu like e se inscreva no canal.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            }
        ]
    },
    {
        "id": "causo_casarao_cafe",
        "titulo": "O Casarão de Café: A Noiva da Meia-Noite #shorts",
        "titulo_thumb": "A NOIVA DO CASARÃO",
        "descricao": "As ruínas do casarão colonial guardam o choro de uma noiva que nunca chegou ao altar.\n\nCausos e lendas de construções antigas no Brasil.\n\nSiga nosso canal para não perder novos causos!\n\n#terror #shorts #lendasurbanas #casaraoantigo #historiasdeterror #noivadaestrada #misterio",
        "tags": [
            "terror",
            "casarao",
            "noiva",
            "lendas urbanas",
            "assombracao",
            "shorts",
            "fantasma"
        ],
        "cenas": [
            {
                "texto": "No alto de uma colina no interior paulista, as ruínas de um casarão de café do século dezenove atraem olhares curiosos.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "A lenda local afirma que a filha do barão faleceu misteriosamente horas antes do seu casamento em 1888.",
                "img": "https://images.unsplash.com/photo-1518709766631-a6a7f45921c3?w=1080&q=80"
            },
            {
                "texto": "Desde então, todo sábado de lua cheia, moradores avistam um vulto branco vagando pelos salões sem telhado.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Três amigos decidiram acampar perto das ruínas para gravar um vídeo e provar que a lenda não passava de boato.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "À meia-noite em ponto, o som claro de teclas de piano começou a ecoar entre as paredes de tijolo aparente.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "O detalhe aterrorizante: não existia piano algum naquele casarão há mais de oitenta anos.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Pelo visor da câmera do celular, um dos rapazes viu uma mulher esguia descendo lentamente a escadaria de mármore.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "O vestido de noiva estava em farrapos escuros, e um véu cobria um rosto pálido e sem expressão de vida.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "A figura parou no último degrau, virou a cabeça num ângulo anormal e olhou fixamente para o grupo.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "O ar ao redor da barraca caiu para temperaturas negativas e o cheiro doce de flores de velório tomou a colina.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Em desespero, os amigos abandonaram equipamentos, mochilas e correram até a rodovia sem olhar para trás.",
                "img": "https://images.unsplash.com/photo-1516339901601-2e1b62dc0c45?w=1080&q=80"
            },
            {
                "texto": "No dia seguinte, a gravação recuperada mostrava apenas a escadaria vazia com uma mensagem escrita na poeira: Ele me espera.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Teria coragem de visitar as ruínas à meia-noite? Comente sua resposta e se inscreva para mais causos.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            }
        ]
    },
    {
        "id": "causo_carroca_sem_cavalo",
        "titulo": "A Estrada Velha: A Carroça Sem Cavalo #shorts",
        "titulo_thumb": "A CARROÇA FANTASMA",
        "descricao": "Na encruzilhada da estrada de barro, o som de rodas de madeira range no silêncio da madrugada sem cavalo algum puxando.\n\nCausos rurais de arrepiar contados pelo homem do campo.\n\nInscreva-se no canal para causos diários!\n\n#terror #shorts #lendasurbanas #causosassustadores #misterio #assombracao",
        "tags": [
            "terror",
            "carroca fantasma",
            "causos rurais",
            "lendas urbanas",
            "shorts",
            "misterio"
        ],
        "cenas": [
            {
                "texto": "Antônio voltava a pé da venda do vilarejo por volta de uma hora da madrugada na estrada velha de cascalho.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "A escuridão da serra era tão profunda que ele dependia apenas de uma lanterna de pilhas gastas para iluminar seus passos.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Ao se aproximar da encruzilhada do cruzeiro velho, um rangido metálico começou a ecoar na curva mais adiante.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Era o som inconfundível de aros de ferro rangendo em rodas de madeira pesada: creck, creck, creck.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Chicotes invisíveis estalavam no ar e correntes enferrujadas sacudiam com força descomunal.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Antônio escondeu-se atrás de um mourão de cerca e apagou a luz tremendo de frio e medo.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "Pela poeira da estrada surgiu uma carroça de tábuas podres, avançando em velocidade assustadora.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Não havia nenhum animal atrelado ao varal. A carroça movia-se por uma força oculta e sinistra.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "No assento do condutor, uma silhueta de capa preta e chapéu de feltro olhava fixamente para a frente com olhos em brasa.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Uma rajada de vento glacial congelou as folhas da cerca e o cheiro sufocante de terra de cemitério invadiu o ar.",
                "img": "https://images.unsplash.com/photo-1516339901601-2e1b62dc0c45?w=1080&q=80"
            },
            {
                "texto": "A carroça passou a centímetros do rapaz e sumiu na curva seguinte sem deixar marcas de rodas na poeira.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Antônio correu até sua casa e nunca mais andou naquela estrada depois que a noite cai. Você teria coragem?",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            }
        ]
    },
    {
        "id": "causo_lobisomem_terreiro",
        "titulo": "O Causo do Terreiro: O Rastro da Quarta-Feira #shorts",
        "titulo_thumb": "O RASTRO NO TERREIRO",
        "descricao": "Na calada da noite de quarta para quinta, um rosnado gutural ronda o galinheiro e deixa marcas profundas na madeira.\n\nCausos e relatos assustadores do interior brasileiro.\n\nInscreva-se para mais causos arrepiantes todos os dias!\n\n#terror #shorts #lobisomem #lendasurbanas #causosdeterror #assombracao",
        "tags": [
            "terror",
            "lobisomem",
            "causo de fazenda",
            "lendas urbanas",
            "shorts",
            "misterio"
        ],
        "cenas": [
            {
                "texto": "Dona Maria acordou no meio da noite com o alvoroço ensurdecedor das galinhas no quintal do sítio.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "O relógio de parede marcava exatamente três e quinze da madrugada de uma quinta-feira fria.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "Seu esposo pegou o facão e a lanterna e saiu na ponta dos pés para averiguar o galinheiro.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "No meio do terreiro de terra batida, uma respiração pesada e farejante fazia o chão vibrar levemente.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "A luz da lanterna revelou um animal enorme, de pelo escuro e espesso, com mais de dois metros de altura.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "O monstro estava apoiado sobre duas patas traseiras, rasgando as tábuas do poleiro com garras afiadas.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Quando sentiu o feixe de luz, a criatura virou a cabeça devagar. Seus olhos vermelhos queimavam no escuro.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "Não era focinho de cão nem de porco selvagem: tinha traços bizarros que lembravam uma face humana deformada.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "O velho deu dois passos para trás, engoliu a seco e bateu o facão com força no mourão de ferro.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "A besta soltou um uivo rouco e agudo que fez todos os cães da vizinhança silenciarem imediatamente.",
                "img": "https://images.unsplash.com/photo-1516339901601-2e1b62dc0c45?w=1080&q=80"
            },
            {
                "texto": "Num salto inacreditável, a criatura venceu a cerca de arame farpado e desapareceu nas sombras do cafezal.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Na manhã seguinte, um vizinho idoso apareceu mancando com ferimentos profundos no braço esquerdo.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Você acredita em lobisomem? Deixe seu like e comente sua história de terror nos comentários.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            }
        ]
    },
    {
        "id": "causo_sombra_figueira",
        "titulo": "A Sombra da Figueira Brava: O Vulto de Chapéu #shorts",
        "titulo_thumb": "O VULTO DA FIGUEIRA",
        "descricao": "Debaixo da figueira brava centenária na divisa das fazendas, quem senta para descansar nunca mais levanta o mesmo.\n\nCausos e lendas arrepiantes do Brasil profundo.\n\nInscreva-se no canal para acompanhar todos os causos!\n\n#terror #shorts #causosreais #lendasurbanas #assombracao #historiasdemisterio",
        "tags": [
            "terror",
            "figueira brava",
            "causos",
            "lendas urbanas",
            "shorts",
            "assombracao"
        ],
        "cenas": [
            {
                "texto": "Na divisa entre os municípios de Ouro Fino e Pouso Alegre, existe uma figueira centenária temida por todos os moradores.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "Os galhos retorcidos da árvore cobrem quase cinquenta metros de sombra densa mesmo nos dias de sol escaldante.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Conta-se que um viajante foi enforcado naquele mesmo galho mais grosso no final dos anos de 1920.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Desde essa época, quem passa por ali após as seis da tarde relata sentir um peso sufocante sobre os ombros.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Numa tarde de domingo, o ciclista Leandro resolveu parar debaixo da copa da figueira para beber água.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Assim que desceu da bicicleta, percebeu que as folhas no alto pararam de balançar, como se o tempo congelasse.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Um sussurro fino desceu direto dos galhos mais altos chamando pelo seu nome com clareza cristalina.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "Ao erguer a cabeça, viu uma corda de sisal pendurada balançando lentamente a poucos metros do seu rosto.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Dentro do laço da corda, dois olhos vazios e cinzentos fitavam seus movimentos com sede de companhia.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Uma mão gélida tocou a nuca do rapaz, provocando um espasmo incontrolável que o jogou no chão de terra.",
                "img": "https://images.unsplash.com/photo-1518709766631-a6a7f45921c3?w=1080&q=80"
            },
            {
                "texto": "Leandro abandonou a bicicleta para trás e correu aos tropeços por dois quilômetros até avistar as primeiras luzes da cidade.",
                "img": "https://images.unsplash.com/photo-1516339901601-2e1b62dc0c45?w=1080&q=80"
            },
            {
                "texto": "Quando a polícia voltou no local no dia seguinte, a bicicleta estava intacta pendurada a dez metros de altura na árvore.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "Você pararia debaixo dessa árvore? Deixe seu like e se inscreva no canal para mais lendas urbanas.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            }
        ]
    }
]

def carregar_historico():
    if os.path.exists("historico.json"):
        try:
            with open("historico.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def salvar_historico(historico):
    try:
        with open("historico.json", "w", encoding="utf-8") as f:
            json.dump(historico, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Erro ao salvar historico:", e)

def obter_duracao(caminho_audio: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", caminho_audio
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(res.stdout.strip())
    except Exception:
        return 8.0

def gerar_thumbnail(titulo_destaque: str, img_url: str, output_path: str):
    print("[1/5] Gerando miniatura (thumbnail) de alto impacto...")
    try:
        r = requests.get(img_url, timeout=12)
        base = Image.open(requests.compat.BytesIO(r.content)).convert("RGB")
        base = base.resize((1080, 1920), Image.Resampling.LANCZOS)
    except Exception:
        base = Image.new("RGB", (1080, 1920), color=(8, 6, 12))

    overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    # Vinheta superior e inferior
    for y in range(450):
        alpha = int(220 * (1 - y / 450))
        draw.line([(0, y), (1080, y)], fill=(0, 0, 0, alpha))
    for y in range(1250, 1920):
        alpha = int(240 * ((y - 1250) / 670))
        draw.line([(0, y), (1080, y)], fill=(0, 0, 0, alpha))
    
    # Caixa central para o titulo
    draw.rectangle([50, 800, 1030, 1150], fill=(0, 0, 0, 205), outline=(220, 20, 20, 255), width=6)
    # Badge do topo
    draw.rectangle([200, 140, 880, 230], fill=(180, 0, 0, 240), outline=(255, 255, 255, 255), width=4)

    base = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
    draw_base = ImageDraw.Draw(base)

    try:
        font_badge = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    except Exception:
        font_badge = ImageFont.load_default()
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    draw_base.text((540, 185), "HISTÓRIAS MACABRAS", fill="white", anchor="mm", font=font_badge)
    draw_base.text((540, 920), titulo_destaque, fill="yellow", anchor="mm", font=font_title)
    draw_base.text((540, 1030), "NÃO ASSISTA SOZINHO!", fill="white", anchor="mm", font=font_sub)
    draw_base.text((540, 1780), "RELATOS REAIS DO INTERIOR", fill="#ff3333", anchor="mm", font=font_sub)

    base.save(output_path, "JPEG", quality=90)
    print(f"Thumbnail salva: {output_path}")

async def montar_cenas_video(historia: dict, output_path: str):
    print(f"[2/5] Produzindo narracao e cenas sincronizadas frase a frase...")
    cenas = historia["cenas"]
    voice = "pt-BR-AntonioNeural"
    clips = []
    duracao_total = 0.0

    for idx, cena in enumerate(cenas):
        audio_clip = f"cena_{idx}_audio.mp3"
        img_clip = f"cena_{idx}_img.jpg"
        video_clip = f"cena_{idx}_video.mp4"

        # 1. Narra a fala da cena com voz grave pausada
        comm = edge_tts.Communicate(cena["texto"], voice, rate="-6%", pitch="-2Hz")
        await comm.save(audio_clip)

        # 2. Baixa imagem de alta definicao correspondente a cena
        if not os.path.exists(img_clip):
            try:
                r = requests.get(cena["img"], timeout=15)
                with open(img_clip, "wb") as f:
                    f.write(r.content)
            except Exception:
                # Fallback imagem sombria
                subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x08080f:s=1080x1920:d=1", "-vframes", "1", img_clip], check=True)

        duracao = obter_duracao(audio_clip)
        duracao_total += duracao
        print(f"  Cena {idx+1}/{len(cenas)}: duracao {duracao:.2f}s")

        # 3. Quebra de legenda dinamica em duas linhas sem quebrar palavras
        palavras = cena["texto"].split()
        meio = len(palavras) // 2
        l1 = " ".join(palavras[:meio]).replace("'", "").replace(":", "").replace('"', '')
        l2 = " ".join(palavras[meio:]).replace("'", "").replace(":", "").replace('"', '')

        frames_total = int(duracao * 30)
        # Ken Burns zoom suave puxando para o centro
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            f"zoompan=z='min(zoom+0.0012,1.22)':d={frames_total}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,"
            "drawbox=x=0:y=0:w=1080:h=1920:color=black@0.20:t=fill,"
            "drawbox=x=0:y=1380:w=1080:h=320:color=black@0.65:t=fill,"
            f"drawtext=text='{l1}':fontcolor=white:fontsize=46:x=(w-text_w)/2:y=1440,"
            f"drawtext=text='{l2}':fontcolor=yellow:fontsize=46:x=(w-text_w)/2:y=1510"
        )

        cmd_clip = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", img_clip,
            "-i", audio_clip,
            "-vf", vf,
            "-t", f"{duracao:.2f}",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            video_clip
        ]
        subprocess.run(cmd_clip, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        clips.append(video_clip)

    # 4. Arquivo de concatenacao
    with open("lista_cenas.txt", "w") as f:
        for c in clips:
            f.write("file '" + str(c) + "'\n")

    # 5. Concatena os clipes de video
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", "lista_cenas.txt",
        "-c", "copy",
        "video_sem_musica.mp4"
    ], check=True)

    # 6. Trilha sonora ambiente de suspense e terror
    dur_int = int(duracao_total) + 5
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "anoisesrc=c=pink:r=44100:a=0.06",
        "-f", "lavfi", "-i", f"sine=frequency=55:duration={dur_int}",
        "-f", "lavfi", "-i", f"sine=frequency=116:duration={dur_int}",
        "-filter_complex",
        "[0:a]lowpass=f=180,volume=0.5[wind];"
        "[1:a]volume=0.25[sub];"
        "[2:a]volume=0.04,tremolo=f=0.4:d=0.6[eerie];"
        "[wind][sub][eerie]amix=inputs=3:duration=first[out]",
        "-map", "[out]", "-t", str(dur_int),
        "trilha_terror.mp3"
    ], check=True)

    # 7. Badge superior "HISTORIAS MACABRAS / Se tiver coragem, nos siga"
    vf_badge = (
        "drawbox=x=(w-640)/2:y=120:w=640:h=90:color=red@0.9:t=fill,"
        "drawtext=text='HISTÓRIAS MACABRAS':fontcolor=white:fontsize=44:x=(w-text_w)/2:y=140,"
        "drawtext=text='Se tiver coragem, nos siga':fontcolor=yellow:fontsize=36:x=(w-text_w)/2:y=230:box=1:boxcolor=black@0.85:boxborderw=8"
    )

    # 8. Masterizacao final com audio balanceado
    cmd_final = [
        "ffmpeg", "-y",
        "-i", "video_sem_musica.mp4",
        "-i", "trilha_terror.mp3",
        "-filter_complex",
        f"[0:v]{vf_badge}[v_out];"
        "[0:a]volume=1.0[voz];"
        "[1:a]volume=0.18[musica];"
        "[voz][musica]amix=inputs=2:duration=first[a_mix]",
        "-map", "[v_out]",
        "-map", "[a_mix]",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "25", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        output_path
    ]
    subprocess.run(cmd_final, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"[3/5] Video final montado com sucesso ({duracao_total:.2f}s): {output_path}")

def upload_youtube(video_path: str, thumb_path: str, tema: dict):
    print("[4/5] Conectando com a API do YouTube...")
    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")

    if not client_id or not client_secret or not refresh_token:
        print("AVISO: Chaves do YouTube nao configuradas nas variaveis de ambiente.")
        return

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret
    )

    youtube = build("youtube", "v3", credentials=creds)

    print(f"[5/5] Enviando '{tema['titulo']}' para o YouTube Shorts...")
    body = {
        "snippet": {
            "title": tema["titulo"],
            "description": tema["descricao"],
            "tags": tema["tags"],
            "categoryId": "27"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()

    video_id = response.get("id")
    print(f"Sucesso absoluto! Video postado no YouTube: https://youtube.com/shorts/{video_id}")

    # Tentativa de aplicar thumbnail personalizada
    if thumb_path and os.path.exists(thumb_path):
        try:
            print("Aplicando thumbnail personalizada no video...")
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumb_path, mimetype="image/jpeg")
            ).execute()
            print("Thumbnail personalizada aplicada com sucesso!")
        except Exception as e:
            print(f"Nota: Miniatura personalizada requer canal verificado com telefone no YouTube ({e})")

def main():
    historico = carregar_historico()
    titulos_postados = set(item.get("id") or item.get("titulo") for item in historico)

    disponiveis = [h for h in HISTORIAS if h["id"] not in titulos_postados]
    if not disponiveis:
        print("Todas as historias do catalogo ja foram postadas! Reiniciando o ciclo com causos reciclados...")
        disponiveis = HISTORIAS
        historico = []

    tema = disponiveis[0]
    print(f"Causo selecionado para a publicacao de hoje: {tema['titulo']}")

    thumb_file = "thumb_final.jpg"
    gerar_thumbnail(tema["titulo_thumb"], tema["cenas"][0]["img"], thumb_file)

    video_file = "video_final.mp4"
    asyncio.run(montar_cenas_video(tema, video_file))
    upload_youtube(video_file, thumb_file, tema)

    # Atualiza historico
    historico.append({
        "id": tema["id"],
        "titulo": tema["titulo"],
        "postado_em": time.strftime("%Y-%m-%d %H:%M:%S")
    })
    salvar_historico(historico)
    print("Historico de publicacoes atualizado com sucesso!")

if __name__ == '__main__':
    main()

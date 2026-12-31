# Roteiro Técnico de Cutscene — Introdução *Investigando*

Este roteiro foi estruturado em **4 tomadas (shots)** com duração total sugerida de **40 segundos** (30 fps), mantendo a identidade visual de **Ambientes 3D Mansão Clássica** (`#4A3525` carvalho escuro, `#6B1D26` veludo bordô, `#C5A059` latão envelhecido, `#EAE4D7` marfim clássico) e os personagens já referenciados no projeto (**Sr. Rico**, **Assassino Anônimo** e os 8 suspeitos: *Madame Violeta, Delegado Moura, Dra. Verde, Sr. Marinho, Coronel Brandão, Dona Branca, Professor Lima e Srta. Rosa*).

---

## Tabela Resumo das Tomadas

| Shot | Tempo | Duração | Frames (30 fps) | Foco Narrativo | Movimento de Câmera |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **01** | `00:00–00:10` | 10s | `1–300` | Perseguição saindo da garagem | *Tracking* lateral + *Dolly* para fora |
| **02** | `00:10–00:21` | 11s | `301–630` | Arrasto do corpo, abandono e fuga | Plano médio aberto -> *Crane* suave |
| **03** | `00:21–00:32` | 11s | `631–960` | Suspeitos ao redor do corpo | *Orbit* circular de 120° em ângulo alto |
| **04** | `00:32–00:40` | 8s | `961–1200` | Encerramento com perguntas na tela | *Push-in* lento + *Fade* para placa |

---

## Shot 01 — Fuga e Perseguição (`00:00–00:10`)
* **Cenário & Iluminação:** Garagem com portas duplas de madeira entreabertas; luz âmbar quente (`2800K`) das arandelas contrastando com neblina azul-noturna (`#1B2C44`) do exterior.
* **Ação & Atuação:**
  * `00:00–00:03`: O **Sr. Rico** surge em pânico pelo vão entre as portas, tropeça levemente no piso com marcas de pneu e dispara em corrida para o pátio externo.
  * `00:03–00:07`: O **Assassino Anônimo** atravessa a soleira logo atrás, capa bordô esvoaçando e passo firme, encurtando a distância.
  * `00:07–00:10`: Ambos saem do quadro principal em direção à névoa externa enquanto o vento balança levemente as cortinas das janelas superiores.
* **Câmera:** Posicionada na diagonal externa da garagem, acompanhando a corrida em *tracking* baixo com leve *shake* orgânico.

## Shot 02 — Arrasto, Abandono e Fuga (`00:10–00:21`)
* **Cenário & Iluminação:** Interior da garagem reaberto em plano amplo; foco de luz quente sobre o centro do piso de concreto/pedra e a bancada de ferramentas à direita.
* **Ação & Atuação:**
  * `00:10–00:16`: O **Assassino Anônimo** puxa o **Sr. Rico** (já inerte/inconsciente, sem gore explícito para manter classificação indicativa acessível) pelos ombros/braços até o centro da garagem, deixando um rastro sutil no chão.
  * `00:16–00:18`: Solta o corpo com peso realista (*hip drop* e acomodação das pernas).
  * `00:18–00:21`: Olha rapidamente para os lados, recua até as portas duplas e desaparece na escuridão exterior.
* **Câmera:** *Wide/Medium-Wide* estático com leve *pan* acompanhando a saída do assassino; ao final, *tilt* sutil para o corpo no chão.

## Shot 03 — Cerco dos Suspeitos (`00:21–00:32`)
* **Cenário & Iluminação:** Mesma garagem com luz de *key* âmbar dramática sobre o corpo e *rim lights* frios vindos da porta aberta.
* **Ação & Atuação:**
  * Os 8 suspeitos entram em ondas curtas e formam um semicírculo ao redor do **Sr. Rico** (deixando a frente da câmera livre para leitura): *Madame Violeta, Delegado Moura, Dra. Verde, Sr. Marinho, Coronel Brandão, Dona Branca, Professor Lima e Srta. Rosa*.
  * Reações escalonadas: mãos na boca, olhares desconfiados entre si, postura defensiva e micro-movimentos de cabeça (evitando poses estáticas).
* **Câmera:** *Crane/Orbit* em arco ao redor do grupo, fechando levemente no centro para destacar o contraste entre a vítima e os rostos suspeitos.

## Shot 04 — Gancho de Investigação (`00:32–00:40`)
* **Cenário & Iluminação:** O grupo permanece congelado em silêncio tenso enquanto o fundo escurece progressivamente (`#0F0704`) com vinheta.
* **Texto na Tela (ordem de entrada):**
  1. `"E agora?"`
  2. `"Quem matou o Sr. Rico?"`
  3. `"Em qual cômodo da mansão o crime ocorreu?"`
  4. `"Qual foi a arma do crime?"`
  5. `"Comece agora investigando este assassinato."`
* **Tipografia & Composição:** Serifada clássica em dourado/marfim (`#F7CB59` / `#EAE4D7`) com contorno escuro e placa inspirada no ícone do jogo, centralizada com *ease-out*.

---

## Especificações para o MCP do Blender (via ChatGPT Astra 6.3)

Use este bloco como payload de instrução para orquestrar cenas, *armatures*, câmeras e *compositor* no MCP:

```json
{
  "project": "Investigando_Intro",
  "fps": 30,
  "resolution": [1920, 1080],
  "color_management": {
    "view_transform": "AgX",
    "look": "AgX - Medium High Contrast"
  },
  "collections": {
    "env": "Garagem_Mansao",
    "chars": ["Sr_Rico", "Assassino_Anonimo"],
    "suspects": [
      "Madame_Violeta",
      "Delegado_Moura",
      "Dra_Verde",
      "Sr_Marinho",
      "Coronel_Brandao",
      "Dona_Branca",
      "Professor_Lima",
      "Srta_Rosa"
    ],
    "cameras": ["Cam_Shot01", "Cam_Shot02", "Cam_Shot03", "Cam_Shot04"]
  },
  "shots": [
    {
      "id": "Shot01",
      "start_frame": 1,
      "end_frame": 300,
      "camera": "Cam_Shot01",
      "actions": [
        {"rig": "Sr_Rico", "clip": "Run_Panic_ExitGarage", "start": 1, "blend_in": 4},
        {"rig": "Assassino_Anonimo", "clip": "Run_Pursuit_ExitGarage", "start": 28, "blend_in": 4}
      ]
    },
    {
      "id": "Shot02",
      "start_frame": 301,
      "end_frame": 630,
      "camera": "Cam_Shot02",
      "actions": [
        {"rig": "Assassino_Anonimo", "clip": "Drag_Body_Center", "start": 301, "constraint": "ChildOf_Sr_Rico_Torso"},
        {"rig": "Sr_Rico", "clip": "Dragged_To_Floor_Settle", "start": 301},
        {"rig": "Assassino_Anonimo", "clip": "LookAround_And_Exit", "start": 485}
      ]
    },
    {
      "id": "Shot03",
      "start_frame": 631,
      "end_frame": 960,
      "camera": "Cam_Shot03",
      "layout": "Circle_Around_Body_Radius_3.2m_FrontGap_Deg_45",
      "actions": [
        {"group": "suspects", "clip": "Idle_Suspicious_LookAt_Body", "start": 631, "phase_offset_frames": 12}
      ]
    },
    {
      "id": "Shot04",
      "start_frame": 961,
      "end_frame": 1200,
      "camera": "Cam_Shot04",
      "overlay_sequence": [
        {"frame": 970, "text": "E agora?"},
        {"frame": 1005, "text": "Quem matou o Sr. Rico?"},
        {"frame": 1045, "text": "Em qual cômodo da mansão o crime ocorreu?"},
        {"frame": 1090, "text": "Qual foi a arma do crime?"},
        {"frame": 1135, "text": "Comece agora investigando este assassinato."}
      ]
    }
  ]
}
```

## Checklist Rápido Antes de Renderizar no Blender
1. **Origem e Escala:** aplique `Ctrl+A` (*Scale*) em todos os *rigs* e confirme que o piso da garagem está em `Z = 0` para evitar deslize (*foot sliding*) durante a corrida e o arrasto.
2. **Restrição do Arrasto (Shot 02):** use um *Copy Transforms* ou *Child Of* temporário com *Influence* animada entre as mãos do assassino e o `torso/hips` do Sr. Rico, evitando *IK snapping*.
3. **Colisão da Capa:** ative *Cloth Collision* simplificada (ou *bone-driven* para estabilidade em MCP) no Assassino para não atravessar o corpo ao soltar.
4. **Sequencer / Compositor:** renderize os textos do **Shot 04** em camada separada (*Alpha Over*) para facilitar tradução ou ajustes de leitura sem re-renderizar a garagem.
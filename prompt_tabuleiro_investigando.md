# Prompt para Geração do Tabuleiro Isométrico — *Investigando*

> Documento criado a partir da análise das regras clássicas de **Detetive (Estrela)** e da identidade visual das **11 cartas de local** em `assets/images/locais/`.
>
> **Ferramenta alvo:** Nano Banana (com suporte a imagens de referência).

---

## 1. Análise das Regras Originais (Detetive / Estrela) → Impacto no Tabuleiro

Com base nas regras clássicas do **Detetive (Estrela)**, cada regra física do jogo impõe requisitos diretos de *design* no tabuleiro para que a imagem gerada seja não apenas bonita, mas **funcionalmente jogável**:

| Regra do Detetive Original | Como Foi Adaptada ao Tabuleiro de *Investigando* |
|---|---|
| **Movimentação por dados (apenas ortogonal)** | Corredores compostos por uma **grade clara de ladrilhos quadrados** (linhas visíveis para contagem de passos). Sem caminhos diagonais. |
| **Sem pular ou dividir casa com outro peão** | Corredores com largura mínima de **2 a 3 casas** ao redor da mansão e **anel central amplo** em volta do `Hall Central`, evitando congestionamento permanente. |
| **Entrar/sair somente pelas portas oficiais** | Cada entrada é destacada por uma **porta aberta + seta direcional dourada/marfim pintada na casa do corredor** adjacente apontando para dentro do cômodo (equivalente às clássicas setas brancas do Detetive). |
| **Bloqueio de porta** | Cômodos grandes e de alto tráfego receberam **02 entradas** em pontos diferentes do corredor, evitando que um único peão tranque o acesso a um ambiente-chave. |
| **Passagens secretas nos cantos opostos** | Os **04 locais nas extremidades (cantos)** formam **02 pares opostos** com medalhões de passagem secreta no piso (ícone + cor pareada + rótulo indicando o destino oposto) e arcos sutis de indicação na moldura externa. |
| **Palpites exigem estar dentro de um cômodo** | Todos os 11 ambientes possuem **área interna aberta de piso** (além da mobília nas bordas/paredes) para acomodar vários peões e miniaturas de armas simultaneamente. |
| **Envelope Confidencial** | Como o `HALL CENTRAL` ocupa o coração da mansão como local jogável (diferente do tabuleiro clássico onde o centro é apenas o envelope), foi previsto um **encaixe/bandeja de veludo e latão `"ENVELOPE CONFIDENCIAL"` integrado à moldura inferior frontal**, mantendo o centro limpo e fiel à arte do jogo. |
| **Casas de partida nas bordas** | **6 medalhões iniciais coloridos** (bordô, dourado, verde-esmeralda, azul-ardósia, marfim e ameixa) distribuídos em extremidades externas do corredor, prontos para receber os peões dos suspeitos. |

---

## 2. Arquitetura Espacial do Tabuleiro (11 Locais)

O tabuleiro é um **quadrado rotacionado em perspectiva isométrica (45° / vista de maquete em corte transversal — *dollhouse cutaway*)**:

- As **paredes do fundo** (faces Noroeste e Nordeste) são mais altas para exibir detalhes arquitetônicos ricos (janelas noturnas, retratos, cortinas, estantes).
- As **paredes frontais** (faces Sudoeste e Sudeste) são **rebaixadas/cortadas limpas** para que **nenhum piso, porta, seta de entrada ou casa do corredor fique escondido**.

### Mapa Esquemático (Vista Isométrica em Losango)

```text
                         [ NORTE / TOPO ]
                       ╔══════════════════╗
                       ║ JARDIM DE INVERNO║  (1 entrada | ⇄ ESCRITÓRIO [Emblema A - Âmbar])
                       ╚═════════╦════════╝
                 ╔════════════╗  ▼  ╔═════════════╗
                 ║  SALÃO DE  ║ ··· ║   SALA DE   ║
                 ║   FESTAS   ║ ··· ║   MÚSICA    ║
                 ║(2 entradas)║ ··· ║ (2 entradas)║
                 ╚═══╦════╦═══╝ ··· ╚══╦══════╦═══╝
                     ▼    ▼     ···    ▼      ▼
  [ OESTE / ESQ. ]  ·······························  [ LESTE / DIR. ]
 ╔════════════════╗ ········ ╔════════════╗ ········ ╔════════════════╗
 ║ ÁREA DA PISCINA║ ······▶  ║    HALL    ║ ◀······  ║     ADEGA      ║
 ║ (1 entrada)    ║ ········ ║  CENTRAL   ║ ········ ║  (1 entrada)   ║
 ║ ⇄ ADEGA [B]    ║ ······▶  ║(2 entradas)║ ◀······  ║ ⇄ PISCINA [B]  ║
 ╚════════════════╝ ········ ╚════════════╝ ········ ╚════════════════╝
                     ▲    ▲     ···    ▲      ▲
                 ╔═══╩════╩═══╗ ··· ╔══╩══════╩═══╗
                 ║   QUARTO   ║ ··· ║   SALA DE   ║
                 ║ PRINCIPAL  ║ ··· ║   JANTAR    ║
                 ║(1 entrada) ║ ··· ║ (2 entradas)║
                 ╚════════════╝ ··· ╚══════╦══════╝
                 ╔════════════╗     ╔══════╩══════╗
                 ║ BIBLIOTECA ║ ··· ║   COZINHA   ║
                 ║(2 entradas)║ ··· ║ (1 entrada) ║
                 ╚════════════╝  ▲  ╚═════════════╝
                       ╔═════════╩════════╗
                       ║    ESCRITÓRIO    ║  (1 entrada | ⇄ JARDIM DE INVERNO [Emblema A - Âmbar])
                       ╚══════════════════╝
                          [ SUL / BASE ]

Legenda:
  ▼ ▲ ▶ ◀  = Entradas oficiais com setas direcionais (16 entradas no total)
  ···       = Grade ortogonal de ladrilhos de corredor (2 a 3 casas de largura)
  [A]       = Par Secreto Âmbar/Dourado: JARDIM DE INVERNO ⇄ ESCRITÓRIO
  [B]       = Par Secreto Turquesa/Esmeralda: ÁREA DA PISCINA ⇄ ADEGA
```

### Distribuição de Entradas e Passagens Secretas

| # | Local | Posição no Losango | Entradas de Corredor | Passagem Secreta |
|---|---|---|---|---|
| 1 | **JARDIM DE INVERNO** | Canto Norte (Topo) | **1 entrada** | `⇄ ESCRITÓRIO` (Emblema **A** — Âmbar/Dourado) |
| 2 | **ADEGA** | Canto Leste (Direita) | **1 entrada** | `⇄ ÁREA DA PISCINA` (Emblema **B** — Turquesa/Esmeralda) |
| 3 | **ESCRITÓRIO** | Canto Sul (Base) | **1 entrada** | `⇄ JARDIM DE INVERNO` (Emblema **A** — Âmbar/Dourado) |
| 4 | **ÁREA DA PISCINA** | Canto Oeste (Esquerda) | **1 entrada** | `⇄ ADEGA` (Emblema **B** — Turquesa/Esmeralda) |
| 5 | **SALÃO DE FESTAS** | Ala Noroeste (entre Piscina e Jardim) | **2 entradas** | — |
| 6 | **SALA DE MÚSICA** | Ala Nordeste (entre Jardim e Adega) | **2 entradas** | — |
| 7 | **SALA DE JANTAR** | Ala Nordeste/Sudeste (entre Música e Cozinha) | **2 entradas** | — |
| 8 | **COZINHA** | Ala Sudeste (próxima à Adega e Escritório) | **1 entrada** | — |
| 9 | **BIBLIOTECA** | Ala Sudoeste (próxima ao Escritório) | **2 entradas** | — |
| 10 | **QUARTO PRINCIPAL** | Ala Sudoeste (entre Piscina e Biblioteca) | **1 entrada** | — |
| 11 | **HALL CENTRAL** | Centro da Mansão | **2 entradas** *(em lados opostos)* | — |

- **Balanço tático:** **5 locais com 2 entradas** (`Salão de Festas`, `Sala de Música`, `Sala de Jantar`, `Biblioteca`, `Hall Central`) + **6 locais com 1 entrada** (`Jardim de Inverno`, `Adega`, `Escritório`, `Área da Piscina`, `Quarto Principal`, `Cozinha`) = **11 locais / 16 entradas oficiais**.

---

## 3. Resumo Visual Extraído das 11 Cartas de Referência

Estética compartilhada por **todas as imagens**: ilustração 2D detalhada com contornos limpos em tinta sépia/marrom escuro, paleta clássica de mansão europeia/vitoriana de mistério (madeira nogueira, latão envelhecido, bordô, creme, verde-escuro, azul-ardósia noturno e iluminação âmbar de velas/arandelas), textura sutil de pergaminho e moldura de madeira escura com cantoneiras douradas.

1. **ADEGA** (`carta_adega.jpeg`): piso de pedra irregular cinza-bege, arcos e abóbadas de tijolo aparente, portão arqueado de ferro, barris de carvalho empilhados e de pé, estantes de garrafas de vinho, mesa redonda com taças e caderno aberto, lanternas de ferro com chama quente.
2. **ÁREA DA PISCINA** (`carta_area_piscina.jpeg`): área externa ao crepúsculo estrelado, terraço de pedra clara, piscina retangular azul-turquesa iluminada com escada metálica, espreguiçadeiras creme com toalhas, guarda-sol bege, mesinha com lanterna, loggia com arcos iluminados, balaustrada com vasos de flores e ciprestes.
3. **BIBLIOTECA** (`carta_biblioteca.jpeg`): assoalho de madeira com tapete persa bordô, estantes altas com livros e escada de madeira, lareira acesa com retrato clássico acima, duas poltronas capitonê vinho, mesa com **luminária de banqueiro verde**, globo terrestre antigo e janela noturna azulada.
4. **COZINHA** (`carta_cozinha.jpeg`): ladrilhos creme/cinza com losangos escuros, paredes claras com nicho de tijolos sobre pia branca funda, fogão preto grande com coifa escura, **suporte suspenso com panelas de cobre**, ilha central de madeira com vegetais/tábua/faca, prateleiras e despensa cheias de potes, lanternas pendentes quentes.
5. **ESCRITÓRIO** (`carta_escritorio.jpeg`): piso parquet com tapete persa bordô, paredes em boiserie de madeira escura, **cofre de aço cinza-azulado entreaberto** com documentos dentro, escrivaninha com abajur amarelo, **máquina de escrever antiga** e pasta de couro, poltrona bordô, papéis caídos no chão e documentos na parede, cortinas verde-oliva.
6. **HALL CENTRAL** (`carta_hall_central.jpeg`): mármore claro em losangos com mosaico dourado/bege/bordô ao centro, **fonte redonda de pedra em 3 níveis** com água azul, grande escadaria dupla de madeira com tapete vermelho, relógio de pêndulo antigo (*grandfather clock*), colunas creme, lustre de cristal dourado e vasos de plantas.
7. **JARDIM DE INVERNO** (`carta_jardim_de_inverno.jpeg`): estufa vitoriana de vidro com estrutura curva de ferro verde-escuro (em corte aberto/semitransparente no tabuleiro), **fonte central de 3 níveis** cercada por caminho de pedras, grama verde e plantas tropicais floridas, 4 poltronas de vime com almofadas creme e lanternas pendentes quentes.
8. **QUARTO PRINCIPAL** (`carta_quarto_principal.jpeg`): parquet com tapete persa, papel de parede damasco marrom-dourado, **cama de dossel** com 4 colunas esculpidas e cortinas creme/marrom, penteadeira com espelho triplo e caixa de joias aberta, lareira acesa com poltrona clássica, cortinas bordô e abajures quentes.
9. **SALA DE MÚSICA** (`carta_sala_de_musica.jpeg`): parquet com tapete persa bordô, boiserie escura com molduras douradas, **harpa dourada**, violoncelo, **gramofone com corneta dourada**, piano vertical encostado na parede, estantes de partitura, sofá/recamier e poltronas de veludo vinho, lareira com espelho dourado e cortinas bordô.
10. **SALA DE JANTAR** (`carta_sala_jantar.jpeg`): parquet com tapete persa bordô, boiserie escura com retratos clássicos, **longa mesa de jantar posta** com caminho de mesa rendado, pratos, taças e candelabros acesos, 6 cadeiras creme, aparador ao fundo com baixelas de prata e fruteiras, lareira acesa e lustre de cristal.
11. **SALÃO DE FESTAS** (`carta_salao_de_festas.jpeg`): **piso xadrez diagonal preto e branco de mármore brilhante**, paredes creme com boiserie dourada e grandes janelas com cortinas bordô, **piano de cauda preto**, mesa de banquete branca com cadeiras bordô (**uma cadeira caída como pista sutil!**), aparador floral e grandioso lustre de cristal.

---

## 4. Prompt Principal para o Nano Banana (Inglês — Máxima Fidelidade)

> **Dica:** Envie as **11 imagens de `assets/images/locais/` como imagens de referência** junto com este prompt, para que o modelo reproduza fielmente a arte, iluminação, mobília e moldura. Use proporção **`1:1`** (quadrada — ideal para o losango isométrico) ou **`4:3`**.

```text
Create a highly detailed, top-quality illustrated isometric board game map for the mystery deduction game "INVESTIGANDO" (inspired by the classic board game Clue / Detetive da Estrela), using the exact visual style, linework, textures, lighting, and color palette of the 11 provided reference location cards.

VIEWPOINT & COMPOSITION:
- Elevated isometric 3/4 view (dollhouse cutaway perspective) of a square manor estate game board rotated 45 degrees into a crisp symmetrical diamond layout inside a rich decorative outer frame.
- Back walls (North-West and North-East edges) stand taller to showcase windows, paintings, curtains, fireplaces, bookshelves, and architectural arches.
- Front-facing walls (South-West and South-East edges) are cleanly cut down low so that EVERY room interior, floor tile, doorway, directional entrance arrow, corridor square, and secret passage emblem is 100% unobstructed and readable for tabletop gameplay.
- Centered composition with generous margin, crisp overhead-angled readability, zero overlapping rooms, zero floating roofs covering interiors.

ART STYLE & COHESIVE AESTHETIC:
- Refined 2D digital board-game illustration matching the 11 reference cards: clean dark sepia-brown ink outlines, hand-painted shading, subtle aged parchment grain, rich Victorian/European manor atmosphere.
- Warm amber lighting from crystal chandeliers, wall sconces, lanterns, banker's lamp, and fireplaces contrasting against cool twilight blue moonlight outside the windows and starry dusk sky over the pool area.
- Color palette: walnut wood, aged brass/antique gold, cream plaster, burgundy velvet, slate navy, forest green, warm brick, turquoise water.

BOARD FRAME & BRANDING:
- Outer border built exactly like the reference cards: dark walnut wood frame with antique brass corner plates, dark slate-marble inlay stripe, and subtle gold filigree ornaments.
- Top-center ornate brass plaque clearly reading: "INVESTIGANDO" (clean serif lettering, crisp and legible).
- Bottom-front edge of the wooden frame includes a neat, recessed dark-velvet & brass card tray plaque reading: "ENVELOPE CONFIDENCIAL" (keeps the confidential mystery cards slot outside the center so the central Hall remains a grand playable room).
- Clean dark twilight vignette backdrop outside the wooden board frame.

PLAYABLE CORRIDOR GRID (CLASSIC CLUE / DETETIVE RULES):
- Between all 11 rooms runs a crisp, clearly segmented ORTHOGONAL square-tile corridor network (aged ivory-cream and warm sandstone stone tiles with clear dark-brown grid lines so players can easily count die rolls square by square; NO diagonal stepping tiles).
- Corridors are 2 to 3 squares wide around the outer ring and 3 squares wide forming a full continuous inner walkway encircling the central "HALL CENTRAL" room.
- Place 6 distinct colored circular starting medallions along the outer edges of the corridor grid (burgundy red, mustard gold, emerald green, slate blue, ivory cream, and plum purple) marking suspect starting positions.

OFFICIAL ENTRANCES & DOORWAYS (EXACT COUNT — 16 TOTAL):
- Every official room entrance is clearly rendered as an open wooden/stone doorway threshold with a sharp, high-contrast IVORY-GOLD DIRECTIONAL ARROW painted on the adjacent corridor square pointing straight INTO the room (classic Clue/Detetive entrance style).
- Do NOT put doors anywhere else.
- Exact entrance counts:
  * 2 ENTRANCES (high-traffic rooms): "SALÃO DE FESTAS" (2 doors), "SALA DE MÚSICA" (2 doors), "SALA DE JANTAR" (2 doors), "BIBLIOTECA" (2 doors), "HALL CENTRAL" (2 doors on opposite sides leading into the central ring).
  * 1 ENTRANCE (corner & private/service rooms): "JARDIM DE INVERNO" (1 door), "ADEGA" (1 door), "ESCRITÓRIO" (1 door), "ÁREA DA PISCINA" (1 door), "QUARTO PRINCIPAL" (1 door), "COZINHA" (1 door).

SECRET PASSAGES ON OPPOSITE EXTREMITY CORNERS (CRITICAL FEATURE):
- The 4 extreme corner rooms are paired diagonally across the board so players can jump straight from one extremity to the opposite extremity. Make both pairs IMMEDIATELY unmistakable using matching inlaid floor hatch medallions + small curved pointer banners/arrows + subtle dashed indicator lines running cleanly outside along the decorative wooden border frame (never crossing over corridor squares):
  * PAIR A (AMBER-GOLD SPIRAL STAIRCASE EMBLEM): connects NORTH corner "JARDIM DE INVERNO" ⇄ SOUTH corner "ESCRITÓRIO". Inside "JARDIM DE INVERNO", add a glowing amber-gold floor medallion labeled "⇄ ESCRITÓRIO". Inside "ESCRITÓRIO", add the matching glowing amber-gold floor medallion labeled "⇄ JARDIM DE INVERNO".
  * PAIR B (TURQUOISE-EMERALD SECRET ARCH EMBLEM): connects WEST corner "ÁREA DA PISCINA" ⇄ EAST corner "ADEGA". Inside "ÁREA DA PISCINA", add a glowing turquoise-brass floor medallion labeled "⇄ ADEGA". Inside "ADEGA", add the matching glowing turquoise-brass floor medallion labeled "⇄ ÁREA DA PISCINA".
- Include a tiny, elegant legend emblem badge near the top corners of the frame iconizing "PASSAGEM SECRETA" with the matching Amber-Gold and Turquoise symbols.

EXACT LAYOUT & DETAILS OF ALL 11 LOCATIONS (MATCHING THE REFERENCE CARDS):
Every room has an open playable floor zone for pawns and weapons, rich signature furniture hugging the walls/edges, and a clean dark-wood-and-brass nameplate label reading its EXACT Portuguese name:

1. NORTH CORNER (Top) — "JARDIM DE INVERNO" (1 entrance + Secret Passage A ⇄ ESCRITÓRIO):
   Victorian glass conservatory with curved dark green-iron ribbed frame (cutaway/open overhead so the interior is fully visible), stepping-stone path over lush green grass and tropical flowers, central 3-tier stone water fountain, 4 wicker armchairs with cream cushions, 2 warm hanging lanterns, Amber-Gold secret passage floor hatch "⇄ ESCRITÓRIO".

2. NORTH-WEST WING (between Pool Area and Conservatory) — "SALÃO DE FESTAS" (2 entrances):
   Grand rectangular ballroom featuring glossy diagonal BLACK-AND-WHITE checkered marble floor, cream walls with gold trim, tall arched windows with heavy burgundy curtains overlooking starry night sky, gleaming black GRAND PIANO on the left, banquet table with white cloth, candles, and burgundy velvet chairs (with ONE chair subtly tipped over as a murder-mystery clue!), floral sideboard, crystal chandelier detail reflected softly on the floor.

3. NORTH-EAST WING (between Conservatory and Cellar) — "SALA DE MÚSICA" (2 entrances):
   Warm wood-paneled walls with gold trim, herringbone parquet floor, ornate burgundy Persian rug, golden concert HARP, cello on a stand, vintage brass-horn GRAMOPHONE on a side table, upright piano against the wall, music stands with sheet music, burgundy velvet sofa and armchairs, lit stone fireplace with gold mirror, burgundy curtains.

4. NORTH-EAST / MID-EAST WING (between Music Room and Kitchen) — "SALA DE JANTAR" (2 entrances):
   Rich dark wood boiserie with framed oil portraits, herringbone parquet floor with burgundy Persian rug, long solid wood dining table laid with cream lace runner, porcelain plates, crystal glasses, and glowing candelabra, 6 cream upholstered chairs, wooden sideboard with silver serving dishes and fruit bowls, lit cream stone fireplace, burgundy curtains.

5. EAST CORNER (Right) — "ADEGA" (1 entrance + Secret Passage B ⇄ ÁREA DA PISCINA):
   Subterranean vaulted red-brick wine cellar (cutaway open arches so interior is brightly lit and clearly visible), irregular aged gray-beige stone floor tiles, arched black wrought-iron gate on back wall, stacked oak wine barrels on wooden racks, side wine shelves full of bottles, round wooden tasting barrel table with wine bottle, two glasses, and open notebook, warm iron wall lanterns, Turquoise-Brass secret passage floor hatch "⇄ ÁREA DA PISCINA".

6. SOUTH-EAST WING (between Cellar and Study) — "COZINHA" (1 entrance):
   Light cream walls with recessed exposed-brick arch behind a deep white porcelain farmhouse sink, geometric cream tile floor with small dark-gray diamond accents, rustic dark ceiling beams cut open, large black vintage stove with dark hood, cream-and-slate cabinets with wood counters, central wooden prep island with vegetables, cutting board, and knife, hanging iron rack of gleaming copper pots, pantry shelves full of jars, warm pendant lanterns.

7. SOUTH CORNER (Bottom) — "ESCRITÓRIO" (1 entrance + Secret Passage A ⇄ JARDIM DE INVERNO):
   Dark wood-paneled executive study, herringbone parquet floor with burgundy Persian rug, olive-green draped window with cool blue night view, large open BLUE-GRAY STEEL SAFE containing folders and envelopes on the side wall, grand executive wooden desk with warm desk lamp, vintage black TYPEWRITER, open ledger, leather briefcase beside desk, scattered papers on the floor, pinned maps and notes on walls, Amber-Gold secret passage floor hatch "⇄ JARDIM DE INVERNO".

8. SOUTH-WEST WING (next to Study) — "BIBLIOTECA" (2 entrances):
   Floor-to-ceiling dark wood bookshelves packed with books and a rolling wooden ladder, herringbone parquet floor with burgundy Persian rug, arched rainy-night window, lit cream stone fireplace with classical oil portrait above, two tufted burgundy leather armchairs, central study table with iconic glowing GREEN BANKER'S LAMP, books and notes, antique wooden globe in the corner.

9. SOUTH-WEST / MID-WEST WING (between Pool Area and Library) — "QUARTO PRINCIPAL" (1 entrance):
   Gold-brown damask wallpaper with dark wood paneling, herringbone parquet floor with ornate Persian rug, grand 4-poster carved wood CANOPY BED with draped cream-and-brown curtains, bedside lamps, elegant vanity desk with triple mirror, perfume bottles, and open jewelry box, lit cream stone fireplace with classic armchair, heavy burgundy window curtains.

10. WEST CORNER (Left) — "ÁREA DA PISCINA" (1 entrance + Secret Passage B ⇄ ADEGA):
    Open-air twilight patio terrace under a starry dusk sky with soft amber horizon, pale stone deck tiles with light reflections, glowing rectangular TURQUOISE SWIMMING POOL with chrome ladder, cushioned beige lounge chairs with towels, cream patio umbrella, small lantern side tables, classical cream arched loggia/pavilion with warm wall sconces, stone balustrade with flower urns and dark cypress trees, Turquoise-Brass secret passage floor hatch "⇄ ADEGA".

11. CENTER OF THE BOARD — "HALL CENTRAL" (2 entrances on opposite sides):
    Grand symmetrical double-height atrium at the heart of the manor (cutaway roof/open view), cream-and-gold octagonal mosaic marble floor with dark diamond accents, iconic central 3-TIER STONE WATER FOUNTAIN with clear blue water, grand split-level wooden DOUBLE STAIRCASE with red carpet runner rising on the North side toward a wooden balustrade mezzanine, antique standing grandfather clock at the stair landing, cream fluted classical columns, framed paintings, potted green plants, arched side doors. Positioned cleanly inside the continuous inner corridor ring with 2 clearly marked opposite entrances (with ivory-gold entrance arrows).

TEXT & LABELING QUALITY:
- Keep EVERY Portuguese label crisp, sharp, accurately accented, and uniformly styled in small dark-walnut brass-framed plaques anchored neatly on the front edge of each room (never covering entrances or arrows):
  "JARDIM DE INVERNO", "SALÃO DE FESTAS", "SALA DE MÚSICA", "SALA DE JANTAR", "ADEGA", "COZINHA", "ESCRITÓRIO", "BIBLIOTECA", "QUARTO PRINCIPAL", "ÁREA DA PISCINA", "HALL CENTRAL", "INVESTIGANDO", "ENVELOPE CONFIDENCIAL", "PASSAGEM SECRETA", "⇄ ESCRITÓRIO", "⇄ JARDIM DE INVERNO", "⇄ ADEGA", "⇄ ÁREA DA PISCINA".

NEGATIVE CONSTRAINTS (STRICTLY AVOID):
- Do NOT omit any of the 11 locations or invent extra unnamed rooms.
- Do NOT obscure any floor, corridor tile, door arrow, or room nameplate with tall front walls, roofs, chandeliers blocking the center view, smoke, or heavy dark shadows.
- Do NOT place pawns, dice, hands, or playing cards cluttering the board (render the clean empty playable board ready for game pieces).
- Do NOT use diagonal corridor tiles or inconsistent warped perspective.
- Do NOT misspell Portuguese accents or merge room names.
```

---

## 5. Versão em Português (Alternativa Direta)

```text
Crie a arte completa e altamente detalhada de um tabuleiro isométrico para o jogo de tabuleiro de dedução e mistério "INVESTIGANDO" (inspirado no clássico Detetive da Estrela), seguindo fielmente o estilo visual, os traços, as cores, a iluminação e os detalhes das 11 cartas de local fornecidas como referência.

PERSPECTIVA E COMPOSIÇÃO:
- Vista isométrica elevada 3/4 (maquete em corte transversal / dollhouse cutaway) de um tabuleiro quadrado rotacionado em 45° formando um losango simétrico dentro de uma moldura elegante.
- Paredes do fundo (faces Noroeste e Nordeste) mais altas para mostrar janelas noturnas, retratos, cortinas, arcos e lareiras.
- Paredes frontais (faces Sudoeste e Sudeste) rebaixadas/cortadas limpas para que TODOS os interiores, pisos, portas, setas de entrada, casas do corredor e passagens secretas fiquem 100% visíveis e jogáveis.
- Nenhum telhado ou lustre deve cobrir o centro ou esconder casas e passagens.

ESTILO ARTÍSTICO E MOLDURA:
- Ilustração 2D refinada de jogo de tabuleiro, idêntica às 11 imagens de referência: contornos limpos em tinta sépia/marrom escuro, pintura detalhada com textura sutil de pergaminho, atmosfera de mansão clássica vitoriana/europeia à noite.
- Iluminação âmbar quente (lustres, arandelas, lanternas, lareiras, luminária verde) contrastando com o azul-frio do anoitecer nas janelas e no céu estrelado da piscina.
- Moldura externa em madeira nogueira escura com cantoneiras de latão envelhecido, faixa de mármore cinza-escuro e arabescos dourados idênticos às cartas.
- Placa dourada no topo central escrita exatamente: "INVESTIGANDO".
- Na borda inferior frontal da moldura, uma bandeja discreta de veludo escuro e latão para cartas com a placa "ENVELOPE CONFIDENCIAL".

GRADE DE CORREDORES (REGRAS DO DETETIVE):
- Entre todos os 11 cômodos corre uma rede contínua de corredores formada por ladrilhos quadrados creme/areia com linhas de grade nítidas (movimentação exclusivamente ortogonal, sem casas diagonais).
- Corredores com largura de 2 a 3 casas e um anel contínuo de 3 casas contornando o "HALL CENTRAL".
- 6 medalhões circulares coloridos de partida nas extremidades externas dos corredores (bordô, dourado, verde-esmeralda, azul-ardósia, marfim e ameixa).

ENTRADAS OFICIAIS (16 NO TOTAL — ALGUNS LOCAIS COM 02 ENTRADAS):
- Cada entrada oficial é uma abertura/porta clara acompanhada de uma seta direcional marfim-dourada pintada na casa do corredor adjacente apontando para dentro do cômodo:
  * 2 ENTRADAS: "SALÃO DE FESTAS", "SALA DE MÚSICA", "SALA DE JANTAR", "BIBLIOTECA" e "HALL CENTRAL" (duas entradas em lados opostos).
  * 1 ENTRADA: "JARDIM DE INVERNO", "ADEGA", "ESCRITÓRIO", "ÁREA DA PISCINA", "QUARTO PRINCIPAL" e "COZINHA".

PASSAGENS SECRETAS NAS EXTREMIDADES OPOSTAS:
- Os 4 cômodos das pontas/extremidades do tabuleiro possuem medalhões luminosos de passagem secreta no piso conectando cada extremo ao seu oposto diagonal, com linhas tracejadas sutis externas acompanhando a moldura de madeira (sem atravessar o corredor):
  * PAR A (Emblema Âmbar/Dourado de escada em caracol): conecta o canto Norte "JARDIM DE INVERNO" ao canto Sul "ESCRITÓRIO". Placas nos medalhões: "⇄ ESCRITÓRIO" e "⇄ JARDIM DE INVERNO".
  * PAR B (Emblema Turquesa/Esmeralda de arco subterrâneo): conecta o canto Oeste "ÁREA DA PISCINA" ao canto Leste "ADEGA". Placas nos medalhões: "⇄ ADEGA" e "⇄ ÁREA DA PISCINA".
- Pequena legenda elegante perto das bordas superiores indicando "PASSAGEM SECRETA" com os dois emblemas coloridos.

OS 11 LOCAIS (COM MOBÍLIA E PLACAS EXATAS EM PORTUGUÊS):
1. Canto Norte (Topo) — "JARDIM DE INVERNO" (1 entrada + passagem ⇄ ESCRITÓRIO): estufa de vidro e ferro verde-escuro (cúpula aberta em corte), caminho de pedras na grama com flores e plantas tropicais, fonte central de 3 níveis, 4 poltronas de vime creme e 2 lanternas pendentes.
2. Ala Noroeste — "SALÃO DE FESTAS" (2 entradas): piso xadrez diagonal preto e branco em mármore brilhante, piano de cauda preto, mesa de banquete branca com velas e cadeiras bordô (uma cadeira caída no chão como pista sutil), janelas altas com cortinas bordô e aparador floral.
3. Ala Nordeste — "SALA DE MÚSICA" (2 entradas): parquet e tapete persa bordô, boiserie escura dourada, harpa dourada, violoncelo, gramofone com corneta dourada, piano vertical, estantes de partitura, sofá e poltronas de veludo vinho, lareira acesa com espelho dourado.
4. Ala Leste-Superior — "SALA DE JANTAR" (2 entradas): parquet e tapete bordô, boiserie com retratos clássicos, longa mesa de jantar posta com caminho rendado, pratos, taças e candelabros acesos, 6 cadeiras creme, aparador de prata com fruteiras e lareira acesa.
5. Canto Leste (Direita) — "ADEGA" (1 entrada + passagem ⇄ ÁREA DA PISCINA): porão abobadado de tijolos aparentes em corte aberto iluminado, piso de pedras irregulares, portão de ferro arqueado, barris de carvalho empilhados, estantes cheias de garrafas de vinho, mesa redonda de barril com taças e caderno aberto, lanternas quentes.
6. Ala Sudeste — "COZINHA" (1 entrada): piso de ladrilhos creme com pequenos losangos cinza-escuro, vigas de madeira abertas, fogão preto grande com coifa escura, pia branca em nicho de tijolos, ilha de madeira com vegetais/tábua/faca, suporte suspenso de panelas de cobre brilhantes, estantes com potes e lanternas quentes.
7. Canto Sul (Base) — "ESCRITÓRIO" (1 entrada + passagem ⇄ JARDIM DE INVERNO): boiserie escura, parquet com tapete persa, grande cofre de aço cinza-azulado entreaberto com pastas dentro, escrivaninha executiva com abajur amarelo e máquina de escrever antiga, poltrona bordô, pasta de couro, papéis caídos no chão e mapas na parede.
8. Ala Sudoeste — "BIBLIOTECA" (2 entradas): estantes altas cheias de livros com escada de madeira, lareira acesa com retrato clássico, duas poltronas bordô capitonê, mesa com luminária de banqueiro verde brilhante, globo terrestre antigo e janela azulada noturna.
9. Ala Oeste-Inferior — "QUARTO PRINCIPAL" (1 entrada): papel de parede damasco dourado/marrom, cama de dossel com 4 colunas esculpidas e cortinas creme, penteadeira com espelho triplo, perfumes e caixa de joias aberta, lareira acesa, poltrona clássica e cortinas bordô.
10. Canto Oeste (Esquerda) — "ÁREA DA PISCINA" (1 entrada + passagem ⇄ ADEGA): área externa noturna sob céu estrelado no crepúsculo, piso de pedra clara, piscina azul-turquesa iluminada com escada metálica, espreguiçadeiras creme, guarda-sol bege, mesinha com lanterna, loggia com arcos iluminados, balaustrada com vasos de flores e ciprestes.
11. Centro — "HALL CENTRAL" (2 entradas em lados opostos): piso de mármore claro em losangos com grande mosaico geométrico dourado/bordô, fonte central de pedra em 3 níveis com água azul, grande escadaria dupla de madeira com tapete vermelho subindo na face Norte, relógio de pêndulo antigo no patamar, colunas creme, plantas em vasos e portas arqueadas.

RESTRIÇÕES IMPORTANTES:
- Sem peões, dados, mãos ou cartas sobre o tabuleiro (tabuleiro limpo pronto para jogar).
- Não omitir nenhum dos 11 locais e não criar cômodos extras.
- Placas pequenas em madeira escura e borda dourada na frente de cada local, legíveis, sem cobrir portas ou setas.
- Grafia exata dos acentos em português.
```

---

## 6. Guia Prático para Usar no Nano Banana

1. **Imagens de referência:** anexe as **11 imagens** da pasta `assets/images/locais/` (se o limite de anexos do fluxo for menor, priorize as mais distintas visualmente: `carta_hall_central`, `carta_area_piscina`, `carta_jardim_de_inverno`, `carta_salao_de_festas`, `carta_adega`, `carta_cozinha`, `carta_biblioteca` e `carta_escritorio`).
2. **Proporção (*Aspect Ratio*):** prefira **`1:1`** (quadrada) ou **`4:3`**, pois o losango isométrico ocupa melhor a tela sem achatar os cantos Norte/Sul.
3. **Estratégia iterativa (se necessário):**
   - **Passo 1:** gere o tabuleiro base com foco na perspectiva, nos 11 cômodos, nas cores e na grade de corredores limpa.
   - **Passo 2:** se alguma placa de texto ou contagem de setas sair errada (comum em mapas complexos gerados por IA), faça **inpainting / edição localizada** no Nano Banana pedindo: *"Keep everything identical, only fix the label to read EXACTLY 'SALÃO DE FESTAS' and ensure it has 2 clear ivory-gold entrance arrows pointing in."*
4. **Dica para o jogo digital (Godot):** como a pasta contém arquivos `.import` do Godot, considere gerar o tabuleiro **sem texto** numa camada base (ou limpar pequenos rótulos) caso prefira renderizar os nomes dos cômodos, as setas animadas de entrada, o brilho das passagens secretas e a grade de colisão diretamente na engine — isso garante **100% de precisão mecânica** e interatividade (ex: iluminar as casas alcançáveis pelo dado e piscar a passagem secreta oposta quando o jogador entrar em um canto!).

### Checklist de Revisão da Imagem Gerada

- [ ] Todos os **11 locais** estão presentes e reconhecíveis em relação às cartas originais?
- [ ] A **grade dos corredores** está ortogonal, legível e com largura suficiente para contar passos do dado?
- [ ] Os 5 locais centrais/sociais têm **02 entradas** bem visíveis (`Salão de Festas`, `Sala de Música`, `Sala de Jantar`, `Biblioteca`, `Hall Central`)?
- [ ] As 4 extremidades mostram claramente o **salto para o ambiente oposto** (`Jardim de Inverno ⇄ Escritório` e `Área da Piscina ⇄ Adega`)?
- [ ] Nenhuma parede frontal esconde portas, setas ou pisos jogáveis?
- [ ] Todos os **acentos e nomes em português** estão escritos corretamente?

# Prompt Técnico de Mapa e Renderização 3D — *Investigando* (Godot 4.8)

> **Propósito:** Este prompt detalha **com precisão matemática e artística** o tabuleiro **3D externo** (`28 × 28`) e a direção visual das **11 cenas separadas de ambiente** de **"Investigando"** para a **Godot 4.8**.
>
> **Arquitetura Modular (Streaming por Porta):** Em vez de carregar todos os 11 interiores mobiliados pesados simultaneamente, o **tabuleiro 3D externo (`board_world.tscn`)** renderiza os corredores, as fachadas/maquetes leves dos locais e as **16 portas 3D animáveis**. Quando o jogador ultrapassa uma porta, o jogo anima a **abertura da porta** enquanto carrega assincronamente a cena dedicada daquele ambiente (`res://scenes/rooms/<room_id>.tscn`) e transporta os personagens e armas para dentro dela! Veja o contrato completo de importação `.glb` e *streaming* em [`PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md`](./PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md).

---

## PROMPT PARA A IA DE RENDER / MAPA 3D (COPIE A PARTIR DAQUI)

Você é um(a) *Technical Artist* e engenheiro(a) 3D sênior especializado(a) em **Godot 4.8**. Sua tarefa é construir o **tabuleiro 3D imersivo da mansão do jogo "Investigando"**, unindo a precisão mecânica de uma **grade ortogonal `28 × 28`** (regras clássicas do *Detetive da Estrela*) à estética de maquete/diorama vitoriano noturno presente em `res://assets/images/tabuleiro_conceitual2.jpg`, `res://assets/images/tabuleiro_conceitual.jpeg` e nas **11 cartas** em `res://assets/images/locais/`.

O jogador deve sentir que está **debruçado sobre uma luxuosa maquete arquitetônica em corte (*dollhouse cutaway*)** dentro de um escritório de investigação à meia-noite — com luz quente âmbar vazando de lareiras e lustres em contraste com o azul prateado do luar, água real animada na piscina e nas fontes, passagens secretas pulsantes e câmera fluida que mergulha dentro dos cômodos durante palpites e revelações.

---

### Execução das Fases 3 a 6

F5 inicia `res://scenes/main/splash.tscn`. Escolha **Nova partida** para jogar ou **Explorar mansão** para abrir a inspeção das Fases 3 e 4. A cena `res://scenes/board3d/board_world.tscn` apresenta a maquete. A geometria é construída em execução com `AssetRegistry.board`. As casas ficam em um único MultiMesh. A orientação local +Z da porta segue a normal externa. A abertura gira o eixo lateral em 90° para dentro. O JSON mantém todas as posições em coordenadas da grade.

- Na inspeção, use as portas para visitar o interior. Com a simulação parada, clique em uma seta ou porta para visitar o local. Dentro da sala, arraste com o botão direito para girar a vista, use a roda para aproximar e clique no alçapão para visitar o outro extremo da passagem. Esc volta ao tabuleiro. A visita livre preserva o estado da partida. Tab alterna as vistas. R restaura o diorama.
- Na inspeção, Espaço inicia ou pausa uma demonstração reproduzível com oito IAs e semente 42. A animação atual termina antes da pausa. Não há revelação de cartas privadas no tabuleiro.
- A distância fixa de 31 m com campo vertical de 36° cortaria a moldura. As três vistas calculam a distância necessária para a janela. A aproximação de porta pode ultrapassar o limite de zoom manual.
- Na Fase 4, a demonstração usa os interiores. Ao pausar durante o palpite, é possível escolher o suspeito e a arma ou passar. A passagem secreta só move o peão no início do turno, antes da rolagem. A partida interativa da Fase 5 usa o mesmo tabuleiro, com controles de jogo e cortina de privacidade. Na Fase 6, o trinco e a dobradiça acompanham a entrada. A passagem toca o arrasto de pedra e preserva a transição direta entre os ambientes.
- Execute `./tests/run_all.sh` para validar as seis fases. A cena de atmosfera é `res://tests/atmosphere.tscn`. A cena de integração da interface é `res://tests/interface.tscn`. A cena de integração dos interiores é `res://tests/rooms.tscn`. Configure `GODOT_BIN` se necessário. Execute também `res://tests/board_3d.tscn` com renderização para verificar as transformações no MultiMesh, indisponíveis no servidor gráfico simulado.

### 1. Sistema de Coordenadas e Dimensões Exatas

- **Grade lógica:** `28 × 28` células (`gx ∈ [0..27]`, `gz ∈ [0..27]`).
- **Escala:** `TILE_SIZE = 1.0` metro por célula → tabuleiro jogável de **`28.0 m × 28.0 m`**, emoldurado por uma borda de madeira nogueira/latão levando o conjunto total a aproximadamente **`31.6 m × 33.2 m`**.
- **Origem do mundo:** `(0, 0, 0)` no centro geométrico da grade jogável.
- **Eixos (convenção Godot):**
  - `-Z` = **Norte** (topo — `Jardim de Inverno`)
  - `+Z` = **Sul** (base — `Escritório` e bandeja `ENVELOPE CONFIDENCIAL`)
  - `-X` = **Oeste** (esquerda — `Área da Piscina`)
  - `+X` = **Leste** (direita — `Adega`)
  - `+Y` = **Cima** (altura)
- **Conversão exata grade ↔ mundo:**
  ```gdscript
  const GRID_WIDTH: int = 28
  const GRID_HEIGHT: int = 28
  const TILE_SIZE: float = 1.0

  static func grid_to_world(cell: Vector2i, y: float = 0.0) -> Vector3:
      return Vector3(
          (float(cell.x) - 13.5) * TILE_SIZE,
          y,
          (float(cell.y) - 13.5) * TILE_SIZE
      )

  static func world_to_grid(pos: Vector3) -> Vector2i:
      return Vector2i(
          int(floor(pos.x / TILE_SIZE + 14.0)),
          int(floor(pos.z / TILE_SIZE + 14.0))
      )
  ```
- **Elevações (`Y`):**
  - Mesa/cenário de fundo sob o tabuleiro: `Y = -0.80`
  - Moldura externa de madeira nogueira: `Y = -0.60` até `Y = +0.28`
  - Piso dos corredores (grade `28×28`): `Y = 0.00` (chanfro sutil entre ladrilhos de `0.02 m`)
  - Piso interno dos 11 cômodos: `Y = +0.06` (degrau elegante na soleira das portas; `Área da Piscina` com cavidade da água descendo para `Y = -0.45` e lâmina d'água em `Y = -0.02`)
  - Paredes altas de fundo (*back walls*): `Y = 0.06` até `Y = 3.20` (no `Hall Central`, pé-direito duplo sutil até `Y = 3.60` aberto no teto!)
  - Paredes frontais rebaixadas (*cutaway front walls*): `Y = 0.06` até `Y = 0.42` com topo chanfrado em madeira escura limpa (zero obstrução!)

---

### 2. Planta Baixa Matemática Verificada (`28 × 28`)

> Esta planta foi validada matematicamente: **0 sobreposições**, **11 locais**, **16 portas oficiais** (5 salas com 2 entradas + 6 salas com 1 entrada), **341 casas de corredor 100% conectadas via BFS** e **8 posições iniciais nas bordas** (todos a **4 ou 5 passos** da entrada mais próxima!).

#### Legenda ASCII Exata (`x = 0..27`, `z = 0..27`)
`..` = corredor | `oo` = seta de entrada no corredor | `==` = porta oficial | `**` = spawn de suspeito

```text
    00 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27
00  SF SF SF SF SF SF SF SF ** .. .. J  J  J  J  J  J  .. .. ** SM SM SM SM SM SM SM SM
01  SF SF SF SF SF SF SF SF .. .. .. J  J  J  J  J  J  .. .. .. SM SM SM SM SM SM SM SM
02  SF SF SF SF SF SF SF SF .. .. .. J  J  J  J  J  J  .. .. .. SM SM SM SM SM SM SM SM
03  SF SF SF SF SF SF SF == oo .. .. J  J  J  J  J  J  .. .. oo == SM SM SM SM SM SM SM
04  SF SF SF SF SF SF SF SF .. .. .. J  J  == J  J  J  .. .. .. SM SM SM SM SM SM SM SM
05  SF SF SF SF == SF SF SF .. .. .. .. .. oo .. .. .. .. .. .. SM SM SM == SM SM SM SM
06  ** .. .. .. oo .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. oo .. .. .. **
07  .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. ..
08  AP AP AP AP AP AP .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. SJ SJ SJ SJ SJ SJ SJ
09  AP AP AP AP AP AP .. .. .. .. .. .. .. .. .. .. .. .. .. .. oo == SJ SJ SJ SJ SJ SJ
10  AP AP AP AP AP == oo .. .. .. HC HC HC HC HC HC HC HC .. .. .. SJ SJ SJ SJ SJ SJ SJ
11  AP AP AP AP AP AP .. .. .. .. HC HC HC HC HC HC HC HC .. .. .. SJ SJ SJ == SJ SJ SJ
12  AP AP AP AP AP AP .. .. .. .. HC HC HC HC HC HC HC HC .. .. .. .. .. .. oo .. .. **
13  AP AP AP AP AP AP .. .. .. oo == HC HC HC HC HC HC == oo .. .. .. .. .. .. .. .. ..
14  .. .. .. .. .. .. .. .. .. .. HC HC HC HC HC HC HC HC .. .. .. .. A  A  A  A  A  A 
15  .. .. .. .. .. .. .. .. .. .. HC HC HC HC HC HC HC HC .. .. .. .. A  A  A  A  A  A 
16  QP QP QP QP QP QP QP .. .. .. HC HC HC HC HC HC HC HC .. .. .. oo == A  A  A  A  A 
17  QP QP QP QP QP QP QP .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. A  A  A  A  A  A 
18  QP QP QP QP QP QP == oo .. .. .. .. .. .. .. .. .. .. .. .. .. .. A  A  A  A  A  A 
19  QP QP QP QP QP QP QP .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. ..
20  QP QP QP QP QP QP QP .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. .. ..
21  ** .. .. .. .. .. .. .. .. .. .. .. .. oo .. .. .. .. .. .. C  C  C  C  C  C  C  C 
22  .. .. .. oo .. .. .. .. .. .. .. E  E  == E  E  E  .. .. .. C  C  C  C  C  C  C  C 
23  B  B  B  == B  B  B  B  .. .. .. E  E  E  E  E  E  .. .. .. C  C  C  C  C  C  C  C 
24  B  B  B  B  B  B  B  B  .. .. .. E  E  E  E  E  E  .. .. oo == C  C  C  C  C  C  C 
25  B  B  B  B  B  B  B  == oo .. .. E  E  E  E  E  E  .. .. .. C  C  C  C  C  C  C  C 
26  B  B  B  B  B  B  B  B  .. .. .. E  E  E  E  E  E  .. .. .. C  C  C  C  C  C  C  C 
27  B  B  B  B  B  B  B  B  .. ** .. E  E  E  E  E  E  .. ** .. C  C  C  C  C  C  C  C 
```

#### Fonte Única de Verdade (`res://data/board/board_layout.json`)
Leia o arquivo existente. O exemplo abaixo documenta o contrato que alimenta simultaneamente o `BoardGraph` (lógica) e o `BoardBuilder3D` (render):

```json
{
  "grid_width": 28,
  "grid_height": 28,
  "tile_size": 1.0,
  "rooms": [
    {
      "id": "jardim_de_inverno",
      "name": "Jardim de Inverno",
      "bounds": { "x0": 11, "z0": 0, "x1": 16, "z1": 4 },
      "doors": [{ "cell": [13, 4], "outside": [13, 5], "normal": [0, 1] }],
      "secret_passage": { "target_room": "escritorio", "pair": "A", "color": "#E0A33B", "hatch_cell": [15, 2] },
      "floor_type": "stone_garden",
      "wall_theme": "iron_conservatory"
    },
    {
      "id": "salao_de_festas",
      "name": "Salão de Festas",
      "bounds": { "x0": 0, "z0": 0, "x1": 7, "z1": 5 },
      "doors": [
        { "cell": [7, 3], "outside": [8, 3], "normal": [1, 0] },
        { "cell": [4, 5], "outside": [4, 6], "normal": [0, 1] }
      ],
      "secret_passage": null,
      "floor_type": "marble_checker_bw",
      "wall_theme": "cream_gold_boiserie"
    },
    {
      "id": "sala_de_musica",
      "name": "Sala de Música",
      "bounds": { "x0": 20, "z0": 0, "x1": 27, "z1": 5 },
      "doors": [
        { "cell": [20, 3], "outside": [19, 3], "normal": [-1, 0] },
        { "cell": [23, 5], "outside": [23, 6], "normal": [0, 1] }
      ],
      "secret_passage": null,
      "floor_type": "parquet_persian_rug",
      "wall_theme": "walnut_gold_boiserie"
    },
    {
      "id": "area_da_piscina",
      "name": "Área da Piscina",
      "bounds": { "x0": 0, "z0": 8, "x1": 5, "z1": 13 },
      "doors": [{ "cell": [5, 10], "outside": [6, 10], "normal": [1, 0] }],
      "secret_passage": { "target_room": "adega", "pair": "B", "color": "#2EB8A6", "hatch_cell": [1, 12] },
      "floor_type": "travertine_pool",
      "wall_theme": "twilight_loggia"
    },
    {
      "id": "sala_de_jantar",
      "name": "Sala de Jantar",
      "bounds": { "x0": 21, "z0": 8, "x1": 27, "z1": 11 },
      "doors": [
        { "cell": [21, 9], "outside": [20, 9], "normal": [-1, 0] },
        { "cell": [24, 11], "outside": [24, 12], "normal": [0, 1] }
      ],
      "secret_passage": null,
      "floor_type": "parquet_persian_rug",
      "wall_theme": "dark_wood_portraits"
    },
    {
      "id": "adega",
      "name": "Adega",
      "bounds": { "x0": 22, "z0": 14, "x1": 27, "z1": 18 },
      "doors": [{ "cell": [22, 16], "outside": [21, 16], "normal": [-1, 0] }],
      "secret_passage": { "target_room": "area_da_piscina", "pair": "B", "color": "#2EB8A6", "hatch_cell": [26, 17] },
      "floor_type": "cobblestone_cellar",
      "wall_theme": "vaulted_red_brick"
    },
    {
      "id": "quarto_principal",
      "name": "Quarto Principal",
      "bounds": { "x0": 0, "z0": 16, "x1": 6, "z1": 20 },
      "doors": [{ "cell": [6, 18], "outside": [7, 18], "normal": [1, 0] }],
      "secret_passage": null,
      "floor_type": "parquet_persian_rug",
      "wall_theme": "damask_gold_brown"
    },
    {
      "id": "biblioteca",
      "name": "Biblioteca",
      "bounds": { "x0": 0, "z0": 23, "x1": 7, "z1": 27 },
      "doors": [
        { "cell": [3, 23], "outside": [3, 22], "normal": [0, -1] },
        { "cell": [7, 25], "outside": [8, 25], "normal": [1, 0] }
      ],
      "secret_passage": null,
      "floor_type": "parquet_persian_rug",
      "wall_theme": "dark_bookshelves"
    },
    {
      "id": "escritorio",
      "name": "Escritório",
      "bounds": { "x0": 11, "z0": 22, "x1": 16, "z1": 27 },
      "doors": [{ "cell": [13, 22], "outside": [13, 21], "normal": [0, -1] }],
      "secret_passage": { "target_room": "jardim_de_inverno", "pair": "A", "color": "#E0A33B", "hatch_cell": [15, 26] },
      "floor_type": "parquet_persian_rug",
      "wall_theme": "dark_study_boiserie"
    },
    {
      "id": "cozinha",
      "name": "Cozinha",
      "bounds": { "x0": 20, "z0": 21, "x1": 27, "z1": 27 },
      "doors": [{ "cell": [20, 24], "outside": [19, 24], "normal": [-1, 0] }],
      "secret_passage": null,
      "floor_type": "cream_diamond_tile",
      "wall_theme": "cream_brick_niche"
    },
    {
      "id": "hall_central",
      "name": "Hall Central",
      "bounds": { "x0": 10, "z0": 10, "x1": 17, "z1": 16 },
      "doors": [
        { "cell": [10, 13], "outside": [9, 13], "normal": [-1, 0] },
        { "cell": [17, 13], "outside": [18, 13], "normal": [1, 0] }
      ],
      "secret_passage": null,
      "floor_type": "marble_mosaic_hall",
      "wall_theme": "classical_cream_columns"
    }
  ],
  "spawns": [
    { "suspect_id": "srta_rosa", "cell": [8, 0], "color": "#A62B35" },
    { "suspect_id": "coronel_brandao", "cell": [19, 0], "color": "#5D633A" },
    { "suspect_id": "dona_branca", "cell": [0, 6], "color": "#EAE3D2" },
    { "suspect_id": "sr_marinho", "cell": [27, 6], "color": "#233754" },
    { "suspect_id": "madame_violeta", "cell": [27, 12], "color": "#5F346B" },
    { "suspect_id": "delegado_moura", "cell": [18, 27], "color": "#B59461" },
    { "suspect_id": "professor_lima", "cell": [9, 27], "color": "#8B673D" },
    { "suspect_id": "dra_verde", "cell": [0, 21], "color": "#1E6B52" }
  ]
}
```

---

### 3. Direção Arquitetônica — Fachada Externa (Tabuleiro) + Interior 3D Separado dos 11 Locais

Com a arquitetura em duas camadas:
- **No Tabuleiro 3D (`board_world.tscn` — sempre carregado, ultra-leve):** cada local ocupa exatamente seus `bounds` na grade `28×28` como uma **maquete externa em corte**, com fachada, elementos arquitetônicos reconhecíveis, placa de latão, **portas 3D com dobradiça**, pinos coloridos para suspeitos e contagem de armas. A tabela de decoração detalhada abaixo se aplica aos interiores separados da Fase 4.
- **Na Cena Interna Separada (`res://scenes/rooms/<room_id>.tscn` — carregada ao abrir a porta):** como apenas **1 ambiente** fica ativo por vez na GPU, você pode modelar cada sala com **escala real `1:1`, teto completo, iluminação rica, reflexos, sombras suaves e props de alto detalhe** conforme a tabela abaixo!

Regra universal para **toda** cena interna de ambiente:
- **8 `Marker3D` (`SLOT_CHAR_01..08`)** em áreas livres bem iluminadas (voltados ao centro/câmera) para acomodar os **personagens 3D importados do render** em escala real.
- **8 `Marker3D` (`SLOT_WEAPON_01..08`)** sobre mesas, aparadores ou chão visível para as **armas 3D**.
- **Porta interna animável (`DoorExit/HingePivot`)** coerente com a porta do tabuleiro (e **`SecretHatch/HingePivot`** nos quatro locais com passagem definidos no JSON).
- **Placa identificadora no tabuleiro externo (`Label3D` + moldura chanfrada de nogueira e latão)** na borda frontal (`Y = 0.45` ou acima da entrada), com texto dourado nítido e acentuação perfeita em PT-BR.

| # | Local | Piso & Paredes | Props 3D Obrigatórios (fiel à carta em `locais/`) | Iluminação Local |
|---|---|---|---|---|
| 1 | **Jardim de Inverno** | Grama verde + caminho de pedras irregulares; arcos/nervuras de ferro verde-escuro com vidro **em corte aberto no topo** (transparência `0.25` no arco traseiro). | **Fonte central de pedra 3 níveis** com água animada, 4 poltronas de vime creme, vasos/palmeiras/flores tropicais nas bordas, 2 lanternas pendentes, **alçapão Âmbar `⇄ ESCRITÓRIO`**. | Luar azulado pelo vidro + 2 `OmniLight3D` âmbar quentes. |
| 2 | **Salão de Festas** | Mármore brilhante **xadrez diagonal preto/branco** (`roughness 0.12`); paredes creme com boiserie dourada e janelas altas com cortinas bordô. | **Piano de cauda preto** com banquinho no canto NO, mesa longa de banquete branca com velas e cadeiras bordô (**1 cadeira tombada no chão como pista sutil!**), aparador com vaso floral, sombra suave do lustre. | Dourado festivo de arandelas + luar azul nas janelas. |
| 3 | **Sala de Música** | Parquet espinha-de-peixe + tapete persa bordô; boiserie nogueira escura com molduras douradas. | **Harpa dourada**, **violoncelo** em suporte, **gramofone com corneta dourada**, piano vertical encostado, estantes de partitura, sofá/poltronas vinho, lareira acesa com espelho dourado e cortinas bordô. | Brilho alaranjado vibrante da lareira + arandelas quentes. |
| 4 | **Área da Piscina** | Terraço externo de pedra travertino clara + balaustrada de pedra com vasos e ciprestes escuros; céu estrelado noturno. | **Piscina retangular turquesa escavada** com *shader* de água ondulada/cáusticas e escada cromada, 4 espreguiçadeiras creme com toalhas, guarda-sol bege, mesinha com lanterna, loggia traseira em arcos iluminados, **alçapão Turquesa `⇄ ADEGA`**. | Luz subaquática turquesa (`#3CE0D0`) + lanternas âmbar na loggia. |
| 5 | **Sala de Jantar** | Parquet + tapete persa bordô; boiserie escura com 3 quadros/retratos clássicos. | **Mesa longa de madeira posta** (caminho rendado, pratos, taças, candelabros acesos), 6 cadeiras creme, aparador com baixelas de prata e fruteiras, lareira acesa e cortinas bordô. | Quente íntimo de candelabros + chama da lareira. |
| 6 | **Adega** | Pedras irregulares cinza-bege; **abóbadas de tijolo vermelho em corte aberto** para não esconder o interior. | **Portão arqueado de ferro forjado** na parede Norte, barris de carvalho empilhados sobre suportes, estantes de madeira cheias de garrafas, barril-mesa redondo com garrafa, 2 taças e caderno aberto, lanternas de ferro, **alçapão Turquesa `⇄ ÁREA DA PISCINA`**. | Chiaroscuro aconchegante de lanternas âmbar nas paredes de tijolo. |
| 7 | **Quarto Principal** | Parquet + tapete persa; papel de parede damasco marrom-dourado com lambris de madeira. | **Cama de dossel** com 4 colunas esculpidas e cortinas creme/marrom, mesas de cabeceira com abajures, penteadeira com espelho triplo e caixa de joias aberta, lareira acesa, poltrona clássica e cortinas bordô. | Dourado suave de abajures + reflexo quente da lareira. |
| 8 | **Biblioteca** | Parquet + tapete persa bordô; estantes de madeira escura do chão ao teto repletas de lombadas coloridas + escada de madeira. | **Lareira acesa** com retrato clássico acima, duas poltronas capitonê vinho, mesa de leitura central com a icônica **luminária de banqueiro verde emissiva (`#4AD67D`)**, livros abertos e **globo terrestre antigo** no canto. | Contraste dramático: lareira laranja + poça verde-esmeralda na mesa! |
| 9 | **Escritório** | Parquet + tapete persa bordô; boiserie escura com janela alta de cortinas verde-oliva e papéis/mapas pregados na parede. | **Cofre de aço cinza-azulado entreaberto** com pastas/envelopes dentro, escrivaninha executiva com abajur amarelo, **máquina de escrever preta antiga**, livro-razão, pasta de couro e papéis soltos no chão, **alçapão Âmbar `⇄ JARDIM DE INVERNO`**. | Abajur quente sobre a escrivaninha + azul noturno da janela. |
| 10 | **Cozinha** | Ladrilho creme com pequenos losangos cinza-escuro; paredes claras com **nicho arqueado de tijolos** sobre pia branca funda. | **Fogão preto vintage** com coifa escura, **ilha central de madeira** com tábua, vegetais e pequena faca decorativa, suporte aéreo (na borda traseira para não obstruir!) com **panelas de cobre brilhantes**, prateleiras de potes e 2 lanternas pendentes. | Luz clara quente culinária sobre o cobre e os ladrilhos. |
| 11 | **Hall Central** | Mármore creme em losangos com **grande mosaico geométrico dourado/bordô** ao centro; colunas caneladas creme e balaustrada de mezanino. | **Fonte redonda de pedra em 3 níveis** com água azul animada no centro, **escadaria dupla curva de madeira com tapete vermelho** na face Norte, **relógio de pêndulo antigo** no patamar, vasos de plantas e 2 portas arqueadas laterais (exatamente nos lados Oeste e Leste!). | Iluminação heroica dourada no centro (ponto focal visual do tabuleiro!). |

---

### 4. Moldura Externa, Envelope Confidencial e Passagens Secretas

1. **Moldura do Tabuleiro (`31.6 m × 33.2 m`):**
   - Madeira nogueira escura (`#3B2618`, `roughness 0.42`) com **faixa interna de mármore ardósia escuro** (`#1D242B`) e **cantoneiras + filetes de latão envelhecido** (`#C29B48`, `metallic 0.85`, `roughness 0.28`), idêntica à moldura das cartas!
   - **Borda Norte (Topo):** placa ornamentada de latão em relevo com **`INVESTIGANDO`**.
   - **Borda Sul (Base frontal):** **bandeja rebaixada de veludo bordô/escuro e latão** com placa **`ENVELOPE CONFIDENCIAL`** contendo **3 cartas físicas 3D viradas para baixo** dentro de um envelope de papel kraft/cera lacrado com selo dourado! Na animação final de acusação, o selo quebra, as 3 cartas voam até o centro e giram para revelar a verdade.
2. **Corredores (`341` ladrilhos via `MultiMeshInstance3D`):**
   - Ladrilhos alternados sutis de pedra arenito/mármore marfim-creme (`#DFD5C0` e `#CEC2A8`) com rejunte marrom-escuro bem nítido (`0.04 m`) para facilitar a contagem visual de passos do dado!
   - **16 setas direcionais marfim-douradas** embutidas nas casas `outside` de cada porta oficial apontando para dentro do cômodo (brilham mais forte quando o jogador pode entrar naquele local no turno atual!).
   - **8 medalhões circulares de partida** embutidos no piso nas coordenadas `spawns`, cada um na cor exata do suspeito correspondente + aro de latão e inicial gravada sutilmente.
3. **Passagens Secretas 3D (Altamente Legíveis!):**
   - **Par A — Âmbar-Dourado (`#E0A33B`):** `Jardim de Inverno (15, 2)` ⇄ `Escritório (15, 26)` (ícone: escada em caracol / roda dourada).
   - **Par B — Turquesa-Esmeralda (`#2EB8A6`):** `Área da Piscina (1, 12)` ⇄ `Adega (26, 17)` (ícone: arco subterrâneo iluminado).
   - Cada alçapão possui: aro metálico chanfrado, placa curta `⇄ DESTINO`, *shader* emissivo pulsante (acelera quando o jogador está naquela sala e pode usá-lo!), pequenas partículas flutuantes ascendentes (`GPUParticles3D`) e **trilha pontilhada sutil de latão embutida na moldura externa** (sem cruzar casas de corredor!) ligando visualmente os extremos opostos.
   - **Ao acionar:** a tampa do alçapão abre suavemente, o peão desce num feixe de luz colorida, a câmera sobrevoa suavemente até a sala oposta e o peão emerge pelo alçapão de destino!

---

### 5. Personagens 3D (8 Suspeitos), Armas 3D (8) e Dados Físicos

> Todos os **8 personagens** e **8 armas** são modelados uma única vez no render externo (`.glb`/`.gltf`) e **reaproveitados tanto no tabuleiro 3D quanto dentro das 11 cenas de ambiente** (veja o contrato completo de pivôs e animações em [`PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md`](./PROMPT_PIPELINE_AMBIENTES_E_PERSONAGENS_3D.md)).

#### 5.1 Os 8 Personagens 3D (`res://scenes/characters/<suspect_id>.tscn`)
No **tabuleiro**, exibidos em escala reduzida (`~0.58`, altura final `~1.05 m`) com base circular de latão na cor do personagem. Dentro das **cenas de ambiente**, exibidos em **escala real `1.0` (`~1.70–1.80 m`)** sem base de tabuleiro, com animações `Idle`, `Walk`, `OpenDoor`, `Suggest`, `React`, `Eliminated`, `Celebrate`:
- **Srta. Rosa:** vermelho carmim brilhante + colar de pérola estilizado/sílhueta esguia.
- **Coronel Brandão:** verde-oliva militar + quepe/ombros largos/medalhas douradas.
- **Dona Branca:** marfim pérola + gola alta/cabelo em coque clássico.
- **Sr. Marinho:** azul-marinho escuro + lapelas/gravata escura e filete prata.
- **Madame Violeta:** violeta ameixa + pluma curva estilizada no topo da cabeça.
- **Delegado Moura:** cáqui/âmbar + chapéu *fedora* icônico (estilo detetive *noir* da `logo.png`!).
- **Professor Lima:** marrom tweed/mostarda + óculos dourados sutis e livro sob o braço.
- **Dra. Verde:** verde esmeralda + estetoscópio estilizado/prancheta branca.

*Feedback do peão ativo:* anel dourado pulsante na base + leve *bobbing* quando selecionado + inclinação sutil ao caminhar ladrilho por ladrilho.

#### 5.2 Miniaturas 3D das 8 Armas (`weapon_base.tscn`, altura/largura `~0.55–0.70 m`)
Com pedestal fino de latão escuro (para leitura clara mesmo em pisos escuros) baseadas fielmente nas cartas de `assets/images/armas/`:
- **Cachimbo:** madeira nogueira brilhante + piteira preta curva + filete dourado + leve fio de fumaça (`GPUParticles3D`).
- **Castiçal:** latão antigo torneado + vela branca derretida + pequena chama emissiva tremulante!
- **Chave Inglesa:** aço escovado/enferrujado com mordente regulável.
- **Corda:** rolo helicoidal de sisal fosco com laço superior.
- **Faca:** lâmina metálica chanfrada + guarda de latão + cabo escuro de chifre/madeira.
- **Punhal:** adaga ornamentada simétrica com guarda dourada curva e cabo marrom enrolado.
- **Revólver:** corpo aço azulado-escuro com tambor cilíndrico + empunhadura de madeira.
- **Veneno:** frasco de vidro âmbar semitransparente com líquido escuro + rolha de cortiça + rótulo de caveira.

#### 5.3 Dados Físicos 3D (`dice_tray_3d.gd` + Jolt Physics)
- **2 dados** (ou 1 no modo clássico) em marfim envelhecido com quinas arredondadas e pintas rebaixadas em nogueira/dourado (`0.55 m` de lado para ótima legibilidade).
- Bandeja discreta invisível/elevada acima do lado livre do tabuleiro (ou caixa de veludo lateral acoplada à câmera para **nunca** derrubar ou bater nos peões!).
- Use `RigidBody3D` com `Jolt Physics` + torque/impulso aleatório → quando velocidade linear/angular cair abaixo do limiar por `0.25 s`, leia a **normal local mais alinhada com `Vector3.UP`** para descobrir a face sorteada (com segurança contra quina: se ficar inclinado, dê um pequeno *nudge*).
- Na partida sem semente, o HUD atende `physical_roll_requested` numa bandeja com `SubViewport` e mundo próprio. O motor só calcula rotas ao receber `finish_roll` com a quantidade correta e valores de 1 a 6. A ordem inicial, simulações sem bandeja e partidas com semente explícita continuam usando o gerador do motor.
- `TileHighlighter3D` desenha as rotas fornecidas por `movement_targets()`. Ouro marca corredores e verde indica entradas. Passe o ponteiro para ver o trajeto e clique no destino ou no botão da sala. A validação final pertence a `GameController.move_to`.
- Opcional: botão/modo rápido que acelera o *tween* de pouso em `0.5 s` após o jogador já ter visto o rolar 3D.

---

### 6. Iluminação, Shaders e Atmosfera (`WorldEnvironment`)

Na Fase 6, `scripts/board3d/atmosphere.gd` reúne os halos radiais e as partículas. A poeira do tabuleiro fica em `BoardRoot`. Poeira interna, brasas, luz das lareiras e faíscas dos alçapões pertencem à sala carregada e saem da árvore junto com ela. O céu estrelado usa `night_sky.gdshader`. O brilho local usa `soft_light.gdshader` com mistura aditiva.

1. **Ambiente Noturno:**
   - `Sky` procedural escuro azul-índigo (`#0D1526` no zênite → `#22324A` no horizonte) com pequenas estrelas sutis.
   - `AmbientLight` suave azul-frio (`#8AA3D4`, energia `0.38`) para que sombras fiquem legíveis e jamais virem preto chapado!
   - `DirectionalLight3D` (luar vindo do Noroeste): cor `#9DB8E0`, energia `0.53`, sombras suaves (`directional_shadow_mode = PSSM 2 Splits` ou compatível com `GL Compatibility`).
   - `Tonemap`: `ACES` (exposição `0.72` no tabuleiro e `0.76` nos interiores para manter detalhes dos pisos claros em GL Compatibility).
   - `Glow` leve (limiar `1.05`, intensidade `0.35`) apenas para lareiras, luminária verde da Biblioteca, piscina, chamas do castiçal e alçapões secretos!
2. **Shading Inteligente por Renderizador:**
   - **`GL Compatibility` (ativo hoje em `project.godot`):** use `OmniLight3D` estratégicas sem sombras em excesso (limite ≤ 8 luzes ativas com sombra; demais `shadow_enabled = false`), *baked/fake* halo radial em lareiras e janelas, `StandardMaterial3D` PBR com texturas procedurais `NoiseTexture2D`/`GradientTexture2D` (ou *tileable* em `res://assets/textures/`).
   - **Upgrade opcional `Forward+`:** habilite `SSAO` sutil, `SSR` no mármore do `Salão de Festas` e `Hall Central`, e leve névoa volumétrica local na `Área da Piscina` e `Jardim de Inverno`.
3. **Shaders Customizados (`.gdshader` em `res://assets/shaders/`):**
   - `water_caustics.gdshader`: ondas normais duplas + reflexo turquesa/cáusticas suaves para **Piscina** e **Fontes** (`Hall Central` e `Jardim de Inverno`).
   - `fire_flicker.gdshader`: tremulação orgânica de chama nas lareiras, velas e lanternas.
   - `tile_highlight.gdshader`: borda dourada pulsante nas **casas alcançáveis pelo dado**, cor **âmbar/verde** para portas acessíveis e **linha curva tracejada luminosa** traçando a rota BFS até a casa sob o cursor!
   - `secret_portal.gdshader`: anel rúnico/geométrico giratório no piso dos alçapões secretos.
   - `wall_cutaway.gdshader`: esmaecimento suave automático se o jogador girar a câmera 360° para trás de uma parede alta (impede que a câmera fique bloqueada por paredes!).

---

### 7. Sistema de Câmeras Imersivas (`camera_rig_3d.gd`)

1. **Preset Padrão (`BOARD_DIORAMA`):** ângulo elevado `46°`, `FOV = 36°` e enquadramento ajustado aos cantos da moldura e à proporção da janela (proporção elegante de maquete com pouca distorção!).
2. **Preset Isométrico 45° (`BOARD_ISOMETRIC`):** gira `yaw = 45°` (recriando exatamente o losango icônico de `tabuleiro_conceitual2.jpg`!), alternável por botão/tecla `Tab`.
3. **Preset Vista Superior (`BOARD_TOP`):** `pitch = -82°` quase ortográfico para quem prefere contar casas com precisão máxima.
4. **Controles livres suaves:**
   - Botão direito do mouse (ou 2 dedos no *trackpad*): órbita `yaw` livre (`±180°`) + `pitch` entre `-28°` e `-82°`.
   - Roda do mouse / pinça: *zoom* suave (`distância de 11 m até o enquadramento completo ou 40 m, o que for maior`).
   - Botão do meio / `WASD` / setas: *pan* limitado à área da moldura.
5. **Transições Cinematográficas Automáticas (sempre canceláveis ao mover o mouse):**
   - `follow_pawn`: acompanha levemente o peão ativo durante a caminhada.
   - `door_entry_push`: ao chegar à porta oficial, aproxima-se atrás/ao lado do personagem enquanto ele toca `OpenDoor` e a porta 3D gira **durante o `ResourceLoader.load_threaded_request` da cena interna do ambiente**!
   - `room_scene_cameras`: dentro do ambiente carregado, usa as câmeras próprias da cena (`CAM_ENTRY` → `CAM_OVERVIEW` → `CAM_SUGGESTION`), permitindo órbita limitada ao interior para inspecionar pistas/cenário.
   - `secret_passage_arc`: quando acionada do tabuleiro, sobrevoa de extremo a extremo; quando acionada de dentro de uma sala, usa transição de túnel luminoso Âmbar/Turquesa trocando direto para a cena da sala oposta!
   - `accusation_reveal`: desce baixo em frente à bandeja **`ENVELOPE CONFIDENCIAL`** na borda Sul enquanto o selo se rompe e as 3 cartas se erguem iluminadas!
   - `menu_orbit`: órbita lenta e cinematográfica sobre a mansão acesa enquanto o menu principal está aberto sobre o fundo 3D.

---

### 8. Performance e Otimização

- **Ladrilhos de corredor:** **1 único `MultiMeshInstance3D`** (341 instâncias) + **1 `MultiMeshInstance3D`** para o *overlay* de destaque de casas alcançáveis (`tile_highlighter_3d.gd`).
- **Móveis e paredes:** agrupe por cômodo; reutilize materiais compartilhados; *meshes* estáticas limpas com `cast_shadow` apenas onde faz diferença visual.
- **Cutaway inteligente:** paredes frontais nunca precisam de face interna traseira desnecessária; paredes altas do fundo esmaecem apenas quando o `dot(wall_normal, camera_forward) > 0.35`.
- **Meta de performance:** ≥ **60 FPS** estável em notebooks intermediários com `GL Compatibility` (1080p) e `Forward+`.

#### Verificação de desempenho em 1080p

- Execute `./tests/run_all.sh` para as seis suítes funcionais. Execute `./tests/run_performance.sh` com a janela visível para medir GL Compatibility e Forward+ em sequência. Defina `GODOT_BIN` se o executável estiver fora do PATH. Se o sistema suspender a renderização quando outra janela cobrir o jogo, use `./tests/run_performance.sh --foreground` para manter a prévia visível durante o teste.
- O benchmark usa um `SubViewport` de 1920 × 1080, escala 3D de 100%, MSAA 4× e sombras ligadas. A janela de 640 × 360 exibe uma cópia reduzida para que o tamanho útil da tela não altere o alvo. A cena verifica a resolução e o script confere o renderizador efetivamente usado.
- A medição usa o intervalo real entre sinais `frame_post_draw`, sem `--fixed-fps`, com pedido de desativação de VSync. A apresentação da janela pode continuar limitada pelo sistema. Cada tela descarta 35 quadros de aquecimento e mede os 150 seguintes. As transições incluem carregamento, entrada e saída das 11 salas, medidos separadamente dos quadros com a sala aberta.
- O teste exige média de pelo menos 60 FPS em cada cenário. A opção `--strict` exige também que 95% dos quadros de cada cenário fiquem dentro do orçamento de 16,67 ms. Consulte também p99 e o máximo para identificar travamentos isolados.
- Preserve a malha de pontos da rota entre movimentos do ponteiro. Mantenha luzes de porta apagadas fora da interação e materiais individuais onde houver parâmetros mutáveis, como cor do portal e estilo do piso. As formas pequenas podem reduzir segmentos sem alterar posições ou colisões.
- Na abertura, `render_warmup.gd` desenha amostras dos materiais e luzes em um único quadro de 64 × 64 e libera esse viewport. O custo da primeira compilação pode aparecer na inicialização. A carga das salas continua sob demanda.

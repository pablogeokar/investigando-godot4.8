# Prompt de UI/UX, Cartas, Bloco de Notas e Áudio — *Investigando* (Godot 4.8)

> **Propósito:** Prompt focado na **camada visual 2D/UI**, experiência *pass-and-play*, apresentação das cartas em `res://assets/images/`, bloco de notas interativo e *sound design* / *game feel* de **"Investigando"** na **Godot 4.8**.

---

## PROMPT PARA A IA DE UI/UX E ÁUDIO (COPIE A PARTIR DAQUI)

Construa a interface completa e a direção de áudio de **"Investigando"** na **Godot 4.8** com visual de **mistério vitoriano elegante (*noir* clássico + nogueira + latão envelhecido + pergaminho)**, 100% coerente com `res://assets/images/logo.png`, `res://assets/images/splash.jpeg`, `res://assets/images/arte_conceitual.jpeg` e as molduras das cartas em `res://assets/images/{armas,locais,suspeitos}/`.

**Princípio de ouro:** O **tabuleiro 3D é a estrela!** Mantenha o HUD periférico leve, semitransparente e recolhível para que, com gavetas e modais fechados, ≥ 75% da tela mostre a mansão 3D iluminada.

---

### Execução das Fases 5 e 6

- Inicie com F5. Em **Nova partida**, escolha de 3 a 8 participantes, com até 6 no modo clássico. O baralho completo tem 27 cartas e o clássico tem 25. O bloco e os seletores acompanham a escolha.
- Use **Pausa → Salvar e voltar ao menu** e **Continuar** para retomar uma partida local. Há um arquivo `user://investigando.res`, substituído a cada salvamento. Ele contém as mãos, o envelope e os blocos privados. A cortina protege a exibição na tela. Mantenha o arquivo no dispositivo.
- Durante a investigação, Tab alterna a vista externa, B alterna o bloco do jogador autorizado, Espaço lança os dados e Esc fecha uma janela ou abre a pausa. As trocas privadas exigem confirmação explícita.
- Rode `./tests/run_all.sh` com `GODOT_BIN` apontando para o executável da Godot 4.8 quando necessário. A cena `tests/interface.tscn` usa um salvamento temporário próprio.

#### Áudio da Fase 6

- `scripts/autoload/audio_manager.gd` carrega 20 clipes originais em Ogg Vorbis de `assets/audio/`. Os cinco arquivos em loop são `noir`, `tension`, `rain`, `hearth` e `water`. A importação preserva a repetição e as emendas foram preparadas com transição de volume. Clique, lápis e carimbo são gerados no próprio jogo.
- O tema toca na abertura e durante a investigação. **Acusar!** troca o tema por cordas de tensão. Cancelar restaura o tema. A abertura do envelope toca a fanfarra ou o violoncelo conforme o resultado. O acorde de suspense marca um palpite sem contestação.
- Em **Configurações**, ajuste separadamente volume geral, música, ambiente e efeitos. Os valores ficam em `user://preferences.cfg`. Música e ambiente usam reprodutores próprios. Os efeitos admitem até 12 vozes simultâneas.
- **Explorar mansão** permite ouvir a mudança de ambiente. O Hall tem relógio e fonte. O Jardim de Inverno e a Área da Piscina usam água. A Biblioteca, a Sala de Música, a Sala de Jantar e o Quarto Principal têm lareira. A saída da sala interrompe os sons locais gradualmente.
- O teste `tests/atmosphere.tscn` valida os clipes, a reprodução, a troca de salas, os passos, a iluminação e as partículas. Com janela, o argumento de usuário `--captures=/caminho/existente` grava capturas opcionais.

### 1. Identidade Visual (`res://data/themes/investigando_theme.tres`)

- **Paleta oficial:**
  - Nogueira escura (painéis/fundos): `#241710` (opacidade `0.90–0.95`)
  - Latão/Ouro envelhecido (bordas, ícones, títulos): `#C9A14A` / destaque `#F0C96D`
  - Pergaminho creme (texto principal / bloco de notas): `#EFE5CE` / papel claro `#E3D4B3`
  - Azul noturno ardósia (overlay/sombras/botões secundários): `#162030`
  - Bordô carmim (acusação / alerta / perigo): `#8F232C`
  - Turquesa secreto (passagem secreta B): `#2EB8A6`
  - Verde esmeralda (confirmação / carta em mãos): `#2D8A68`
- **Tipografia:** Use fontes serifadas clássicas para títulos/placas (ex: *Cinzel* / *Playfair Display* ou fallback serif limpo) e *sans-serif* altamente legível para logs, dicas e bloco de notas (ex: *Inter* / *Source Sans*).
- **Micro-detalhes:** bordas finas douradas chanfradas (`StyleBoxFlat`), leve brilho em *hover*, botões com feedback sonoro de madeira/latão e zero uso de cores neon desalinhadas com o tema.

---

### 2. Fluxo de Telas Obrigatórias

1. **Splash (`splash.tscn`):**
   - Exibe `res://assets/images/splash.jpeg` em *fade-in* suave (1.8 s), vinheta escura e botão `"Toque para iniciar"` (ou transição automática para o menu principal).
2. **Menu Principal (`main_menu.tscn`):**
   - **Fundo vivo:** tabuleiro 3D da mansão acesa em órbita lenta (`menu_orbit`).
   - Logo central `res://assets/images/logo.png` com sutil sombra dourada.
   - *(Opcional: sobrepor discretamente uma faixa elegante indicando "EDIÇÃO 8 SUSPEITOS" ou ocultar a linha inferior da logo caso o usuário prefira coerência absoluta com as 8 cartas!)*
   - Botões principais: **Nova Partida**, **Continuar** (desabilitado se não houver save), **Como Jogar** (resumo ilustrado rápido em 4 abas), **Configurações** (volume, render/qualidade, velocidade de câmera/IA) e **Sair**.
3. **Configuração da Partida (`match_setup.tscn`):**
   - Seletor rápido de número de jogadores (**3 a 8**).
   - Lista de assentos com: retrato miniatura do suspeito, seletor de personagem, toggle **Humano / IA**, nome editável e dificuldade da IA (**Novato / Detetive / Mestre**).
   - Painel lateral recolhível de **Regras da Partida** (`2d6` vs `1d6`, `8 vs 6 suspeitos`, `Permanecer se convocado`, `Exigir Hall Central para acusar`, `Bloco automático`).
   - Botão **Iniciar Investigação** (transição fluida descendo a câmera sobre o tabuleiro e distribuindo cartas animadas!).
4. **HUD da Partida (`game_hud.tscn`):**
   - **Topo esquerdo:** placa do **turno atual** (retrato + nome + cor do suspeito + ícone Humano/IA + indicador de fase).
   - **Topo direito:** botões compactos: **Vista da Câmera** (Diorama / Isométrica 45° / Topo), **Histórico de Pistas** (log lateral recolhível), **Bloco de Notas** (abre/fecha gaveta), **Pausa/Menu**.
   - **Lateral direita (recolhível):** **Registro de Investigação** (ícones limpos: *"Srta. Rosa palpitou [Coronel + Faca + Biblioteca] → Prof. Lima contestou!"*).
   - **Base inferior (compacta):**
     - **Mão de Cartas (`card_hand_fan.gd`):** leque horizontal com as cartas reais `.jpeg` do jogador ativo! Em modo *pass-and-play* com 2+ humanos, oculta automaticamente com botão **"Ver Minhas Cartas"** (ou atrás da cortina de privacidade). Clicar numa carta abre *zoom* nítido em modal.
     - **Barra Contextual de Ações:** exibe apenas ações válidas agora:
       - `Jogar Dados` (ou valor restante de passos após rolar)
       - `Usar Passagem Secreta → [Destino]` (estilizada na cor Âmbar ou Turquesa!)
       - `Palpitar Aqui` (se entrou em cômodo ou foi convocado)
       - `Acusar!` (bordô — sempre com modal de confirmação dupla para evitar clique acidental!)
       - `Encerrar Turno`
5. **Cortina de Privacidade *Pass-and-Play* (`privacy_curtain.gd`):**
   - Sempre que muda de um jogador humano para outro (ou antes de revelar uma carta secreta de contestação), cobre a tela com painel elegante azul-escuro/nogueira:
     - Retrato do próximo jogador + texto: **"Passe o dispositivo para [Nome]"**
     - Botão grande: **"Sou [Nome] — Revelar"**
   - **Jamais** vaza as cartas do jogador anterior na transição!
6. **Modal de Palpite (`suggestion_modal.gd`):**
   - Exibido **dentro da cena 3D carregada do ambiente atual** (câmera em `CAM_OVERVIEW` / `CAM_SUGGESTION` destacando os personagens e armas reais no cenário!).
   - Mostra **Local Travado** (a carta `.jpeg` do cômodo atual com selo `"LOCAL ATUAL"`).
   - Carrossel visual de seleção: **1 Suspeito** (6 ou 8 cartas reais) + **1 Arma** (8 cartas reais).
   - Indicador útil em cada miniatura baseado no **Bloco de Notas** do jogador (mini ícone `✓`, `✗` ou `?` para facilitar escolhas estratégicas sem precisar fechar o modal!).
   - Ao confirmar, transporta visualmente o **personagem 3D citado** e a **arma 3D citada** para os slots internos da sala antes de iniciar a contestação.
   - Botão **"Confirmar Palpite"**.
7. **Modal de Contestação (`refutation_modal.gd`):**
   - Se o contestador for **humano**: abre atrás da cortina de privacidade mostrando o palpite e destacando as cartas compatíveis da mão dele → ele clica na carta que deseja mostrar em segredo.
   - Se o autor for humano, após a escolha de uma pessoa ou IA, abra novamente atrás da cortina para o **autor do palpite**, revelando a carta em animação 3D *flip* + botão `"Registrar e Fechar"`.
   - Se ninguém contestou: banner dourado público dramático **"Ninguém contestou o palpite!"** com efeito sonoro de tensão.
8. **Bloco de Notas Dedutivo (`notepad_panel.gd`):**
   - Gaveta lateral elegante com aparência de **bloco pautado de papel envelhecido** preso com clipe de latão!
   - Linhas agrupadas em 3 seções: **Suspeitos (6 ou 8)**, **Armas (8)**, **Locais (11)**.
   - Colunas: **Carta** | **Status Pessoal** | **Jogadores (`J1..Jn`)**.
   - Clique cicla o marcador na célula: `vazio` → `✗ (não tem)` → `✓ (tem!)` → `? (talvez/em palpite)`.
   - Opção no topo: botão `"Destacar Cartas em Aberto"` e resumo compacto `"Faltam X suspeitos • Y armas • Z locais"`.
   - Marcação automática (se ativada em `MatchConfig`): cartas próprias = `✓` verde; carta mostrada por jogador `K` = `✓` + `✗` nos demais; jogador que passou em `{S, W, R}` = ícone sutil `–` nessas células.
9. **Tela de Acusação e Revelação Final (`reveal_ending.gd`):**
   - Modal de seleção livre das 3 cartas (`Suspeito + Arma + Local`) + aviso claro: *"Atenção: se errar, você será eliminado da investigação!"*.
   - **Animação 3D:** câmera desce para a bandeja **`ENVELOPE CONFIDENCIAL`**, o selo de cera se rompe e as 3 cartas se erguem iluminadas!
   - **Vitória:** fanfarra *noir* triunfal, nome do vencedor, resumo das 3 cartas do crime, número de turnos, botão `"Ver Bloco Final"` e `"Nova Partida"`.
   - **Erro (Eliminação):** carimbo vermelho **`ACUSAÇÃO INCORRETA — ELIMINADO`**, aviso claro de que ele continuará na partida apenas mostrando cartas para contestar palpites.
   - **Todos eliminados:** `"O Crime Ficou Sem Solução..."` revelando as 3 cartas verdadeiras.

---

### 3. Design de Áudio e Atmosfera (*Game Feel*)

Configure barramentos no `AudioManager`: `Master`, `Music`, `Ambience`, `SFX`.

| Evento | Som / Atmosfera |
|---|---|
| **Ambiência contínua** | Noite sutil na mansão: vento/chuva leve lá fora, crepitar suave de lareira distante, tique-taque discreto de relógio de pêndulo (`Hall Central`). |
| **Música adaptativa** | Tema instrumental *mystery jazz / strings noir* em *loop* discreto (aumenta sutilmente a tensão quando alguém declara `Acusar!`). |
| **Dados físicos 3D** | Cliques realistas de marfim sobre madeira (disparados proporcionalmente à velocidade de colisão do `RigidBody3D`!). |
| **Passos por material** | Madeira/parquet (oco), mármore (eco curto), pedra/adega (grave), grama/jardim (suave). |
| **Abrir porta + transição de ambiente** | Maçaneta girando + range discreto de madeira + *whoosh* sutil de luz/ambiência da nova sala (ex: eco da `Adega`, lareira da `Biblioteca`, água da `Área da Piscina`). |
| **Passagem secreta** | Pedra deslizando + eco subterrâneo grave + brilho sutil ao emergir. |
| **Cartas** | Farfalhar de papel ao distribuir, *flip* seco ao revelar uma prova. |
| **Palpite / Ninguém contestou** | Acorde grave de piano/contrabaixo em *suspense* (*sting* curto). |
| **Carimbo / Bloco de notas** | Risco leve de lápis/tinta ao marcar célula; batida seca de carimbo ao eliminar. |
| **Vitória / Derrota** | Orquestra curta triunfal *noir* (vitória) vs nota longa melancólica de violoncelo (todos eliminados). |

---

### 4. Acessibilidade e Usabilidade

- Opção de **reduzir movimentos de câmera** (cortes mais curtos para quem tem sensibilidade).
- Contraste legível em todas as placas, botões e matriz do bloco de notas.
- Suporte completo a **mouse**, **trackpad** e **atalhos de teclado** (`Tab` alterna câmera, `B` abre/fecha bloco de notas, `Espaço` joga dados, `Esc` fecha modal/pausa).
- **Zero vazamento de informação** em partidas *pass-and-play*: limpar o *buffer* visual antes de abrir qualquer nova revelação!

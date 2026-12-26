# QUARK: File Teleportation with a Permanent Physical Key and a Self-Carrying 1024-Byte Envelope
# (Teleporte de arquivos com chave física permanente e envelope que carrega o destinatário)

**Autores:** Jonisclei Esquivel Silva — projeto pessoal independente, v4.1
**Status:** rascunho v1 (esqueleto) — alvo: IACR ePrint / comunidade de segurança prática

---

## Resumo (Abstract) — [PREENCHER em inglês, 150 palavras]

Borrão já validado: QUARK é um protocolo de transferência de arquivos que separa,
por naturezas diferentes, o ENDEREÇO da sessão (envelope de 1024 bytes, de valor
zero sem a chave) do SEGREDO permanente (grão de 8192 bits que nunca viaja pela rede).
Responde a uma fraqueza documentada dos sistemas de transferência com código-frase
(croc, magic-wormhole, Dropwire): *rendezvous entropy ≠ key entropy*. Estréia dois
mecanismos próprios: (1) tópicos de transporte sempre-hash por época — o observador
não sabe nem rotular que há uma sessão; (2) MICRO-QUARK: objetos nanometricos que se
embutem nos bytes de preenchimento aleatório do próprio envelope e renascem OFFLINE.
A origem pode se DESMATERIALIZAR após confirmação de COLAPSO e o destino pode
DEVOLVER pelo mesmo portal (raio-beta), sem copiar nada.

**Palavras-chave:** preparação de chaves fora de banda, envelope-1024, zero metadata,
transferência air-gap, reciprocidade de canal.

---

## 1. Introdução

1.1 Motivação: transferência pessoa-pessoa sem nuvem, sem conta, sem conversar com
    o servidor sobre o conteúdo.
1.2 O gargalo dos sistemas atuais: o "código" curto é ao mesmo tempo endereço E
    chave — quem ganha o código ganha o conteúdo.
1.3 A tese do QUARK: **endereço e segredo são objetos de naturezas diferentes** —
    (a) envelope físico de 1024 bytes (viaja por QR/WhatsApp/pendrive/CARTA),
    (b) grão permanente que jamais sai do par de máquinas.
1.4 Contribuições (lista numerada — [PREENCHER: reordenar por força]):
    C1. Separação conceitual rendezvous-entropy vs key-entropy aplicada a arquivos.
    C2. Envelope de tamanho sagrado (exatamente 1024 B) com a coordenada cifrada.
    C3. MICRO-QUARK: postal offline (objeto nano embutido, renasce sem internet).
    C4. Tópicos hash por época: o canal ignora que existe sessão.
    C5. Semântica de teleporte: DESMATERIALIZAÇÃO + COLAPSO + RAIO-BETA.
    C6. Candidato híbrido: portal via luz/mensageiro + massa via qualquer túnel.

## 2. Estado da arte e posicionamento (Related work)

O QUE CITAR E COMO (honestidade: primitivos padrão, inovação de composto):
- magic-wormhole / croc / CrocApp: código-frase + PAKE (SPAKE2) — o código É chave.
- Dropwire: código descartável + QR — "the code is your key" (servido uma vez).
- AirDrop (Apple): mesmo LAN, AWDL, não é internet-global.
- LocalSend / Snapdrop: LAN apenas.
- Composição WireGuard: PSK permanente fora de banda (parente conceitual do grão).
- BIP32 (bitcoin): árvore HMAC de chaves derivadas (parente da hierarquia do grão).
- Apple Wallet / certificados assinados em QR: objeto cifrado que se carrega sozinho
  (parente do postal micro-quark).
- rsync --remove-source-files: sombra da desmaterialização (sem E2E, sem retorno).
- Autoridade factual a transcrever citando: rendezvous entropy ≠ key entropy.

## 3. Arquitetura do QUARK (v4.1)

3.1 O GRÃO PRIMORDIAL (G): 1024 bytes aleatorios (8192 bits), ou destilado de frase
    com scrypt(N=2^14, r=8, p=1, salt fixo de domínio). Jamais transita pela rede.
3.2 HIERARQUIA DE CHAVES (por portal):
    raiz    = HMAC-SHA256(G, gluon||"")            // gluon = QUA-XXXXX-XXXXX
    n0      = HMAC-SHA256(raiz, 0x00000000)
    k_sel   = HMAC-SHA256(n0, 0x00000000)          // selo da massa
    k_fer   = HMAC-SHA256(n0, 0x00000001)[:32]     // Fernet (AES-256-CBC+HMAC)
    k_aes   = HMAC-SHA256(n0, 0x00000002)[:32]     // AES-256-GCM (camada02)
    k_nano  = HMAC-SHA256(n0, 0x00000003)[:32]     // AES-256-GCM ( MICRO-QUARK)
3.3 O ENVELOPE .QGLO (exatamente 1024 B):
    [0..6)    magic "QKPORT"
    [6]     n_core (1 B) — comprimento da cifra-core
    [7..19)   nonce_n (12 B)
    [19..19+n_core) cifra-core = AES-256-GCM(nonce, JSON{gluon,epoca,celula}, k_portal)
            k_portal = SHA-256(G || b"PORTAL::sigilo::v3")
    [19+n_core] MARCA_NANO = 0xFE (só quando postal)
    [..12)    nonce_nano  [..2)  len_ct_le  [..len_ct) cifra-nano (postal)
    resto     preenchimento aleatório (os bytes-juros que viram CARTA)
3.4 CANAL DE TRANSPORTE: tópico = "quark/v3/" + SHA-256(gluon|"|epoca|"|TUNEL")[:24]
    - sobe: up1/up2 = fragmentos Fernet (retained, qos=1)
    - baixo: manifesto (json + camada02): nome/tam/hash/n1/n2/sessao/devolucao/selo
    - sinal: ENVIADO / COLAPSO
    - LIMPEZA: COLAPSO → publisher esvazia todos os tópicos (retained morte).
3.5 ANTI-FANTASMA: cada manifesto carrega tag de sessão aleatória de 64 bits;
    o receptor filtra por sessão + por devolucao=True/False (residuais ignorados).
3.6 SEMÂNTICA DE TELEPORTE:
    - DESMATERIALIZAÇÃO: origem se apaga após COLAPSO confirmado (opt-in).
    - COLAPSO: o campo frío morre (limpeza dos retidos) — replay morre.
    - RAIO-BETA: devolução pelo MESMO portal (devolver/aguardar-devolucao).
3.7 MICRO-QUARK (postal): se zip ≤ 512 B → embutir no envelope; receber NÃO toca
    na internet (0.4 s no teste real); pasta renasce do próprio arquivo.
3.8 CANDIDATOS HÍBRIDOS: portal via QR (4 quadros, corte em BYTES 256+256+256+256)
    ou via mensageiro; massa via tunel MQTT (ou via postal, se nano).

## 4. Especificação formal das mensagens do protocolo [PREENCHER: tabelar cada
   campo, ordem, e os invariantes (n1/n2, hash, tag de sessão esperada, selo
   ANTES de deszipar, anti-caminho-hostil no deszipar)]

## 5. MODELO DE AMEAÇA FORMAL (formal threat model) — núcleo do paper

5.1 ATIVOS (o que é precioso):
    A_i1: conteúdo dos arquivos transferidos (antes/durante/depois).
    A_i2: G (grão) — comprometer G = comprometer TODOS os portais passados+idos.
    A_i3: metadados: existência de transferência, identidade das pontas, tamanho
          do objeto, timing.
    A_i4: envelope .qglo (documento físico da sessão).
5.2 ADVERSÁRIOS (o que existe de ruim):
    X1    OBSERVADOR PASSIVO DE REDE: vê tráfego MQTT (tamanhos/timing) mas não
          sabe de que, nem para quem; coleta as mensagens retidas.
          → impacto sobre A_i3: parcial — percebe que há fluxo com padrão QUARK
          (pode rotular tamanho/timing), mas os tópicos-hash não correlacionam pontas.
    X2    OPERADOR MALICIOSO DO BROKER: guarda tudo, correlaciona tudo, replay
          (publica mensagens antigas de volta) e tenta injetar mensagens nuevas.
          → confidencialidade ok sem G; replay tratado (epoca no tópico + sessão
          no manifesto + filtro); injeção é REJEITADA pelo selo HMAC k_sel da
          massa e pelo hash do manifesto (já testado na v3).
    X3    LADRÃO DO ENVELOPE: fotografa o QR da tela, "pega" o .qglo (WhatsApp/pen).
          → ganha SÓ ruído — sem G nada nele decifra; o envelope É o rastro, mas
          é rastro ilegível. Compromete A_i4 sozinho, não A_i1.
    X4    LADRÃO DO GRÃO: malware/espionagem no PC (ou frase fraca).
          → fica com a capacidade de tudo: já que G destila TUDO. Honestamente:
          protege-se com senha forte OU grão-aleatório em disco protegido.
    X5    MALWARE NO PONTO DE CHEGADA: depois que o objeto renasce no disco,
          nenhuma criptografia o salva — está fora do âmbito do protocolo.
5.3 PROPRIEDADES DE SEGURANÇA (o que o protocolo garante):
    P1 CONFIDENCIALIDADE dos dados na rede (contra X1,X2,X3): ∎ [argumento]
    P2 INTEGRIDADE ponta-a-ponta (hash de massa + selo HMAC-512 + tags AES-GCM): ∎
    P3 CERCA ANTI-REPLAY (sessão+época+COLAPSO): ∎
    P4 CORTE DE METADADOS (tópicos hash): ∎ parcial — timing/tamanho escapa.
    P5 REPRODUCIBILIDADE: um mesmo portal serves todas as vias (QR/MQTT/postal).
    P6 RECIPROCIDADE: raio-beta — devolução pelo mesmo portal ao retorno completo.
    P7 [OPEN] SEGREDO AVANÇADIÇO (forward secrecy): **NÃO ALCANÇADO hoje** —
       se G vaza, portais antigos (registrados) podem ser decifrados. [PREENCHER:
       discutir reforma pós-pauta (derivação por época + rotação) ]
    P8 CENÁRIO QUÂNTICO: AES-256/HMAC-SHA2 ok; Fernet (CBC+HMAC) removível num
       hardening futuro; sem troca de chaves quântico-vulnerável no caminho dado
       que G é pré-compartilhado físicamente (não há DH no rial). [PREENCHER: reescrever
       com linguagem formal de PQC]

## 6. Argumento de segurança (por propriedade, do P1 a P7) [PREENCHER: um parágrafo
   de argumento por item; citar onde cada posição já TESTADA (e2e, hashes bit-a-bit,
   sessão filtrada, injeção rejeitada, replay morto no campo limpo)]

## 7. TABELA COMPARATIVA (a tabela-mãe do paper)

| Propriedade                       | croc / wormhole | Dropwire | AirDrop      | QUARK 4.1                 |
|-----------------------------------|-----------------|----------|--------------|---------------------------|
| Código é ao mesmo tempo endereço+chave? | SIM (fragile)   | SIM      | n/a          | **NÃO — separados**       |
| Chave de valor que NUNCA viaja?   | NÃO             | NÃO      | n/a          | **SIM — grão 8192 bits**  |
| Canal obscurado (rótulo legível)?| código+QR legível| rótulo   | n/a          | **tópicos-hash por época**|
| Envelope físico offline?          | NÃO             | QR sozinho | NÃO        | **SIM — QR multi-quadro** |
| Micro-objeto renasce OFFLINE?     | NÃO             | NÃO      | NÃO          | **SIM — postal 1024 B**   |
| Devolve pelo MESMO canal (retorno)| NÃO             | NÃO      | NÃO          | **SIM — RAIO-BETA**       |
| Apaga origem após COLAPSO?        | NÃO             | NÃO      | NÃO          | **SIM — desmaterialização**|
| Multi-canal (QR+WhatsApp+pendrive)| NÃO             | parcial  | Broadcast LAN| **SIM — híbrido próprio** |
| Relay sabe o que há?              | ciphertext+metadados | dep. | n/a          | **ruído sem rótulo de sessão** |
| Anti-replay documentado?         | parcial         | NÃO      | n/a          | **sessão+época+COLAPSO**  |

[PREENCHER: linha com formato de citação formal para cada linha da tabela]

## 8. Avaliação empírica (os números que faltam) [PREENCHER NÚMEROS]
- Benchmark: 10 MB/100 MB/1 GB, taxa MB/s, latência até COLAPSO, retransmissão em
  rede suja (packet loss 5% / 20%), 2 PCs físicos e máquina de sandbox.
- Matriz de teste já executada manualmente (colar os logs de verdade que temos:
  e2e ida+raio-beta, hashes idênticos, QR bit-a-bit, postal offline 0.4 s, erre de
  grão recusado no portão, COLAPSO com limpeza do campo).
- Ferramenta: escrever runner automatizado (pytest) para publicar no GitHub.

## 9. Limitações e honestidade (secção OBRIGATÓRIA)
- Sem auditoria independente ainda (o próprio autor não é fonte credível).
- Código single-file; sem fuzzing; sem verificação formal.
- Segredos de frase fraca = bruteforce viável (scrypt endurece, não impede).
- Identidade das pontas: anonimato não é ofertado (ver X1/X3).
- Vida útil dos retidos do broker depende do operador (honesto).
- A proposta é de SISTEMA: mesma confiança nos padrões (AES-GCM/HMAC/scrypt).

## 10. Trabalhos futuros (a visão "IA no circuito" do autor)
- INTEGRAÇÃO IA/AGENTE: o protocolo é determinístico via CLI — agentes podem
  receber portal, abrir, ler, DEVOLVER pelo mesmo portal (raio-beta): QUARK como
  canal de correio seguro entre agentes humanos e IA na evolução iterativa.
- Formal verificação (Tamarin/ProVerif das sete propriedades P1..P8).
- PAKE opcional para enrollment (recuperar caso de chave vazada).
- Canais alternativos: LoRa/rádio, som (ggwave), cabo/plug — já elencados.
- App de bolso (Android/iOS) com QR de câmera nativa.

## Apresentação do estudo
- Apêndice A: layout byte-exato do envelope (tabelas).
- Apêndice B: referência dos comandos CLI (grao/abrir/enviar/receber/devolver/
  aguardar-devolucao/portal-qr/escanear/queimar).
- Apêndice C: glosario QUARK: grão, gluon, próton, corrente UP/DOWN, selo, COLAPSO,
  raio-beta, desmaterialização, postal micro-quark.

### Escada de submissão (passo a passo do autor)
1. Traduzir este rascunho para inglês formal.
2. Rodar a matriz de benchmarks (Sec. 8) e enxertar números reais.
3. Refinar alegações: nada de promessa sem prova (o modelo de ameaça é a linguagem
   da comunidade — é ELA que vale, não o entusiasmo).
4. Submeter: eprint.iacr.org (grátis, imediato) → depois pedir revisão a um
   revisor independente (concreto: contatar durch BSides/Crypto & Privacy Village
   comunidades onde voluntários de crypto fazem revisão de preprints)
5. Palestra: PythonBrasil/BSides São Paulo primeiro (demo ao vivo); DEF CON Village
   Nível 2; instituições acadêmicas depois de revisor externo assinar junto.

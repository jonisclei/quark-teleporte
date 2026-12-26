# QUARK — Teleporte de arquivos sem nuvem e sem conta

Protocolo de transferência de arquivos que separa o **endereço** do **segredo**:

- **Envelope de 1024 bytes** (`.qglo`): viaja por QR, WhatsApp, pendrive ou carta.
  Sozinho, não vale nada — é ruído ilegível.
- **Grão secreto**: nunca viaja pela rede. Fica nas máquinas das duas pessoas.
  Só com ele o envelope abre e o arquivo renasce.

Quem rouba o envelope rouba só ruído.

## Por que isso importa
Nos sistemas atuais de enviar arquivo com código (croc, magic-wormhole),
o código curto é ao mesmo tempo o endereço **e** a chave.
Quem pega o código, pega o arquivo. O QUARK separa as duas coisas.

## O que ele faz
- Envia pasta/arquivo pela internet sem nuvem e sem conta.
- **MICRO-QUARK**: arquivo pequeno vai embutido no próprio envelope e
  renasce **offline**, sem tocar na internet.
- Portal por QR code (4 quadros) ou mensageiro.
- Origem pode se apagar após a confirmação (desmaterialização).
- Devolução pelo mesmo portal (raio-beta).
- O servidor do meio vê só blobs com hash: nem sabe que existe uma sessão.

## Como testar
```bash
pip install -r requirements.txt
python quark.py grao      # cria o grão (copie pro outro PC por pendrive)
python quark.py abrir     # gera o envelope .qglo de 1024 bytes
python quark.py enviar MINHAPASTA --portal X.qglo
python quark.py receber X.qglo
```

## Segurança (honesto)
- AES-256-GCM + HMAC, chaves derivadas do grão.
- Integridade ponta a ponta; injeção e replay rejeitados.
- Limites conhecidos: o grão precisa ser combinado antes entre as pessoas;
  o servidor vê tamanho/horário do tráfego; ainda não há segredo avançadiço.

Detalhes no [whitepaper](whitepaper_quark.md).

## Autor
Projeto pessoal independente de **Jonisclei Esquivel Silva**.

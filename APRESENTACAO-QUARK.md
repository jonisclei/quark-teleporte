# QUARK — Teleporte de arquivos sem nuvem, sem conta, sem código que vale ouro

## O problema
Nos sistemas atuais de enviar arquivo com código (croc, magic-wormhole),
o código curto é ao mesmo tempo o **endereço** e a **chave**.
Quem pega o código, pega o arquivo.

## A ideia do QUARK
Separar o que é de naturezas diferentes:
- **Envelope de 1024 bytes** (.qglo): viaja por QR, WhatsApp, pendrive ou carta.
  Sozinho, não vale nada — é ruído ilegível.
- **Grão secreto**: nunca viaja pela rede. Fica nas máquinas das duas pessoas.
  Só com ele o envelope abre e o arquivo renasce.

Quem rouba o envelope rouba só ruído.

## O que ele faz
- Envia pasta/arquivo pela internet sem nuvem e sem conta.
- **MICRO-QUARK**: arquivo pequeno vai embutido no próprio envelope e
  renasce **offline**, sem tocar na internet.
- Portal por QR code (4 quadros) ou mensageiro.
- Origem pode se apagar após a confirmação (desmaterialização).
- Devolução pelo mesmo portal (raio-beta).
- O servidor do meio vê só blobs com hash: nem sabe que existe uma sessão.

## Segurança (honesto)
- Criptografia forte: AES-256-GCM + HMAC, chaves derivadas do grão.
- Integridade conferida ponta a ponta; injeção e replay rejeitados.
- Limites conhecidos: o grão precisa ser combinado antes entre as pessoas;
  o servidor vê tamanho/horário do tráfego; ainda não há segredo avançadiço
  (se o grão vazar, portais antigos registrados podem ser abertos).

## Pra quem serve
Jornalista, advogado, empresa e qualquer pessoa que precise mandar
documento sensível sem deixar cópia em nuvem de terceiros.

## Demonstração em 2 minutos
1. Criar o grão uma vez e copiar pro outro PC (pendrive).
2. Abrir um portal: nasce o envelope .qglo de 1024 bytes.
3. Mandar o envelope por WhatsApp/QR.
4. Enviar a pasta; do outro lado, receber e ver renascer idêntica.
5. Mostrar que, sem o grão, o envelope não abre.

## Autor
Projeto pessoal independente de Jonisclei Esquivel Silva. Protocolo, código e whitepaper próprios.

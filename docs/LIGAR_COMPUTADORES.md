# Ligar os computadores antes da aula

O sistema pode ligar os computadores de um ambiente alguns minutos antes de cada aula reservada, pelo **Wake-on-LAN**: um sinal pela rede que acorda o computador desligado.

O sinal só anda **dentro da rede da escola**. Como o site fica no PythonAnywhere (fora da escola), um computador da escola que fica ligado (o servidor do TI, por exemplo) roda um programa pequeno. Ele pergunta ao site o que ligar e manda o sinal.

## 1. Preparar os computadores do ambiente

Em cada computador:

1. Na **BIOS/UEFI**, ligue a opção *Wake on LAN* (às vezes chamada *Power On by PCI-E* ou *Resume by LAN*).
2. No Windows, abra o **Gerenciador de Dispositivos** → Adaptadores de rede → a placa de rede → Propriedades:
   - na aba **Gerenciamento de energia**, marque "Permitir que este dispositivo ative o computador" e "Somente permitir um pacote mágico";
   - na aba **Avançado**, ligue *Wake on Magic Packet*.
3. Se puder, desligue a **Inicialização rápida** (Painel de Controle → Opções de energia → Escolher a função dos botões de energia). Com ela ligada, muitos computadores não acordam.
4. Anote o **endereço MAC**: no Prompt de Comando, `getmac /v` (a coluna "Endereço físico" da placa com fio, por exemplo `00-1A-2B-3C-4D-5E`).

O Wake-on-LAN funciona melhor com cabo. Pelo Wi-Fi quase nunca funciona.

## 2. Cadastrar no sistema

1. **Configurações → Ambientes → Editar** o laboratório. No campo **Computadores**, coloque um endereço por linha. Pode ter um nome antes:
   ```
   PC01 00:1A:2B:3C:4D:5E
   PC02 00-1A-2B-3C-4D-5F
   ```
2. **Configurações → Regras → Ligar os computadores**: marque a caixa e escolha quantos minutos antes (padrão 10).

## 3. Criar a chave

No `.env` do site, coloque uma chave longa e aleatória. Para criar uma:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

```
WOL_CHAVE=a-chave-que-apareceu
```

Depois, recarregue o site (Reload na aba Web do PythonAnywhere). Não coloque a chave em commits nem em mensagens.

## 4. Rodar o programa num computador da escola

O computador precisa ter o Python 3 e ficar ligado no horário das aulas, na mesma rede dos laboratórios. Copie o arquivo `scripts/ligar_computadores.py`; ele não precisa do resto do projeto.

1. Teste com um computador desligado:
   ```bash
   python ligar_computadores.py --testar 00:1A:2B:3C:4D:5E
   ```
2. Teste a conversa com o site (no Windows, `set`; no Linux, `export`):
   ```bash
   set WOL_CHAVE=a-chave
   python ligar_computadores.py --site https://seusite.pythonanywhere.com
   ```
3. Deixe rodando sozinho. Escolha uma das formas:
   - **Agendador de Tarefas do Windows**: uma tarefa que repete **a cada 5 minutos**, das 6h às 22h, com o comando acima e a variável `WOL_CHAVE` definida no usuário da tarefa;
   - ou o programa sempre aberto, com `--repetir 5`.

Se a rede dos laboratórios for outra sub-rede, use `--broadcast` com o broadcast dela (por exemplo `--broadcast 192.168.10.255`).

## Servidor dentro da escola

Se o sistema rodar num servidor da própria escola (MySQL local), não precisa do programa. Agende a cada 5 minutos:

```bash
python manage.py ligar_computadores
```

`--mostrar` só mostra o que seria ligado, sem mandar o sinal.

## Não está ligando?

- Rode `--testar` com o MAC: se não ligar, o problema está no computador (BIOS, placa de rede, inicialização rápida) ou na rede (o sinal não passa de uma sub-rede para outra sem configurar o roteador).
- O programa mostra "O site recusou: chave errada": confira a `WOL_CHAVE` dos dois lados.
- "Desligado no site": marque a caixa em Configurações → Regras.

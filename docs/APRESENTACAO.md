# Apresentação da Agenda FESFX

Roteiro de **10 minutos** para apresentar o sistema à direção e à coordenação, contado como uma história de um dia na escola (e não como um passeio pelas telas). O resumo para entregar impresso está em [`RESUMO_UMA_PAGINA.md`](RESUMO_UMA_PAGINA.md).

## Antes (no dia anterior)

1. **Site de demonstração**, com dados de exemplo (cerca de 4 meses de reservas, uso e chamados), para não mexer nos dados reais:

   ```
   python scripts/demonstracao.py preparar
   python scripts/demonstracao.py createsuperuser
   python scripts/demonstracao.py runserver 8010
   ```

   Abra `http://127.0.0.1:8010`. Todas as páginas mostram a faixa "DEMONSTRAÇÃO". Na demonstração, entrar não pede o código por e-mail. Para recomeçar do zero, rode `preparar` de novo.
2. Deixe abertas, em abas: **Início**, **Agenda**, **Painel de controle**, **Relatórios → Resumo do mês** e a página de **QR da sala** (Configurações → Salas de aula → QR).
3. Tenha um **celular** à mão (de preferência espelhado no projetor) para as partes 1, 2 e 3.
4. Imprima o resumo de uma página, uma cópia por pessoa.

## Roteiro (10 minutos)

| Tempo | O que mostrar | O que dizer |
|---|---|---|
| 0:00 | **O problema** (sem tela) | "Hoje as reservas dos laboratórios ficam em planilha e mensagem; os chamados da Tecnologia Educacional, no AppSheet. Ninguém sabe ao certo o que está livre, quem usou e quanto tempo a equipe leva para atender." |
| 1:00 | **1. A professora reserva** — celular, Início → toca num horário livre do card Hoje | "Ela vê o que está livre hoje e reserva em três toques. A janela já mostra só o turno escolhido; depois das 18h30, já sugere o dia seguinte." |
| 2:30 | **2. Confirma o uso** — Agenda (Dia) e o card "Confirme o uso" | "Depois da aula, um toque: usou ou não usou. É isso que mostra se o ambiente reservado foi de fato aproveitado." |
| 3:30 | **3. O projetor falha** — QR da sala no celular, formulário de chamado | "Na sala, ela lê o QR da porta e chama a Tecnologia Educacional, sem precisar de login." |
| 4:30 | **4. A equipe atende** — Painel de controle (Início da equipe: "Precisa de atenção") | "O chamado chega na hora, com som e notificação. A equipe assume, resolve e o sistema conta o prazo sozinho." |
| 6:00 | **5. A coordenação acompanha** — Relatórios → **Resumo do mês** | "Num lugar só: quantas aulas foram reservadas, quantas tiveram check-in, qual ambiente é o mais disputado e quanto tempo os chamados levam. Comparado com o mês anterior." Mostre **Imprimir ou salvar PDF**. |
| 7:30 | **6. Os gráficos** — Relatórios → Visão geral → Gráficos | "Cada gráfico tem Download, para levar para reuniões e apresentações." |
| 8:30 | **7. Confiança** — rodapé → **Privacidade** | "Os dados seguem a LGPD: o que é guardado, quem vê, por quanto tempo e como pedir a exclusão. Cópia de segurança todos os dias, código por e-mail para entrar." |
| 9:15 | **Próximos passos** (sem tela) | Ver abaixo. |

## Números para citar (do site de verdade, na semana da apresentação)

Abra **Relatórios → Resumo do mês** no site publicado e anote: aulas reservadas, taxa de check-in, ambiente mais disputado e tempo médio para resolver os chamados. Os números da demonstração são de exemplo: deixe isso claro se usá-los.

## Perguntas que costumam aparecer

- **Quanto custa?** Hoje o site está no plano gratuito do PythonAnywhere, que precisa ser renovado todo mês. O plano pago (cerca de US$ 10 por mês) mantém o site sempre no ar e permite o endereço da escola.
- **Quem mantém?** O sistema tem mais de mil testes automáticos, cópia de segurança diária e um passo a passo de publicação (`docs/PUBLICAR_PYTHONANYWHERE.md`).
- **E se o site cair?** O endereço `/saude/` diz se o site e o banco estão no ar; dá para cadastrá-lo num monitor gratuito que avisa por e-mail.
- **Os dados ficam seguros?** Conexão segura (HTTPS), código por e-mail para entrar, bloqueio depois de senhas erradas, registro de segurança e a página de Privacidade (LGPD).
- **Os professores vão conseguir usar?** O teste com professores (`docs/TESTE_USABILIDADE.md`) mede isso antes da beta.

## Próximos passos para propor

1. **Plano pago e endereço da escola** (ex.: `agenda.fsfx…`), com a TI da FSFX (`docs/DOMINIO_FSFX.md`).
2. **Teste com 3 a 5 professores** e ajustes do que aparecer.
3. **Beta**: todos os professores, com um recado da coordenação.
4. Depois: **entrar com a conta Google da escola**, se a escola usar Google Workspace.

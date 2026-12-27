# Roadmap proposto

Este roadmap descreve dependências futuras, não um cronograma aprovado. O
checkout já contém alguns fluxos locais; nenhum deles, por si só, prova
prontidão de produção.

## Gates antes de um lançamento com contas reais

1. Configurar OIDC, domínios e retorno do app no ambiente publicado.
2. Migrar a persistência SQLite para uma base apropriada, com ownership,
   backup, restauração e exclusão verificados.
3. Repetir testes de autorização e isolamento e revisar o modelo de ameaça.
4. Inspecionar fluxos essenciais em desktop e larguras compactas.
5. Confirmar termos legais, retenção e contratos dos provedores usados.

## Próximas integrações propostas

### Continuidade entre plataformas

Definir sincronização, conflitos, exportação e exclusão para dados escolhidos
pela pessoa. A Biblioteca web e os workspaces Windows atuais são locais.

### Computer-use no Windows

Unificar aprovações num broker nativo para arquivos, navegador e ações de
desktop. Começar pelas capacidades já presentes e manter leitura local
separada de envio de conteúdo ao modelo remoto. Busca ampla, edição arbitrária,
comandos e automação de navegador pelo modelo continuam pendentes.

### Brain

Avaliar uma integração somente depois de definir propriedade de dados,
isolamento, contrato de memória, política de autorização e testes de qualidade.
O runtime Python e o protótipo Rust permanecem em pesquisa local.

### Serviços externos e e-mail

Escolher primeiro uma API oficial por necessidade concreta. Definir OAuth,
escopos, revogação, retenção, tratamento de falhas e custos. Inbox e caixa
postal exigem provedor e operação reais antes de aparecerem como capacidade.

### Aplicativos móveis

Decidir quais fluxos precisam de clientes Android e iOS além do frontend web.
Notificações e controle de PC dependem de contratos do sistema operacional,
conectividade e aprovação no computador.

## Regra de avanço

Uma interface pronta não conclui um gate. Avance só com implementação, testes
relevantes, evidência de sucesso, comportamento de falha e limites documentados.

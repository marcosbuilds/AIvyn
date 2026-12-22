# Protótipo Rust do Brain

**Status:** inativo e fora da arquitetura de referência.

Esta pasta preserva uma exploração independente em Rust para configuração, embeddings locais e recuperação SQLite. O terminal do Brain Lab não a inicia; o runtime Python em brain/vynbrain/ permanece canônico. O código não participa da suíte atual, do CI nem da integração com backend, clientes ou deploy.

O pacote ainda não tem uma verificação de build registrada. Em 22/12/2026, Cargo não estava disponível neste checkout, então cargo check não foi executado. Não tratar o protótipo como pronto para uso.

Mudanças futuras devem manter a separação explícita entre esta pesquisa Rust e o runtime Python ativo.
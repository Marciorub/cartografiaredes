# ADR-003: Preservação do Protótipo Original v1 e Compatibilidade JSON

- **Status**: Aceita
- **Data**: 2026-11-29

## Contexto
O protótipo inicial (`cartografia_reconectiva_prototipo_corrigido.html`) foi criado coletivamente por membros do grupo de pesquisa e já contém decisões pedagógicas e visuais reconhecidas pela equipe. Pesquisadores podem já possuir projetos salvos em arquivos `.json` exportados por essa versão (`cartografia-reconectiva-local-v1`).

## Decisão
1. Manter o arquivo original **intacto e imutável** em `original/cartografia_reconectiva_prototipo_corrigido.html` e acessível na rota `/prototipo-original`.
2. Evoluir a nova arquitetura MVC dentro de `app/` preservando fidelidade visual e funcional às 5 etapas iniciais antes de introduzir extensões mais complexas.
3. Garantir que o serviço de importação/exportação no Marco 2 aceite integralmente o schema JSON do protótipo v1.

## Consequências
- **Positivas**: o grupo consegue validar a migração comparando lado a lado o original e o sistema MVC, sem perder nenhum dado previamente criado no navegador.
- **Atenções**: qualquer evolução futura no formato JSON de exportação deve manter retrocompatibilidade na importação de arquivos `v1`.

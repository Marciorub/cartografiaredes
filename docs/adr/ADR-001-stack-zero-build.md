# ADR-001: Stack Zero-Build com FastAPI, Jinja2, HTMX e Alpine.js

- **Status**: Aceita
- **Data**: 2026-11-29

## Contexto
O sistema é desenvolvido para um grupo de pesquisa acadêmica, inicialmente hospedado em um servidor doméstico Linux com recursos contidos (`1.0` CPU e `512M` RAM por container) e posteriormente migrável para o datacenter da universidade. Além disso, o código precisa permanecer legível por humanos com facilidade de manutenção por pesquisadores e bolsistas, sem pipelines complexos de compilação JavaScript.

## Decisão
Adotar arquitetura **Server-Driven Zero-Build**:
- **Backend**: Python 3.12+, FastAPI (assíncrono), Pydantic v2 e Uvicorn.
- **Frontend**: Templates Jinja2 renderizados no servidor + Tailwind CSS (Play CDN) + HTMX (atualizações parciais sem recarregar a página) + Alpine.js (micro-interações de UI) + Lucide Icons, seguindo padrões modernos da plataforma web (`<dialog>`, Popover API, `<details>`).
- **Restrição explícita**: não introduzir `npm`, `node_modules`, bundlers (Webpack/Vite) ou frameworks SPA pesados (React/Angular/Next.js).

## Consequências
- **Positivas**: baixíssimo consumo de RAM (~50–90 MB em execução), zero etapa de build no deploy, código HTML/Python diretamente legível e simples de depurar.
- **Atenções**: scripts carregados de CDNs fixados em versão devem utilizar hashes **SRI** (`integrity="sha384-..."`) e `crossorigin="anonymous"` para segurança e previsibilidade.

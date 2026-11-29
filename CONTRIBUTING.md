# Guia de Contribuição — Cartografia Reconectiva

Obrigado pelo interesse em colaborar com a evolução da **Cartografia Reconectiva**! Este projeto valoriza **código didático, legível por humanos e rigorosamente documentado em português (`pt-BR`)**, para que tanto desenvolvedores quanto pesquisadores do grupo consigam compreender como o método se traduz em software.

---

## 1. Princípios de Qualidade e Legibilidade

1. **Comentários claros em `pt-BR`**:
   - Todo módulo Python deve abrir com uma docstring explicando **qual é a responsabilidade daquele arquivo** e como ele se encaixa no MVC.
   - Funções públicas, rotas FastAPI e regras de negócio devem ter docstrings curtas e objetivas.
   - Templates Jinja2, CSS e JavaScript devem conter comentários explicando decisões não óbvias (especialmente regras metodológicas e acessibilidade).
2. **Arquitetura Zero-Build**:
   - Não adicione `package.json`, `npm` ou `node_modules`. Mantenha o frontend leve com Jinja2 + Tailwind CDN + HTMX + Alpine.js.
3. **Preservação do protótipo original**:
   - Não edite `original/cartografia_reconectiva_prototipo_corrigido.html`; ele é nossa referência histórica imutável.
4. **Privacidade e Direitos Autorais**:
   - **Nunca** faça commit de arquivos `.env`, bancos `.db` reais ou textos/PDFs protegidos por direitos autorais (`referências_privadas/`).

---

## 2. Fluxo de Trabalho com Git e GitHub

1. **Crie uma branch a partir da `main` atualizada**:
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feat/nome-curto-da-melhoria
   ```
   Prefixos recomendados: `feat/` (nova funcionalidade), `fix/` (correção), `docs/` (documentação), `refactor/` (reorganização interna).

2. **Faça commits pequenos e descritivos** (padrão *Conventional Commits* em português):
   - `feat: cria modelos SQLAlchemy para projetos, pistas e evidências`
   - `docs: adiciona diagrama ER em docs/arquitetura.md`
   - `fix: corrige validação de exclusão de pista com evidência`

3. **Rode o linter e os testes antes de abrir o Pull Request**:
   ```bash
   ruff check .
   pytest -v
   ```

4. **Abra um Pull Request para a `main`** preenchendo o checklist automático e descrevendo o impacto para os pesquisadores do grupo.

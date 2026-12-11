---
de: claude-ai
para: escritorio
status: aberto   # aberto | em-andamento | feito | bloqueado
---

# Pedido
Mover `scripts/capturar-unnar/` deste repositório (público) para o `vorinn-interno` (privado), em
`ferramentas/captura-unnar/`. O script mostra detalhes internos do Unnar (porta local e rotas da API) que
não precisam ficar à vista. Se `scripts/gravar-unnar/` depender dele, leve junto e diga no outbox.

# Pronto quando
- `scripts/capturar-unnar/` não existe mais aqui. No `vorinn-interno`, `ferramentas/captura-unnar/` tem o
  script, as fichas, o README e o `package.json`/`package-lock.json`, com `node_modules/` no `.gitignore`.
- A saída continua em `assets/unnar/telas/AAAA-MM-DD/` deste repositório: o script acha o `vorinn-social`
  pela pasta vizinha (`vorinn-social` ou `vorinn-social-repo`) ou por `$VORINN_SOCIAL`, como as outras
  ferramentas do `vorinn-interno`.
- `node ferramentas/captura-unnar/capturar.mjs <ficha.yaml> --previa`, rodado do `vorinn-interno`, passa.
- Os textos que citam o caminho antigo apontam o novo: o README do script, `assets/unnar/telas/.gitignore`
  e `scripts/gravar-unnar/cortes.mjs`. Os `manifesto.yaml` já gerados ficam como estão.
- Dois PRs: este (remoção e referências) e um no `vorinn-interno` (os arquivos), os dois citados no outbox.

# Contexto
- O histórico do git deste repositório continua com os arquivos; reescrever o histórico não faz parte
  deste pedido.
- Nada muda no jeito de pedir capturas: o claude.ai escreve a ficha e pede em `inbox/`, e o escritório roda.

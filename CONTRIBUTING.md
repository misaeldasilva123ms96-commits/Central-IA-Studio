# Primeira contribuição / First contribution

Perguntas e relatos de uso vão para [Discussions](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/discussions). Procure uma [issue existente](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/issues) antes de abrir outra. Segurança tem [canal privado](SECURITY.md). Para ajudar sem programar, teste um guia em perfil vazio, revise a tradução ou informe hardware e resultados sem dados pessoais.

1. Selecione uma tarefa pequena, diga como pretende validá-la e aguarde alinhamento para mudanças grandes. A candidata está na branch `feat/desktop-0.8` da PR #13. Confirme a base da tarefa antes de começar.
2. Faça um fork, crie uma branch e use Python 3.12 e Node 22. Execute na raiz em um ambiente virtual descartável.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm ci --prefix frontend
npm run build --prefix frontend
.\.venv\Scripts\python.exe -m pytest -q
```

No Linux use `.venv/bin/python`. Para trabalhar só no site, basta `python -m http.server 8080 --bind 127.0.0.1 --directory site`. Confira os dois idiomas, tema, teclado e telas pequenas. O site não requer conta nem chave.

3. Teste em diretório de dados novo. Não envie GGUF, bancos, anexos particulares, chaves, caminhos pessoais ou logs brutos. Preserve consentimento de Agente/MCP, backups e compatibilidade entre formatos. Leia [o guia técnico](DEVELOPMENT.md) e [a migração](docs/MIGRACAO_DE_DADOS.md).
4. Abra uma PR pequena com problema, reprodução, mudança, testes e limitações. Para dependências, informe a origem, licença, versão e motivo. Para UI, use captura com conteúdo sintético. Revise o [código de conduta](CODE_OF_CONDUCT.md).

**English:** Questions and voluntary hardware reports belong in Discussions. Use private security reporting for vulnerabilities. Keep patches small, test in a fresh profile, document results and never attach private data or models. English contributions are welcome.

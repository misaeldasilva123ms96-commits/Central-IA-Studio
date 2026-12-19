# Central IA Studio

A partir da 0.8.0, distribua o aplicativo somente pelo instalador Windows x64.
ONEFILE e ONEDIR são verificações internas de compatibilidade. Preserve a paridade
de código, versão, commit, frontend, motor e esquema de dados. Exija os testes
dos dois formatos e o ciclo de instalação antes de disponibilizar o Setup.
Os modelos GGUF permanecem externos. Consulte docs/DESKTOP_0_8.md.

Não faça merge nem publique releases sem autorização explícita do usuário.
Não apague dados de origem ou versões anteriores. Migrações não podem sobrescrever
bases existentes; mantenha backup consistente do SQLite e a origem intacta.
Consulte docs/ONEFILE_WINDOWS.md e docs/MIGRACAO_DE_DADOS.md ao mudar empacotamento,
caminhos, inicialização ou persistência. Preserve os controles de Agente/MCP.

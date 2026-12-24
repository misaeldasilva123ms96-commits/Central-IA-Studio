# GitHub Pages

Prévia local na raiz com `python -m http.server 8090 --bind 127.0.0.1 --directory site`. Abra [PT](http://127.0.0.1:8090/) e [EN](http://127.0.0.1:8090/en/). O diretório site contém todos os arquivos necessários. Não exponha o diretório do projeto.

O [site oficial](https://misaeldasilva123ms96-commits.github.io/Central-IA-Studio/) apresenta a 0.9.0 Beta Oficial no canal estável. O [manual](../MANUAL_090.md) e o [guia da beta](../BETA_090.md) acompanham a branch `main`. A tag preserva a documentação original.

1. Revise as páginas em português e inglês, em telas estreitas e largas. Confira temas, teclado, mídia, links e avisos de segurança.
2. Execute o [fluxo manual](../../.github/workflows/pages.yml) na revisão aprovada da `main`. Ele publica apenas `site/`. Não é necessário gerar um instalador, mover a tag ou assinar novamente os manifestos.
3. O fluxo exige que a tag assinada original pertença ao histórico da revisão e que a versão mais recente seja a v0.9.0 publicada no canal estável. Compara os hashes dos dois manifestos e das duas assinaturas com os arquivos já verificados. Confere o SHA-256 fixado do instalador com o GitHub e SHA256SUMS.txt antes de inserir o valor nas duas páginas.
4. Confira [PT](https://misaeldasilva123ms96-commits.github.io/Central-IA-Studio/) e [EN](https://misaeldasilva123ms96-commits.github.io/Central-IA-Studio/en/) em HTTPS após o deploy. Para desfazer uma alteração de conteúdo, reverta somente a revisão do site e execute o fluxo novamente.

Uma nova release exige revisar a tag, a versão, os links e os hashes após validar as assinaturas Ed25519. Se alguma verificação falhar, investigue a divergência antes de publicar.

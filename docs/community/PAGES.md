# GitHub Pages

Prévia local na raiz com `python -m http.server 8090 --bind 127.0.0.1 --directory site`. Abra [PT](http://127.0.0.1:8090/) e [EN](http://127.0.0.1:8090/en/). O diretório site contém todos os arquivos necessários. Não exponha o diretório do projeto.

Antes da publicação, revise as duas páginas em celular e desktop, tema, imagens, vídeo, idioma e navegação pelo teclado. Confira a tag experimental, nome e SHA-256 do Setup com a release e seus manifestos. Evite o atalho latest, que pode apontar para outro formato. Confira os links para a branch após eventual merge.

Somente após aprovação, use Settings → Pages → GitHub Actions no repositório público. Configure um fluxo manual restrito à revisão aprovada, com checkout, configure-pages, upload-pages-artifact apontando exclusivamente para site e deploy-pages no ambiente github-pages com aprovação do mantenedor. Fixe as ações por SHA revisado. Permissões de leitura do conteúdo, pages write e id-token write apenas onde necessárias. [Guia do GitHub](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

Confirme HTTPS, subdiretório /Central-IA-Studio/, /en/ e links de download antes de propor a mudança da homepage. Para reverter, reimplante o último site aprovado. Não há fluxo automático de publicação nesta entrega.

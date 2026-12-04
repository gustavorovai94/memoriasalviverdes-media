# Configuracao (uma vez so)

Repositorios: `memoriasalviverdes-auto` (privado: busca noticias) e `memoriasalviverdes-media` (publico: gera, aprova e posta).

## Segredos do Instagram (neste repositorio: Settings > Secrets and variables > Actions)
- `IG_USER_ID`: id da conta Instagram profissional.
- `IG_ACCESS_TOKEN`: token de Pagina do Facebook (nao expira) com instagram_basic, instagram_content_publish, pages_show_list, pages_read_engagement.

## Como funciona
- Rascunho = Pull Request neste repo (pasta `drafts/<id>/`). Merge = aprovado: o Actions valida e posta.
- Fechar o PR sem merge = rejeitado (nada e postado).
- Teste manual de uma postagem ja aprovada: Actions > "Publicar no Instagram" > Run workflow > nome da pasta.

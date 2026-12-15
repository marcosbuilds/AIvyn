# Mascote Vyn: arte ativa e material 3D legado

## Arte ativa

O kit AIvyn v1 fornece o mascote Vyn em forma de V, sem boca, em PNG e WebP transparentes. A web usa `frontend/assets/brand/mascot/Vyn-sem-sorriso.webp`; o aplicativo Windows usa o PNG original em `app/windows/Assets/Brand/`. Os arquivos fonte preservados estão em `docs/brand/assets/mascot/`.

Mantenha olhos, forma em V, braços, pés, paleta, ponto terracota e textura. O mascote pode acompanhar áreas editoriais e de identidade. O símbolo circular de rede neural continua sendo o ícone do produto.

## Modelos 3D antigos

Os modelos 3D de versões anteriores não são usados, não estão versionados e
estão ignorados pelo Git; a versão atual não os carrega. Eles ainda existem
fisicamente no workspace local e podem ser servidos pelo preview estático se
alguém conhecer a URL do arquivo. A remoção física foi tentada nesta rodada,
mas a ferramenta de arquivos bloqueou a operação. Uma futura animação exige
novo arquivo de origem aprovado e um fluxo de publicação revisado.

## Limites de apresentação

- Respeitar `prefers-reduced-motion` e manter a experiência sem áudio.
- Não esconder conteúdo ou ações atrás de um canvas 3D.
- Usar apenas a arte sem boca fornecida; não desenhar expressões novas por cima.
- Assets públicos podem ser baixados ou capturados pelo navegador; a UI não pode impedir isso tecnicamente.

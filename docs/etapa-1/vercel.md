# Publicar la muestra en Vercel

`vercel.json` ya lo configura todo: instala, compila con `npm run demo:web` y publica `apps/muestra/dist-web` (unos 235 MB, porque cada modelo va también en gzip; al entrar se descargan unos 50). No necesita claves ni variables.

## Conectarlo, una sola vez

Hazlo **después de integrar la propuesta n.º 1**: hasta entonces `main` no contiene la muestra y el primer despliegue fallaría.

1. Entra en <https://vercel.com/new> con tu cuenta de GitHub.
2. Elige `VYORA-GameStudio/LONDONBUSSIMULATOR`. Si no aparece, pulsa «Adjust GitHub App Permissions» y autoriza el repositorio.
3. Deja los valores que propone y pulsa **Deploy**.

Desde entonces, cada propuesta de cambios genera una dirección de prueba, e integrar en `main` actualiza la pública.

**Coste cero:** usa solo el plan gratuito (Hobby). Vercel lo limita a uso personal y no comercial: si el juego se vende o lleva publicidad, habrá que cambiar de alojamiento o de plan.

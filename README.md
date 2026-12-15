# Isla Paraíso Autopilot

Sistema que **diseña y publica solo** en el Instagram de **Isla Paraíso Properties** ([@islaparaiso.properties](https://www.instagram.com/islaparaiso.properties/)), la inmobiliaria de Inca. Es el mismo motor que usa Te Cubrimos, con la marca, los temas y los textos de la agencia.

1. **Diseña las piezas** (imágenes, carruseles y reels con vídeo real) a partir de los textos de `content/posts.yaml`.
2. **Publica** seis veces por semana, alternando: imagen o carrusel lunes, miércoles y viernes a las 14:00; reel martes y jueves a las 20:00 y sábados a las 11:30. Va media hora desplazado respecto a Te Cubrimos para que las dos cuentas no salgan a la vez.
3. **Texto en castellano y en inglés**, con hashtags, llamada a la acción y fuentes.
4. **Página de enlaces** para la bio: vender, ver casas, alquilar, escribir y llamar.
5. **Se mantiene solo**: renueva el token, no repite nunca una pieza, se salta festivos y cada mes una tarea de Claude rellena la cola.

Viene con **64 publicaciones** (34 estáticas y 30 reels, unas 11 semanas). Todo funciona con herramientas gratuitas.

```
content/posts.yaml ──► [Web y piezas]  imágenes + reels + página de enlaces ──► GitHub Pages
                                                                                     │
config/schedule.yaml ─► [Publicar]  ¿hay franja abierta? ──► Instagram descarga la pieza y la publica
```

---

## Para ponerlo en marcha

### 1. Haz público el repositorio y activa su web
1. *Settings → General → Danger Zone → Change visibility → Public.* Es necesario para que GitHub Pages sea gratis e Instagram pueda descargar las imágenes. El repositorio no contiene contraseñas ni datos de clientes.
2. *Settings → Pages → Build and deployment → Source:* **Deploy from a branch** → rama `gh-pages`, carpeta `/ (root)` → *Save*.

En unos minutos se abrirá la página de enlaces en `https://sebastiaperellocoll.github.io/islaparaiso-autopilot/`. Las imágenes y los reels ya están generados; se regeneran solos cada vez que cambia algo.

### 2. Prepara la cuenta de Instagram
1. En la app: *Configuración → Tipo de cuenta y herramientas → Cambiar a cuenta profesional → Empresa*. Tiene que ser pública.
2. Foto de perfil: `brand/avatar-instagram.png`.
3. Biografía: la de `config/brand.yaml → marca.bio_instagram`.
4. Enlace de la bio: `https://sebastiaperellocoll.github.io/islaparaiso-autopilot/`.

### 3. Conecta Instagram (igual que con Te Cubrimos)
1. En [developers.facebook.com](https://developers.facebook.com), abre la app que ya usas para Te Cubrimos (o crea otra).
2. *Roles → Evaluador de Instagram*: añade **islaparaiso.properties** y acepta la invitación desde esa cuenta (instagram.com → Configuración → Permisos de sitios web → Apps y sitios web → Invitaciones).
3. En el caso de uso de Instagram, añade la cuenta y pulsa **Generar token**.
4. En este repositorio: *Settings → Secrets and variables → Actions → New repository secret*. Nombre **`IG_ACCESS_TOKEN`**, valor: el token. Es el único secreto que hace falta.
5. *Actions →* **Comprobar cuenta de Instagram** *→ Run workflow.* Tiene que salir en verde.

> Los tokens que empiezan por `EAA` no caducan. Los que empiezan por `IG` duran 60 días y el sistema los renueva solo (se guardan cifrados en `state/ig-token.enc`).
> El sistema comprueba el nombre de la cuenta antes de publicar: si por error pegas aquí el token de Te Cubrimos, avisa y no publica nada. Si el mismo token `EAA` llega a las dos cuentas, usa solo la de `marca.instagram_usuario`.

### 4. Primera publicación
*Actions →* **Publicar en Instagram** *→ Run workflow* con *Solo simular* marcado para ver el texto. A partir de ahí publica solo a sus horas. Las dos primeras son el reel y el carrusel de presentación.

Mientras no exista `IG_ACCESS_TOKEN`, el publicador termina sin hacer nada.

---

## ⚠ Conviene revisar en `config/brand.yaml`

| Campo | Por qué |
|---|---|
| `empresa.razon_social` y `empresa.nif` | La ley (art. 10 LSSI) pide que se identifique el titular en la página de enlaces. |
| `empresa.whatsapp_e164` | Si el 670 96 94 27 tiene WhatsApp, escribe `"+34670969427"` y el botón aparece solo. |
| `empresa.registro_agentes` | Solo si os inscribís en el Registro oficial de agentes inmobiliarios de Baleares: el número saldrá solo en todas las piezas, como exige la norma a los inscritos. |

---

## Uso diario

Todo se puede hacer en la web de GitHub (lápiz ✏️ sobre el archivo → *Commit changes*). Al guardar, las piezas se regeneran solas.

**Pausar todo:** `config/schedule.yaml → pausa_total: true`.
**Días sin publicar y horarios:** `config/schedule.yaml`.
**Publicar algo ya:** *Actions → Publicar en Instagram → Run workflow* con el `id` de la pieza.
**Ver lo que ha salido:** `state/published.json`, con el enlace de cada publicación.
**Ver las piezas antes de que salgan:** `…github.io/islaparaiso-autopilot/media/<id>/01.jpg` (o `reel.mp4`).

### Añadir una publicación
Copia una de `content/posts.yaml` y cámbiale el `id` y los textos:

```yaml
- id: mi-pieza-nueva                # único, en minúsculas y con guiones
  titulo: "Nota interna"
  tema: vender                      # vender | comprar | alquilar | extranjeros | mallorca | marca
  formato: carrusel                 # imagen | carrusel | reel
  hashtags: papeles                 # opcional (ver content/hashtags.yaml)
  compartir: "Envíaselo a…"         # opcional: línea 📩 para que la reenvíen
  compartir_en: "Send it to…"       # opcional: la misma línea, junto al texto en inglés
  desde: "01-11"                    # opcional: ventana MM-DD (cada año) o AAAA-MM-DD (una vez)
  hasta: "01-16"
  borrador: true                    # opcional: se prepara, pero no se programa
  fuentes: ["Norma o informe"]      # obligatorio si das cifras
  diapositivas:
    - plantilla: portada
      titulo: "Un título con *palabra destacada*"
      dibujo: puerta
    - plantilla: cta
      titulo: "¿Hablamos?"
  texto:
    gancho: "Primera línea, hasta 125 caracteres"
    cuerpo: |
      El texto en castellano.
    en: |
      The same idea in English.
```

La llamada a la acción, el teléfono, los hashtags y la línea legal se añaden solos.

| Plantilla | Campos |
|---|---|
| `portada` | etiqueta, titulo, subtitulo, ingles |
| `dato` | etiqueta, cifra, unidad, texto, ingles, **fuente** (obligatoria) |
| `lista` | etiqueta, titulo, puntos (máx. 6), numerada (true/false), desde_n, nota, fuente |
| `mito` | mito, realidad, detalle, fuente |
| `compara` | etiqueta, titulo, izquierda {titulo, puntos}, derecha {titulo, puntos}, nota |
| `frase` | frase |
| `texto` | etiqueta, titulo, cuerpo, ingles, fuente |
| `cta` | titulo, texto, ingles, boton |

- **Fondos** (`fondo:`): `cal`, `niebla`, `suave` (claro del tema), `color` (el del tema), `pizarra`. Si no pones nada, se alternan solos.
- **Dibujos** (`dibujo:`): los de `templates/dibujos/` (casa, finca, molino, pueblo, llave, cala, almendro, papeles, puerta, ventana, mercado, plano, cartel, mapa, maleta, energia, monedas, lupa, calendario, foguero, navidad, olivo, cajas, camara, herramientas, balcon, estaciones). Con `dibujo: false` no sale ninguno. Se generan con `brand/build_dibujos.py`.
- `*así*` destaca en cursiva y color; `**así**`, en negrita. Si un texto no cabe, la letra se reduce sola; si aun así no cabe, el flujo falla y avisa.

### Reels
La portada de cada reel lleva un vídeo real (`clip: cala-agulla`) de `content/clips.yaml`; las demás diapositivas pueden llevarlo o ser gráficas. Los vídeos son de [Pexels](https://www.pexels.com/license/) (uso comercial gratuito). Para añadir uno basta con su número:

```yaml
  mi-video:
    pexels: 19039377
    pagina: https://www.pexels.com/video/...-19039377/
    descripcion: "Qué se ve, y si es Mallorca o no"
    temas: [mallorca]
```

Las reglas para elegirlos están en la cabecera de ese archivo. La más importante: **si el texto dice que algo es Mallorca, el vídeo tiene que ser de Mallorca**. En cada ejecución de *Web y piezas* queda un muestrario en `…/media/_clips/muestrario.jpg`.

**Lo mejor que se puede hacer para que funcione:** sustituir poco a poco esos vídeos por los vuestros (visitas, pueblos, el equipo). Se añaden igual, con `archivo:` en lugar de `pexels:`.

### Publicar casas en venta
La cola no incluye inmuebles concretos. Se puede añadir una pieza por casa con las mismas plantillas, siempre con sus datos reales, la letra del certificado energético y permiso de la propiedad para las fotos.

---

## Reglas de los textos

- Ningún número sin fuente. Los comprobados están en `content/datos.yaml`, con su fecha.
- No se prometen precios, plazos ni resultados, ni se inventan clientes, opiniones o años de experiencia.
- No se dice que la agencia esté en el registro oficial mientras no lo esté.
- Cada texto termina identificando a la agencia y avisando de que no es asesoramiento legal ni fiscal.
- Nada que parezca preferir o descartar a compradores o inquilinos por origen, edad, familia o religión.

---

## Cada mes

Una tarea programada de Claude mira si la cola cubre el mes siguiente. Si no, escribe piezas nuevas (estáticas y reels, en los dos idiomas), comprueba los datos, las sube, revisa cómo quedan y te manda un resumen. Nunca publica por su cuenta: la publicación la hace GitHub a sus horas.

---

## Carpetas

| Carpeta / archivo | Para qué sirve |
|---|---|
| `config/brand.yaml` | Marca, contacto, enlaces, colores de cada tema, música de los reels. |
| `config/schedule.yaml` | Días, horas, festivos y botón de pausa. |
| `content/` | Publicaciones, hashtags, vídeos y datos comprobados. |
| `templates/` | Diseño de las piezas (HTML y CSS) y dibujos. |
| `site/` | Página de enlaces. |
| `brand/` | Logotipo, foto de perfil y tipografías (licencia libre OFL). |
| `src/islaparaiso/` | El programa. |
| `state/` | Registro de lo publicado (lo actualiza el sistema). |
| `.github/workflows/` | Las automatizaciones. |

## Comandos (opcional, en un ordenador)

```bash
pip install -r requirements.txt && python -m playwright install chromium
export PYTHONPATH=src
python -m islaparaiso check                          # valida todo
python -m islaparaiso clips --todos                  # descarga los vídeos de fondo
python -m islaparaiso build                          # genera dist/ (página + piezas + reels)
python -m islaparaiso preview --days 60              # calendario y cuadrícula del perfil
python -m islaparaiso caption documentos-vender-casa # ver el texto de una pieza
python -m islaparaiso publish-due --dry-run          # simular la franja actual
python -m pytest -q                                  # pruebas
```

## Si algo falla

| Mensaje | Qué hacer |
|---|---|
| *Todavía no hay token de Instagram* | Falta el secreto `IG_ACCESS_TOKEN` (paso 3). |
| *El token de acceso ha caducado* | Genera otro y pégalo en `IG_ACCESS_TOKEN`. |
| *Instagram no podrá descargar estos archivos* | El repositorio sigue en privado o la web no está desplegada: paso 1. |
| *no hay ninguna franja abierta* | Normal: se ejecuta cada 30 minutos y solo publica en las franjas. |
| *espero para publicar a su hora* | Normal: si llega antes de tiempo, espera a la hora exacta. |
| Una pieza falla 3 veces | Se aparta sola y sigue la siguiente. El error queda en `state/published.json → failures`. |

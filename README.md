# Isla Paraíso Autopilot

La **web** y el **Instagram** de Isla Paraíso Properties, la inmobiliaria de Inca, en un solo sitio.

**La web**: [www.islaparaisoproperties.com](https://www.islaparaisoproperties.com)

- En castellano, inglés, alemán y catalán: 16 páginas, 11 zonas de Baleares, casas y noticias.
- Calculadora del impuesto de compra, precios de 47 municipios y formulario que abre WhatsApp con el mensaje escrito.
- Noticias que se publican solas el día que pone en su fecha. Una tarea semanal de Claude escribe las nuevas.
- Sin cookies, sin servidor y sin cuota mensual.

**Instagram** ([@islaparaiso.properties](https://www.instagram.com/islaparaiso.properties/))

1. **Diseña las piezas** (imágenes, carruseles y reels con vídeo real) a partir de los textos de `content/posts.yaml`.
2. **Publica** seis veces por semana, alternando: imagen o carrusel lunes, miércoles y viernes a las 14:00; reel martes y jueves a las 20:00 y sábados a las 11:30. Va media hora desplazado respecto a Te Cubrimos para que las dos cuentas no salgan a la vez.
3. **Texto en castellano y en inglés**, con hashtags, llamada a la acción y fuentes.
4. **Página de enlaces** para la bio: vender, ver casas, alquilar, escribir y llamar.
5. **Se mantiene solo**: renueva el token, no repite nunca una pieza, se salta festivos y cada mes una tarea de Claude rellena la cola.

```
content/web, articulos, propiedades ─┐
                                     ├─► [Web y piezas] ──► GitHub Pages ──► la web
content/posts.yaml ──────────────────┘                           │
config/schedule.yaml ─► [Publicar]  ¿hay franja abierta? ──► Instagram descarga la pieza y la publica
```

---

## Para ponerlo en marcha

### 1. Haz público el repositorio y activa su web
1. *Settings → General → Danger Zone → Change visibility → Public.* Es necesario para que GitHub Pages sea gratis e Instagram pueda descargar las imágenes. El repositorio no contiene contraseñas ni datos de clientes.
2. *Settings → Pages → Build and deployment → Source:* **Deploy from a branch** → rama `gh-pages`, carpeta `/ (root)` → *Save*.

GitHub lee el dominio del archivo `CNAME`, que el sistema crea solo a partir de `publicacion.url_base` (`config/brand.yaml`).

### El dominio (DNS en IONOS)
**Hecho el 16 de diciembre de 2026.** En IONOS → *Menú → Dominios y SSL → islaparaisoproperties.com → (⋮) → DNS* tiene que haber esto:

| Tipo | Nombre de host | Apunta a | Para qué |
|---|---|---|---|
| CNAME | `www` | `sebastiaperellocoll.github.io` | la web |
| A | `@` | `185.199.108.153` | la dirección sin www, que lleva a la de www |
| MX, TXT y los demás CNAME | | los de IONOS | el correo: **no los toquéis** |

- Al añadir un registro A, IONOS propone crear otro igual para `www`. Hay que quitarlo (*No añadir un registro DNS para www*).
- Si algún día hace falta, GitHub tiene otras tres direcciones de reserva para `@`: `185.199.109.153`, `185.199.110.153` y `185.199.111.153`.
- En GitHub → *Settings → Pages* tiene que estar marcado **Enforce HTTPS** (se puede marcar cuando GitHub ha emitido el certificado).
- Si la web avisa de que «no es segura» y ha pasado más de una hora desde un cambio de DNS: en *Settings → Pages*, **Remove** junto al dominio, escribid otra vez `www.islaparaisoproperties.com` y **Save**. Así GitHub vuelve a pedir el certificado.
- **No canceléis el contrato de IONOS** sin comprobar que el dominio quede aparte: puede ir incluido en él.

**Para volver a la web de antes:** borrad los dos registros de la web y, en *Ajustar destino*, conectad otra vez el dominio a la página de MyWebsite. Sus valores eran: `www` A `212.227.172.250` y AAAA `2001:8d8:105:1:0:1:0:4`; `@` A `217.160.0.83` y AAAA `2001:8d8:100f:f000::200`.

Las direcciones de la web de antes (`/propiedades-venta/`, `/contacto/`, `/noticias/`, `/aviso-legal/`…) son las mismas en la nueva, así que no se pierde lo que Google ya conocía.

**Google:** la web se verifica en [Search Console](https://search.google.com/search-console) con el archivo que pone en `publicacion.google_verificacion` (`config/brand.yaml`). Sale solo en la raíz de la web; si se borra, se pierde la verificación. El mapa que hay que enviarle es `https://www.islaparaisoproperties.com/sitemap.xml`.

**Vista previa sin dominio:** si algún día hace falta, con `url_base: "https://sebastiaperellocoll.github.io/islaparaiso-autopilot"` la web se ve en esa dirección y lleva «noindex» para que Google no la enseñe.

### 2. Prepara la cuenta de Instagram
1. En la app: *Configuración → Tipo de cuenta y herramientas → Cambiar a cuenta profesional → Empresa*. Tiene que ser pública.
2. Foto de perfil: `brand/avatar-instagram.png`.
3. Biografía: la de `config/brand.yaml → marca.bio_instagram`.
4. Enlace de la bio: `https://www.islaparaisoproperties.com/enlaces/`.

### 3. Instagram
**Conectado el 16 de diciembre de 2026** con la app de Meta **ISLAPARAISOPROPERTIES**, del portfolio «Isla Paraiso Properties». Si algún día hay que volver a conectarlo:
1. En [developers.facebook.com/apps](https://developers.facebook.com/apps), abre **ISLAPARAISOPROPERTIES**.
2. En *Roles de la app → Roles*, **islaparaiso.properties** tiene que estar como *Evaluador de Instagram* y sin la marca «Pendiente». Si está pendiente, acepta la invitación desde esa cuenta (instagram.com → Configuración → Permisos de sitios web → Apps y sitios web → Invitaciones).
3. *Casos de uso → Personalizar → API setup with Unified login → 2. Generar tokens de acceso*: en la fila de la cuenta, pulsa **Generar token** y cópialo.
4. En este repositorio: *Settings → Secrets and variables → Actions → New repository secret*. Nombre **`IG_ACCESS_TOKEN`**, valor: el token. Es el único secreto que hace falta.
5. *Actions →* **Comprobar cuenta de Instagram** *→ Run workflow.* Tiene que salir en verde.

> El token de ahora es de usuario del sistema y no caduca: tratadlo como una contraseña. Si alguien lo ve, revocadlo en Meta y generad otro.
> Los tokens que empiezan por `EAA` no caducan. Los que empiezan por `IG` duran 60 días y el sistema los renueva solo (se guardan cifrados en `state/ig-token.enc`).
> El sistema comprueba el nombre de la cuenta antes de publicar: si por error pegas aquí el token de Te Cubrimos, avisa y no publica nada. Si el mismo token `EAA` llega a las dos cuentas, usa solo la de `marca.instagram_usuario`.

### 4. Primera publicación
*Actions →* **Publicar en Instagram** *→ Run workflow* con *Solo simular* marcado para ver el texto. A partir de ahí publica solo a sus horas. Las dos primeras son el reel y el carrusel de presentación.

Mientras no exista `IG_ACCESS_TOKEN`, el publicador termina sin hacer nada.

---

## ⚠ Conviene revisar en `config/brand.yaml`

| Campo | Por qué |
|---|---|
| `empresa.perfiles` | Ficha de Google, Facebook, idealista… Ayudan a Google a relacionar la web con la agencia. |
| `empresa.registro_agentes` | Solo si os inscribís en el Registro oficial de agentes inmobiliarios de Baleares: el número saldrá solo en todas las piezas, como exige la norma a los inscritos. |

---

## La web, día a día

Todo se puede hacer en la web de GitHub (lápiz ✏️ sobre el archivo → *Commit changes*). Al guardar, la web se regenera sola en unos minutos. Si algo está mal escrito, el flujo falla, avisa de qué es y la web anterior sigue en pie.

**Añadir una casa.** Copiad `content/propiedades/galilea.yaml` con otro nombre y cambiad los datos. Las fotos van en `site/fotos/casas/`, en JPG horizontal (1200 × 800). Sale sola en *Casas en venta* o *en alquiler*, en su zona, en la portada y en los cuatro idiomas, con el impuesto de compra calculado. Los datos que se dejan vacíos no aparecen. La letra del certificado energético es obligatoria en los anuncios.

**Retirar una casa.** `borrador: true` en su archivo, o borradlo.

**Añadir una noticia.** Un archivo en `content/articulos/<es|en|de|ca>/` llamado `AAAA-MM-DD-direccion.md`. Si la fecha es futura, espera a ese día. El formato está explicado al principio de `src/islaparaiso/articulos.py`.

**Cambiar un texto.** `content/web/paginas/` (una página por archivo, con sus cuatro idiomas), `content/web/zonas/` (una zona por archivo) y `content/web/textos.yaml` (menús, botones y formulario).

| Archivo | Qué tiene |
|---|---|
| `content/web/precios.yaml` | Precio por municipio. Lo usan la portada, las zonas, la tabla y los textos con `{precio:Inca}`. |
| `content/web/impuestos.yaml` | Tramos del impuesto de compra: los usan la calculadora y las fichas de las casas. |
| `content/seo/plan.md` | Qué página trabaja cada búsqueda, temas pendientes y reglas para las noticias. |
| `site/web/` | Plantillas, estilos y el poco JavaScript que hay. |

**Enlaces dentro de los textos:** `[vender](pag:vender)`, `[Inca](zona:inca)`, `[otra noticia](art:grupo)`, `[la casa](casa:galilea)`. Se traducen solos a la dirección de cada idioma y, si la página no existe, el programa avisa.

Cada lunes, una tarea programada de Claude mira qué ha pasado con la vivienda en España y Baleares, escribe las noticias de la semana, actualiza los precios cuando sale el informe del mes y te manda un resumen.

---

## Instagram, día a día

**Pausar todo:** `config/schedule.yaml → pausa_total: true`.
**Días sin publicar y horarios:** `config/schedule.yaml`.
**Publicar algo ya:** *Actions → Publicar en Instagram → Run workflow* con el `id` de la pieza.
**Ver lo que ha salido:** `state/published.json`, con el enlace de cada publicación.
**Ver las piezas antes de que salgan:** `https://www.islaparaisoproperties.com/media/<id>/01.jpg` (o `reel.mp4`).

### Medir y mejorar

- **Cada noche** el flujo «Medir Instagram» guarda cómo va cada publicación (alcance, visualizaciones,
  guardados, compartidos), los seguidores y, una vez por semana, los de las cuentas de referencia del
  sector. Todo va cifrado en `state/analitica.enc` (la lista de cuentas, en `config/referencias.enc`):
  el repositorio es público y esos números no.
- **Cada domingo** una revisión automática lee esos números, apunta lo aprendido en
  `content/instagram/aprendizajes.md` y mejora las publicaciones de la semana siguiente.
- Para que Instagram dé las estadísticas, el token necesita el permiso **instagram_manage_insights**:
  1. developers.facebook.com → app **ISLAPARAISOPROPERTIES** → Casos de uso → Personalizar (el de Instagram).
  2. En «Permisos y funciones», **Añadir** en `instagram_manage_insights` (y en `pages_read_engagement`, si sale).
  3. API setup with Unified login → 2. Generar tokens de acceso → **Generar token**.
  4. GitHub → Settings → Secrets and variables → Actions → `IG_ACCESS_TOKEN` → Update, y pegar el token nuevo.
  Con el token nuevo, el historial cifrado empieza de cero y la revisión del domingo vuelve a cifrar la
  lista de cuentas de referencia.
- Para ver los datos en un ordenador con acceso al repositorio:
  `PYTHONPATH=src python -m islaparaiso analitica-descargar` y después `… analitica-informe`.
  Se guardan en `/tmp`, nunca dentro del repositorio.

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
  el_dia: "2027-01-06"              # opcional, en lugar de desde/hasta: sale ese día exacto (ver abajo)
  hora: "12:00"                     # opcional, con el_dia: si no, la hora_fiestas de schedule.yaml (10:30)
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

### Días señalados (Reyes, San Valentín, Día de la Madre, fiestas de Inca…)
- Una pieza con `el_dia` sale **ese día exacto**, a su `hora` o a la `hora_fiestas` de
  `config/schedule.yaml`, aunque caiga en domingo o en un día de `pausas`. Ese día no sale nada más:
  la cola normal sigue al día siguiente.
- Como mucho una por día. La hora, entre comillas, de 09:00 a 21:00 y sin coincidir con Te Cubrimos
  (11:00, 13:30, 20:30).
- El calendario de fiestas, con cómo se calcula cada fecha y qué pieza hay para cada una, está en
  `content/instagram/fiestas.md`. La tarea mensual escribe las del año siguiente con tiempo.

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

## Seguridad

- **Qué se ve.** El repositorio es público: cualquiera puede leer el código y los textos, pero solo la cuenta `sebastiaperellocoll` puede cambiarlos. No hay contraseñas, claves ni datos de clientes, y no debe haberlos nunca.
- **Los secretos** (el token de Instagram) van en *Settings → Secrets*: GitHub los guarda cifrados y no se pueden leer, ni siquiera desde aquí. El token renovado se guarda cifrado con una clave que sale de ese secreto.
- **La web** son páginas fijas: no tiene panel de entrada, base de datos ni formulario que guarde datos, así que no hay nada que asaltar. Cada página lleva una política que impide al navegador ejecutar código que no sea el suyo.
- **Las propuestas de desconocidos** (pull requests) no ejecutan nada ni cambian la web si no las aceptáis.
- **La llave de todo es vuestra cuenta de GitHub** (y la de IONOS, por el dominio): verificación en dos pasos en las dos.

---

## Reglas de los textos

- Ningún número sin fuente. Los comprobados están en `content/datos.yaml`, con su fecha.
- No se prometen precios, plazos ni resultados, ni se inventan clientes, opiniones o años de experiencia.
- No se dice que la agencia esté en el registro oficial mientras no lo esté.
- Cada texto termina identificando a la agencia y avisando de que no es asesoramiento legal ni fiscal.
- Nada que parezca preferir o descartar a compradores o inquilinos por origen, edad, familia o religión.

---

## Cada mes

Una tarea programada de Claude mira si la cola de Instagram cubre el mes siguiente. Si no, escribe piezas nuevas (estáticas y reels, en los dos idiomas), comprueba los datos, las sube, revisa cómo quedan y te manda un resumen. Nunca publica por su cuenta: la publicación la hace GitHub a sus horas.

---

## Carpetas

| Carpeta / archivo | Para qué sirve |
|---|---|
| `config/brand.yaml` | Marca, contacto, enlaces, colores de cada tema, música de los reels. |
| `config/schedule.yaml` | Días, horas, festivos y botón de pausa. |
| `content/web`, `content/propiedades`, `content/articulos` | Textos de la web, casas y noticias. |
| `content/posts.yaml`, `clips.yaml`, `hashtags.yaml`, `datos.yaml` | Publicaciones de Instagram, vídeos, hashtags y datos comprobados. |
| `templates/` | Diseño de las piezas de Instagram y dibujos (la web usa los mismos). |
| `site/` | Plantillas, letras y fotos de la web, y página de enlaces. |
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
python -m islaparaiso build --site-only --sin-og     # solo la web, en un par de segundos (carpeta dist/)
python -m islaparaiso build                          # genera dist/ entero (web + piezas + reels)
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

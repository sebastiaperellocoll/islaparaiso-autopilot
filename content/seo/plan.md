# Plan para que Google encuentre islaparaisoproperties.com

Lo leen las personas y la tarea semanal que escribe las noticias. El objetivo son dos cosas: que **propietarios** de las islas pidan valoración y que **compradores** (de aquí y de fuera) escriban.

## 1. Qué página trabaja cada búsqueda

Cada búsqueda importante tiene **una sola página**. Un artículo nuevo no compite con ella: la enlaza.

| Clave | Castellano | Inglés | Alemán | Catalán |
|---|---|---|---|---|
| `inicio` | inmobiliaria Inca, inmobiliaria Mallorca | estate agents Inca Mallorca | Immobilienmakler Inca Mallorca | immobiliària Inca |
| `vender` | vender casa Mallorca, vender piso Palma | sell property Mallorca | Immobilie Mallorca verkaufen | vendre casa Mallorca |
| `valoracion` | cuánto vale mi casa, valoración vivienda Mallorca | property valuation Mallorca | Immobilienbewertung Mallorca | quant val ca meva |
| `comprar` | comprar casa Mallorca | buy house Mallorca | Haus kaufen Mallorca | comprar casa Mallorca |
| `extranjeros` | comprar casa Mallorca siendo extranjero, NIE | buying property in Mallorca as a foreigner | als Deutscher auf Mallorca kaufen | comprar des de fora |
| `alquilar` | alquilar mi piso Mallorca, garantías alquiler | let property Mallorca long term | langfristig vermieten Mallorca | llogar casa Mallorca |
| `calculadora` | calculadora ITP Baleares, impuesto compra vivienda Baleares | Mallorca property tax calculator | Grunderwerbsteuer Mallorca Rechner | calculadora ITP Balears |
| `precios` | precio vivienda Mallorca, precio metro cuadrado Palma | property prices Mallorca | Immobilienpreise Mallorca | preu habitatge Mallorca |
| `venta` | casas en venta Mallorca | property for sale Mallorca | Immobilien Mallorca kaufen | cases en venda Mallorca |
| `alquiler` | alquiler larga duración Mallorca | long term rentals Mallorca | Langzeitmiete Mallorca | lloguer Mallorca |
| `zona:…` | casas en + pueblo, vender casa en + pueblo | property in + pueblo | Immobilien + Ort | cases a + poble |

## 2. Temas pendientes, por prioridad

Antes de escribir, mira en `content/articulos/` que no exista ya. Cada dato se comprueba en una fuente abierta ese mismo día. **Si una noticia de la semana es importante, va antes que esta lista.**

| Prioridad | Búsqueda | Categoría | Idiomas | Ojo al escribir |
|---|---|---|---|---|
| Alta | valor de referencia del Catastro, cómo consultarlo | fiscalidad | es, en, de | En enero salen los valores del año. Fuente: Sede del Catastro |
| Alta | documentos para vender una casa en Mallorca | vender | es, de, en | Cédula, certificado energético, nota simple. Qué tarda cada uno, con fuente |
| Alta | cédula de habitabilidad Mallorca | normativa | es, en, de | Consell de Mallorca: quién la pide, cuánto dura, qué pasa si no hay |
| Alta | vender una casa heredada en Mallorca | vender | es, ca, de | Plazos, plusvalía de la herencia, varios herederos |
| Alta | gastos de comprar casa en Mallorca | comprar | en, de | Ejemplo completo con números. Enlazar a la calculadora |
| Alta | NIE para comprar casa en España | extranjeros | en, de | Formulario y tasas vigentes. Fuente: Policía Nacional o consulado |
| Alta | alquiler de temporada Mallorca requisitos | alquilar | es, de, en | Con las reglas del RDL 29/2026, si sigue vigente |
| Media | legalizar construcción en suelo rústico Mallorca | normativa | es, de | Comprobar si el procedimiento extraordinario sigue abierto y en qué municipios |
| Media | impuesto de no residentes modelo 210 vivienda | fiscalidad | en, de | Plazos y tipos de la Agencia Tributaria |
| Media | vivir en Inca, vivir en Sóller, vivir en Alcúdia… | mallorca | es, en, de | Uno por pueblo, con datos: precio, transporte, colegios. Sin tópicos |
| Media | comprar casa de pueblo en Mallorca: qué revisar | comprar | es, en, de | Humedades, cubierta, licencias |
| Media | arras penitenciales modelo y riesgos | comprar | es | Código Civil, art. 1454 |
| Media | vender piso con inquilino | vender | es | LAU: tanteo y retracto |
| Media | certificado energético: la letra y el precio | vender | es, en | Real Decreto 390/2021 |
| Baja | hipoteca para no residentes en España | extranjeros | en, de | Porcentajes con fuente bancaria |
| Baja | impuesto sobre el patrimonio Baleares no residentes | fiscalidad | de, en | Mínimo exento vigente, en el BOE o BOIB |

## 3. Calendario de datos

| Cuándo | Qué sale | Qué se hace |
|---|---|---|
| Primeros días del mes | Informe de idealista del mes anterior | Actualizar `content/web/precios.yaml` (venta y alquiler) y su `fecha` |
| Primeros días del mes | Euríbor del mes anterior | Noticia si cambia de forma clara |
| Marzo, junio, septiembre y diciembre | INE, Índice de Precios de Vivienda | Noticia en los cuatro idiomas |
| Febrero, mayo, agosto y noviembre | Estadística de los registradores | Noticia; actualizar el precio de venta en la página `precios` |
| Enero | Valores de referencia del Catastro; cambios fiscales del año | Revisar `content/web/impuestos.yaml` en el BOE |
| Abril a junio | Campaña de la renta | Vender y reinvertir, mayores de 65, alquileres |
| Todo el año | BOE y BOIB | Cambios en vivienda, alquiler, ITP y suelo rústico |

## 4. Cifras con fecha de caducidad

Estas páginas llevan datos que hay que revisar cuando cambien:

- `content/web/precios.yaml`: lo usan la portada, `precios`, las zonas y todos los textos con `{precio:Inca}` o `{alquiler:baleares}`. Se cambia en un solo sitio.
- `content/web/impuestos.yaml`: calculadora y fichas de casas. Los textos de `calculadora`, `comprar` y `extranjeros` explican los mismos tramos.
- `calculadora` (es, ca) y la noticia `rebaja-itp-jovenes`: dicen que la rebaja para menores de 36 años **no está en vigor**. En cuanto salga en el BOIB, cambiar las dos y la calculadora.
- `alquilar` y `alquiler`: reglas del Real Decreto-ley 29/2026. Si se deroga o lo anula el Constitucional, cambiarlas ese mismo día.
- Frases con «el más caro» o «el más barato»: `precios` (preguntas), `zona:inca` (alquiler), `zona:pla`, `zona:tramuntana` y `zona:formentera`. Comprobarlas cada vez que cambie `precios.yaml`.
- `precios` (4.502 €/m²) y `extranjeros` en alemán (39,1 %): datos de los registradores del 3.er trimestre de 2026.

## 5. Reglas para cada artículo

- **Una búsqueda por artículo**, en el título, en el primer párrafo y en la dirección.
- **La respuesta, en los dos primeros párrafos.** Después, los detalles.
- **Distinguir lo vigente de lo anunciado.** Es lo que más falla en otras webs y lo que más confianza da.
- **Cada dato, con una fuente abierta ese día**, mejor oficial. Nada de copiar frases.
- **Decir qué significa** para quien vende, compra o alquila en las islas. Un dato sin consecuencia no es una noticia.
- **Enlazar** a la página de la tabla 1 que toque y a uno o dos artículos anteriores.
- **Idiomas:** en castellano siempre. En inglés y alemán, lo que interesa a quien vive fuera (compra, venta, impuestos, mercado). En catalán, lo que interesa a la gente de aquí. No se traduce palabra por palabra.
- **Nada inventado:** ni clientes, ni casos reales, ni años de experiencia, ni casas. No se prometen precios ni plazos. No se dice que la agencia esté en el registro oficial.
- **Nada que prefiera o descarte** a nadie por origen, edad, familia o religión. Los precios y las zonas se explican sin hablar de «tipo de gente».

## 6. Lo que no se hace

- Páginas casi iguales cambiando solo el nombre del pueblo.
- Artículos para llenar: si una semana no hay nada que contar, sale uno de la lista del apartado 2.
- Comprar enlaces o reseñas.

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
| Alta | modelo 303 del alquiler turístico: cómo se rellena el primero | fiscalidad | es, en, de | Antes del 1-2-2027, que acaba el plazo. Plazo, modelo 390 y opción anual ya están en `iva-anual-2027`: aquí, el paso a paso (preguntas frecuentes de la Agencia Tributaria, casilla 80). Enlazar a `iva-alquiler-turistico` |
| Alta | comprar casa con poco ahorro: garantía hipoteca del IBAVI | comprar | es, ca | Avala hasta el 20 % del precio. Requisitos en caib.es. Enlazar a `ayudas-primera-casa-baleares` |
| Alta | documentos para vender una casa en Mallorca | vender | es, de, en | Cédula, certificado energético, nota simple. Qué tarda cada uno, con fuente |
| Alta | cédula de habitabilidad Mallorca | normativa | es, en, de | Consell de Mallorca: quién la pide, cuánto dura, qué pasa si no hay |
| Alta | vender una casa heredada en Mallorca | vender | es, ca, de | Plazos, plusvalía de la herencia, varios herederos |
| Alta | gastos de comprar casa en Mallorca | comprar | en, de | Ejemplo completo con números. Enlazar a la calculadora |
| Alta | NIE para comprar casa en España | extranjeros | en, de | Formulario y tasas vigentes. Fuente: Policía Nacional o consulado |
| Alta | alquiler de temporada Mallorca requisitos | alquilar | es, de, en | Con las reglas del RDL 29/2026, si sigue vigente |
| Media | legalizar construcción en suelo rústico Mallorca | normativa | es, de | Comprobar si el procedimiento extraordinario sigue abierto y en qué municipios |
| Media | ayuda del Estado de 15.000 € para comprar en pueblos: cómo pedirla | comprar | es, ca | Cuando el Govern publique la convocatoria en el BOIB (no se espera en 2026). Enlazar a `ayuda-15000-pueblos` |
| Media | ayudas al alquiler en Baleares 2027, quién puede pedirlas | alquilar | es, ca | Cuando el Govern abra la convocatoria. El alquiler máximo podrá subir de 900 a 1.200 € al mes (Menorca.info, 15-12-2026) |
| Media | declarar en España el alquiler de una casa en Mallorca (modelo 210) | fiscalidad | en, de | Los alquileres de 2026 se declaran del 1 al 20 de abril de 2027, con el modelo nuevo |
| Media | segunda vivienda de no residentes con la escala de imputación de 2027 | extranjeros | en, de | Cuando Hacienda explique cómo se suman las casas en el modelo 210. La escala está en `imputacion-rentas-2027` |
| Media | recargo del IBI a las viviendas vacías desde 2027 | fiscalidad | es, ca | Solo si el ayuntamiento lo aprueba en su ordenanza (RDL 29/2026). Mirar Palma, Inca y el Raiguer antes de escribir |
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
| Mediados de mes | INE, compraventas de vivienda (dos meses antes) | Noticia si cambia la tendencia en Baleares |
| Enero a marzo de 2027 | Investidura (prevista la semana del 11 de enero) y posibles cambios en la Ley de Vivienda y en el RDL 29/2026 | Si salen en el BOE: `alquilar`, `alquiler`, `decreto-vivienda-alquiler`, `reduccion-irpf-alquiler`, `imputacion-rentas-2027` y `plusvalia-coeficientes-2026` |
| Hasta el 1 de febrero de 2027 | Modelo 303 del cuarto trimestre de 2026, el primero del alquiler turístico | Ya contado en `iva-anual-2027` e `iva-alquiler-turistico` |
| Marzo de 2027 | Plazo para elegir la declaración anual del IVA de 2027 (modelo 036) | Después de marzo, quitar «para 2027 se pide en marzo» de `iva-anual-2027` |
| Enero | Valores de referencia del Catastro; cambios fiscales del año | Revisar `content/web/impuestos.yaml` en el BOE |
| Principios de 2027 | El Govern dice que aprobará por decreto ley la rebaja del ITP para menores de 36 (presupuestos prorrogados) | Si sale en el BOIB: lo del apartado 4 sobre `rebaja-itp-jovenes`, y noticia nueva |
| Mediados de enero | INE, compraventas de noviembre | Ver si sigue la caída de octubre (−30,3 % en Baleares, `compraventas-octubre-2026`) |
| 1 de abril | Se abre el plazo del modelo 210 por las casas sin alquilar de 2026 | Actualizar `modelo-210-no-residentes` |
| Abril a junio | Campaña de la renta | Vender y reinvertir, mayores de 65, alquileres |
| Todo el año | BOE y BOIB | Cambios en vivienda, alquiler, ITP y suelo rústico |

## 4. Cifras con fecha de caducidad

Estas páginas llevan datos que hay que revisar cuando cambien:

- `content/web/precios.yaml`: lo usan la portada, `precios`, las zonas y todos los textos con `{precio:Inca}` o `{alquiler:baleares}`. Se cambia en un solo sitio.
- `content/web/impuestos.yaml`: calculadora y fichas de casas. Los textos de `calculadora`, `comprar` y `extranjeros` explican los mismos tramos.
- `calculadora` (es, ca) y la noticia `rebaja-itp-jovenes`: dicen que la rebaja para menores de 36 años **no está en vigor**. En cuanto salga en el BOIB, cambiar las dos y la calculadora.
- `alquilar` y `alquiler`: reglas del Real Decreto-ley 29/2026. Si se deroga o lo anula el Constitucional, cambiarlas ese mismo día.
- Artículo `modelo-210-no-residentes` (es, en, de): el plazo que anuncia acaba el 31-12-2026. En enero, cambiar el título y el principio: el siguiente va del 1 de abril al 31 de diciembre de 2027.
- Artículo `ayuda-15000-pueblos` (es, ca): dice que la ayuda del Estado de 15.000 € no tiene convocatoria y que la rebaja del ITP para jóvenes no está en vigor. Cambiarlo en cuanto salga cualquiera de las dos en el BOIB.
- Artículo `valor-referencia-2027` (es, en, de): dice que los valores de 2027 se consultan desde el 1 de enero. En diciembre de 2027, uno nuevo para los de 2028.
- Artículo `ayudas-primera-casa-baleares` (es, ca): dice que la ayuda de 10.000 € del Govern sigue abierta y que la del Plan Estatal (hasta 15.000 €) no tiene plazo. Mirar caib.es y el BOIB: cambiarlo cuando se agote el dinero o salga la convocatoria. También dice que la exención del ITP para menores de 36 años no está en vigor.
- Artículo `iva-alquiler-turistico` (cuatro idiomas): ya cuenta que el Congreso convalidó el decreto 43/2026 el 22-12-2026 (declaración anual del IVA) y que el primer 303 va hasta el 1-2-2027. Revisar los cuatro idiomas si cambia el Real Decreto-ley 29/2026. En inglés y alemán remite al plazo del modelo 210 del 31-12-2026: cambiarlo en enero, con `modelo-210-no-residentes`.
- Artículo `iva-anual-2027` (cuatro idiomas): dice que para 2027 la opción se pide en marzo y que el 303 del cuarto trimestre de 2026 va hasta el 1 de febrero. Pasado marzo de 2027, quitarlo.
- Artículos `reduccion-irpf-alquiler` (es, ca) e `imputacion-rentas-2027` (es, ca): cifras del RDL 29/2026. Si las Cortes nuevas lo cambian, corregirlos ese día. `imputacion-rentas-2027` dice que Hacienda no ha explicado cómo se aplica la escala nueva a los no residentes: cambiarlo cuando lo haga.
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

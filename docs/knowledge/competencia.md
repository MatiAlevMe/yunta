# Competencia y sustitutos

> Consulta de sitios el 2026-12-05 y evaluación de competencia aportada por el equipo en la misma
> fecha. Las funciones son las **declaradas por cada producto**; no se auditó su funcionamiento,
> cobertura, precios, seguridad ni resultados. Los sustitutos incluyen procesos manuales, porque muchas
> veces compiten mejor que un software nuevo. La sección de hallazgos de selección se incorporó después
> de contrastar el blueprint de coordinación con las páginas oficiales.

## Mapa por candidato

| Candidato | Competidores / sustitutos | Diferenciación necesaria |
|---|---|---|
| Recuperación agrícola | INDAP/municipio, FAS presencial, formularios, apps de emergencia, FireGuard | De daño disperso a expediente preparado, entregado y con estado |
| Empleo estacional | BNE/Empleo Agro, AgroJob, MiEst, TempChile, Ganaz, Seso, Agrik, Yadag, SWARM, OMIL, WhatsApp | Coordinación operacional verificable, no otro portal ni otra app con match |
| Prevención de incendios | CONAF/municipio, FireGuard, AiDash, Grid Vision | Orden de mitigación cerrada con evidencia, no mapa o alerta |
| Mantención | MaintainX, Fracttal, Plantix, catálogos, teléfono | Activo acotado + manual offline + repuesto/orden |
| Comercialización | PortalAgro, Mundo Rural, cooperativas, WhatsApp | Lote colectivo por voz + despacho real |
| Abastecimiento | WhatsApp, PortalAgro, marketplaces, catálogos | Requerimiento normalizado + confirmación de proveedor |

## Detalle

### Empleo agrícola

| Producto | Qué declara | Implicación para Yunta |
|---|---|---|
| [BNE — Portal Empleo Agro](https://www.bne.cl/feria-laboral/portalagro) | Canal público gratuito para publicar y buscar empleo del campo | No inventar una integración; la página consultada no mostraba ofertas |
| [AgroJob](https://www.agrojob.cl/) | Beta Android anunciada el 2026-03-28: perfil con correo, ofertas por región, match y postulación; además declara mapa, CV, práctica de entrevista por voz y clima | La app y el perfil escrito no resuelven por sí solos la reserva de cupos, el aviso de “no viajes” ni la recuperación operativa; verificar funciones vigentes antes del pitch |
| [MiEst](https://miest.cl/) | Software chileno para EST y contratistas: reclutamiento, contratos, cumplimiento y un portal de empleo compartible por WhatsApp o QR | Competidor directo de alta amenaza según la evaluación aportada. Ofrecer WhatsApp y recibir postulaciones no diferencia; hay que demostrar coordinación de cupos, transporte, reemplazos y trazabilidad |
| [TempChile](https://trabajoestacional.com/) | MVP de matching, contrato digital y pagos seguros | Declara una visión amplia; su diferenciación real no está auditada |
| [Ganaz](https://www.ganaz.com/) | Reclutamiento, onboarding, SMS bidireccional traducido, alertas de ausencia, tarjetas de pago y exportaciones | Referencia internacional; confirma que mensajería sin app, reconvocatoria y avisos no son un diferenciador por sí solos |
| [Seso](https://www.sesolabor.com/) | H-2A, onboarding, nómina y firma por SMS/WhatsApp | Fuerte en back office; mercado y regulación distintos a Chile |
| [Crew Check](https://crewcheck.io/industries/agriculture) | Comunicación y *check-ins* por SMS sin aplicación para cuadrillas agrícolas | Sustituto directo en el canal y las confirmaciones; su página no declara asignación multifaena ni control transaccional de cupos |
| Agrik | Matching, trabajadores verificados, programación, transporte, alojamiento, traducción y documentación de cumplimiento | Referente internacional de similitud conceptual muy alta; su sitio se presenta en lanzamiento o lista de espera y el estado real de operación no está verificado |
| Yadag | Plataforma integral de contratación, matching, gestión de trabajadores agrícolas y cumplimiento laboral | Similitud conceptual alta; el país no está indicado en la evaluación aportada y no se auditó su operación |
| SWARM Engineering | Optimización de planificación laboral agrícola, contratación, transporte y escenarios *What-If* bajo restricciones operacionales | Similitud algorítmica alta; no se auditó su operación ni una implementación chilena. No se encontró precio público |

**Sustituto principal:** el boca a boca y los grupos de WhatsApp locales. Una solución debe ser más
confiable que el contacto de confianza, no solo más moderna.

**Evaluación de amenaza aportada el 2026-12-05:** AgroJob, media-alta; MiEst, alta; Agrik, similitud
conceptual muy alta; Yadag, similitud conceptual alta; SWARM, similitud algorítmica alta. Es una
clasificación cualitativa del equipo, no una medición objetiva, una auditoría ni un ranking para el
pitch. La existencia de MiEst con WhatsApp obliga a no afirmar que ningún competidor chileno usa ese
canal.

**AgroJob, beta Android:** la publicación del 2026-03-28 declara registro con correo, perfil,
ofertas por región, match y postulación directa desde la app. Es una declaración de producto, no una
auditoría de funciones ni de cobertura. No se encontró en esa publicación un flujo de reserva de
cupos, aviso de no viaje o recuperación de vacantes; no se afirma que no exista fuera de ella.
Fuente: [AgroJob — beta Android](https://www.agrojob.cl/blog/agrojob-ya-esta-en-android-descarga-la-beta-y-conectate-con-el-campo).

### Hallazgos de la selección

La revisión del blueprint de coordinación obligó a corregir cuatro afirmaciones:

| Riesgo de posicionamiento | Evidencia disponible | Corrección |
|---|---|---|
| “WhatsApp es la ventaja” | MiEst ya declara portal compartible por WhatsApp y QR; Ganaz y Crew Check declaran SMS o mensajería sin app | El canal es una decisión de adopción, no el *moat* |
| “La reconvocatoria y el reemplazo son nuevos” | Ganaz declara avisos de ausencia; Crew Check, confirmaciones por SMS; SWARM, planificación de personal y transporte | El diferencial debe ser el estado multifaena consistente y su demostración, no la función aislada |
| “El *What-If* es propio” | [SWARM](https://swarm.engineering/workforce-optimization) documenta escenarios *What-If* para personal y transporte en Sudamérica | Conservar como inspiración y posible P1, no como novedad |
| “SWARM cuesta cientos de miles de dólares” | No se encontró precio público; solo financiamiento y casos empresariales | No usar la cifra sin fuente |

Otras correcciones:

- **Agrik:** su sitio revisado se presenta en lanzamiento o lista de espera; las funciones son
  declaraciones, no una operación madura auditada.
- **Exportaciones:** no se verificaron formatos públicos que permitan afirmar compatibilidad con Mi DT,
  MiEst, Agrak o Agroprime. Un CSV genérico no es una nómina.
- **Croma:** puede citar evidencia disponible; no certifica identidad, solvencia ni cumplimiento. La
  prevalidación documental queda fuera del MVP.

Fuentes principales de esta revisión: [MiEst](https://miest.cl/), [AgroJob](https://www.agrojob.cl/),
[Ganaz](https://www.ganaz.com/), [Crew Check](https://crewcheck.io/industries/agriculture),
[Agrik](https://fieldforcex.io/) y [SWARM](https://swarm.engineering/workforce-optimization). Son
páginas de producto consultadas el 2026-12-05, no auditorías independientes.

### Recuperación y emergencias agrícolas

| Producto / proceso | Qué ofrece | Límite frente a Yunta |
|---|---|---|
| FAS y Agencias de Área INDAP | Catastro oficial y coordinación de apoyo | Proceso humano y presencial; Yunta prepara, no valida |
| [FireGuard internacional](https://fireguardemergency.app/) | Mapa, clima, alertas y SOS en varios idiomas | Información de emergencia, no expediente de daño agrícola |
| FireGuard previo del autor | MVP de focos, clima y coordinación comunitaria | Sin backend, voz ni offline completo; licencia AGPL |
| Seguros y Agroseguros | Cobertura y denuncia de siniestro | Solo una minoría de productores tiene seguro |

**Sustituto principal:** cuaderno, fotos en el teléfono, llamadas y visita del técnico. La oportunidad
está en ordenar esa evidencia antes de que se pierda.

### Prevención de incendios

| Producto / sistema | Qué ofrece | Límite |
|---|---|---|
| [AGROMET](https://agrometeorologia.cl/) | Estaciones y datos agroclimáticos | Datos para interpretar, no una acción |
| [Riesgos agrícolas MINAGRI](https://riesgosagricolas.minagri.gob.cl/) | Diagnóstico y riesgo agroclimático | Portal separado de la faena |
| [Visor Chile Preparado](https://www.senapred.cl/visor-chile-preparado/) | Exposición territorial a amenazas | No genera una orden predial |
| [Visor Comunal CONAF](https://www.conaf.cl/presentan-visor-comunal-para-fortalecer-la-prevencion-de-incendios-forestales/) | Planes comunales e historial | Publicado el 2026-12-03; no es un sistema de tareas |
| [FireGuard](https://fireguardemergency.app/) | Mapa, clima, alertas y SOS | Información ciudadana, no expediente agrícola |
| [AiDash](https://www.aidash.com/) | Gestión de vegetación y riesgo para utilities | Enfocado en grandes operadores |
| [Grid Vision / eSmart Systems](https://www.esmartsystems.com/) | Inspección y analítica de redes | No cubre al parcelero pequeño |

La diferencia no puede ser “una app con mapa de focos” ni “el sexto visor”. Debe ser una capa que
convierta la señal en una **orden de mitigación cerrada**, un expediente o una confirmación con
evidencia. Ver [`ejecucion-rural.md`](ejecucion-rural.md).

### Recursos compartidos y cosecha anticipada

| Categoría | Sustitutos | Implicación |
|---|---|---|
| AgroReserve | Arriendo informal, vecinos, cooperativas, maquinaria agrícola | La confianza y el inventario disponible son el producto |
| HarvestGuard | Asesor agronómico, pronóstico, decisión manual del productor | Requiere madurez del cultivo, logística y trabajadores reales |

Son propuestas del equipo, no categorías con un competidor único. Antes de elegirlas hay que verificar
que exista una decisión operativa que hoy se tome tarde y con costo medible.

### Mantención

| Producto | Qué declara | Brecha para el usuario pequeño |
|---|---|---|
| [MaintainX](https://www.getmaintainx.com/industries/agriculture-and-farm-maintenance-software) | Órdenes, activos, repuestos e inventario | Requiere adoptar un CMMS y digitalizar el activo |
| [Fracttal](https://www.fracttal.com/es/fracttal-one) | Gestión de mantenimiento y trazabilidad | Diseñado para operaciones con procesos y datos estructurados |
| [Plantix](https://plantix.net/) | Diagnóstico de cultivos por imagen | Enfermedades de cultivo, no repuestos ni mantención de máquina |

**Sustituto principal:** llamada al mecánico de confianza y búsqueda manual del repuesto.

### Comercialización y compras

| Producto | Qué declara | Implicación |
|---|---|---|
| [PortalAgro](https://portalagro.com/) | Licitaciones, ventas, remates, proveedores y comparación con IA | Ya cubre compras B2B amplias; una capa genérica no diferencia |
| Mundo Rural / ferias / cooperativas | Canales de comercialización y confianza | La logística y el comprador siguen siendo el cuello de botella |
| WhatsApp y llamadas | Coordinación real de pedidos y retiros | Es el competidor que hay que superar en fiabilidad |

## Espacio defendible

Yunta no debe ganar por “usar IA” ni por tener un chat. Debe ganar por:

1. un usuario concreto que hoy no tiene sistema;
2. un canal que ya sabe usar;
3. una acción final que antes requería varias llamadas o visitas;
4. funcionamiento cuando la red falla;
5. procedencia y límites visibles;
6. una interfaz que un adulto mayor puede completar con ayuda mínima.

## Advertencias

- No afirmar que una institución es competencia, aliada o cliente sin fuente.
- No copiar textos, imágenes, marcas o código de estos productos.
- No usar sus métricas de marketing como evidencia de impacto.
- No afirmar que una función existe solo porque aparece en una landing page; verificar con una prueba.
- No afirmar que “nadie” combina estas funciones ni que una ventaja de canal es única.
- No atribuir precios a un competidor sin una fuente pública o una cotización autorizada.
- No declarar compatibilidad con un ERP o una nómina sin haber probado su formato de importación.

# Competencia y sustitutos

> Consulta de sitios el 2026-12-05. Las funciones son las **declaradas por cada producto**; no se
> auditó su funcionamiento, cobertura, precios, seguridad ni resultados. Los sustitutos incluyen
> procesos manuales, porque muchas veces compiten mejor que un software nuevo.

## Mapa por candidato

| Candidato | Competidores / sustitutos | Diferenciación necesaria |
|---|---|---|
| Recuperación agrícola | INDAP/municipio, FAS presencial, formularios, apps de emergencia, FireGuard | De daño disperso a expediente preparado, entregado y con estado |
| Empleo estacional | BNE/Empleo Agro, AgroJob, TempChile, Ganaz, Seso, OMIL, WhatsApp | Voz + offline + confirmación/asistencia, no otro portal |
| Prevención de incendios | CONAF/municipio, FireGuard, AiDash, Grid Vision | Orden de mitigación cerrada con evidencia, no mapa o alerta |
| Mantención | MaintainX, Fracttal, Plantix, catálogos, teléfono | Activo acotado + manual offline + repuesto/orden |
| Comercialización | PortalAgro, Mundo Rural, cooperativas, WhatsApp | Lote colectivo por voz + despacho real |
| Abastecimiento | WhatsApp, PortalAgro, marketplaces, catálogos | Requerimiento normalizado + confirmación de proveedor |

## Detalle

### Empleo agrícola

| Producto | Qué declara | Implicación para Yunta |
|---|---|---|
| [BNE — Portal Empleo Agro](https://www.bne.cl/feria-laboral/portalagro) | Canal público gratuito para publicar y buscar empleo del campo | No inventar una integración; la página consultada no mostraba ofertas |
| [AgroJob](https://www.agrojob.cl/) | App de ofertas, mapa, CV, práctica de entrevista por voz y clima | La voz como entrenamiento ya existe; hay que resolver operación y offline |
| [TempChile](https://trabajoestacional.com/) | MVP de matching, contrato digital y pagos seguros | Declara una visión amplia; su diferenciación real no está auditada |
| [Ganaz](https://www.ganaz.com/) | Onboarding, mensajería multilingüe, textos y tarjetas de pago | Referencia internacional; requiere internet para onboarding |
| [Seso](https://www.sesolabor.com/) | H-2A, onboarding, nómina y firma por SMS/WhatsApp | Fuerte en back office; mercado y regulación distintos a Chile |

**Sustituto principal:** el boca a boca y los grupos de WhatsApp locales. Una solución debe ser más
confiable que el contacto de confianza, no solo más moderna.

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

- [FireGuard](https://fireguardemergency.app/): inteligencia de incendios para ciudadanos y viajeros.
- [AiDash](https://www.aidash.com/): gestión de vegetación y riesgo para utilities.
- [Grid Vision / eSmart Systems](https://www.esmartsystems.com/): inspección y analítica para redes
  eléctricas.
- Reporte a CONAF, municipios, SEC y empresas eléctricas según el caso.

La diferencia no puede ser “una app con mapa de focos”. Debe ser el cierre operativo para actores
pequeños que hoy no tienen sistema de órdenes.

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

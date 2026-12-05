# Cross-check de FireGuard

> Auditoría de solo lectura del MVP local de FireGuard realizada para Track 4. Este documento resume
> hallazgos técnicos y decisiones de reutilización. No distribuye código de FireGuard.

## Qué era FireGuard

Un MVP frontend para visualizar focos de calor, enriquecerlos con clima, calcular un nivel de riesgo,
mostrar un mapa Leaflet y registrar personas o puntos de ayuda. Usaba JavaScript, Vite, una PWA
básica y clientes para NASA FIRMS, Open-Meteo y Zavu.

## Qué se encontró

| Área | Estado observado |
|---|---|
| Fuentes | Integraciones escritas para FIRMS y Open-Meteo; fallback a datos demo |
| “Tiempo real” | Carga inicial; sin polling, streaming ni actualización periódica |
| Offline | PWA instalable y caché básica; sin teselas offline, cola de salida ni sincronización |
| Persistencia | `localStorage`; IndexedDB estaba instalado pero no se usaba |
| Voz | Inexistente |
| Backend | Inexistente |
| Alertas | Envío manual por Zavu; la interfaz decía SMS pero el canal codificado era WhatsApp |
| Riesgo | Heurística de humedad, temperatura y viento; no un modelo validado |
| Robustez | Registro de puntos de ayuda con error de renderizado; estado restaurado sin repintar listas |
| Seguridad | Interpolación de texto en HTML y datos personales en almacenamiento local |
| Licencia | AGPL-3.0 |

## Lecciones reutilizables

### Sí reutilizar como concepto

- Separar cliente de datos, cálculo y presentación.
- Cachear consultas cercanas y mostrar la antigüedad del dato.
- Usar Leaflet solo cuando el mapa aporta a una decisión.
- Registrar una PWA con una estrategia de almacenamiento explícita.
- Tener un modo demo, pero identificarlo de forma inequívoca.

### No copiar

- El score de riesgo como si fuera evaluación agrícola.
- El dashboard de focos, ayuda y personas.
- La persistencia exclusiva en `localStorage`.
- El estado global mutable y el renderizado por `innerHTML`.
- La simulación silenciosa de éxito.
- El service worker como prueba de offline.

## Qué debe construir Yunta

- Outbox en IndexedDB con estados, reintentos e idempotencia.
- Captura de audio, foto y GPS con consentimiento.
- Backend autenticado y separación de secretos.
- Procedencia de datos: fuente, fecha, estado y caché.
- Interfaz de expediente, orden o confirmación, no un mapa como producto.
- Pruebas de modo avión, reconexión y conflicto.
- Voz con fallback local o telefónico; no prometer voz cloud sin red.

## Licencia y nombre

FireGuard está bajo **AGPL-3.0**. Copiar o adaptar su código obliga a revisar las condiciones de
distribución y de ofrecer el código a usuarios de un servicio en red. Yunta usa MIT y no incorpora
código de FireGuard.

Además, existe un producto internacional llamado FireGuard con mapa, clima y SOS. Yunta necesita una
identidad y un flujo propios; no debe presentarse como una versión agrícola de esa app.

## Conclusión

FireGuard sirve como antecedente de aprendizaje y como fuente de patrones de integración. No sirve
como base arquitectónica para un producto offline-first ni como código a clonar sin cumplir AGPL.

Referencias internas: [`investigacion-chile.md`](investigacion-chile.md),
[`offline-internacional.md`](offline-internacional.md), [`../decisions/0001-base-publica.md`](../decisions/0001-base-publica.md).

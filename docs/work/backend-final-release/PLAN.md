# Plan de cierre técnico del backend

- Rama local `fix/ultimoms-fixes-definito` desde `18cc436`, con integración local de `origin/develop` en `088a27e`.
- Responsables por rol: Backend, investigación de operaciones y QA.
- Objetivo: incluir transporte para nuevas faenas, Proof QR/OTP, dashboard y evidencia reproducible de la regresión.

| Unidad | Criterio verificable |
|---|---|
| Transporte DEF-04 | Crear una faena por HTTP, configurar transporte, publicar términos, despachar, competir por cupo y recuperar sobre la misma faena. Mantener referencias históricas. |
| Proof DEF-02 | Emisión, revocación y validación aisladas por participante, tenant, asignación y evento. Verificar expiración, reuso, concurrencia, límites manuales, estado bilateral y pasaporte. |
| Dashboard DEF-03 | Lectura transaccional aditiva, métricas con denominadores explícitos y procedencia. |
| Resiliencia | Actualización de SQLite sobre esquemas previos, outbox sin duplicar intentos ambiguos, revocación de sesión y arranque con volumen. |
| Optimización | Comparar F05, F07 y What-If con datos sintéticos en cuatro tamaños. Medir presupuestos y validar restricciones de las soluciones devueltas. |
| Proveedores | Verificar capacidades, ejecutar corpus y smoke contra Railway con cuentas sintéticas autorizadas y registrar métricas comparables. |
| Entrega | Suite completa, Docker, OpenAPI, contratos y evidencia. La promoción a ramas compartidas se coordina por separado. |

El trabajo excluye cambios de frontend, nuevos servicios, reformulación de objetivos, gobierno
documental, KYC y cambios al experimento F15. Las banderas operacionales de Railway se rigen por
las autorizaciones del equipo y los ADR vigentes.

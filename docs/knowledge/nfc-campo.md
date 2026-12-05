# NFC como interfaz física en terreno

> Canal complementario aportado por el equipo. NFC no es conectividad: es un disparador físico que
> puede abrir una experiencia en el teléfono. Su disponibilidad depende del dispositivo, el navegador
> y la aplicación; debe probarse antes de prometerlo.

## Por qué puede servir

NFC reduce decisiones y escritura. Un tag puede representar un lugar, un activo o una acción:

| Tag | Al tocarlo | Uso |
|---|---|---|
| Entrada del predio | Abre reporte de novedad | Evita buscar la app y la parcela |
| Bomba o generador | Abre ficha, manual y bitácora | Mantención sin teclado |
| Punto de encuentro | Muestra instrucciones y confirma presencia | Evacuación o cuadrilla |
| Bus de traslado | Confirma llegada/salida | Asistencia de temporada |
| Medidor o sensor | Abre lectura y alerta | Inspección rural |

Es especialmente útil para demo y para usuarios que no navegan menús, porque convierte un objeto
físico en una acción concreta.

## Límites técnicos

- Un tag pasivo no transmite a la nube: solo entrega un identificador o URL al teléfono.
- Sin conexión, el teléfono necesita la aplicación y el contenido ya almacenados.
- No todos los teléfonos o navegadores permiten leer/escribir NFC.
- Un tag puede copiarse o retirarse; no es autenticación segura por sí solo.
- La etiqueta debe ser visible, resistente y reemplazable.
- La acción debe seguir siendo posible por voz, SMS o código si NFC falla.

## Reglas de seguridad

- No almacenar secretos, RUT, claves, datos médicos ni información personal en el tag.
- El tag identifica un recurso; el backend valida permisos y estado.
- Firmar o validar el payload cuando exista backend.
- No usar NFC como prueba única de presencia ni de identidad.
- Confirmar acciones irreversibles en pantalla o por voz.
- Permitir desactivar un tag perdido.
- Registrar quién lo usó solo si es necesario y con consentimiento.

## Demo práctica sugerida

1. Preparar tres tags: **Parcela Norte**, **Bomba de agua** y **Punto de encuentro**.
2. En modo avión, tocar “Parcela Norte”; la app abre un reporte con ubicación y contexto precargados.
3. Dictar una observación y capturar una foto.
4. Mostrar la cola local con estado pendiente.
5. Recuperar conexión y sincronizar.
6. Tocar “Bomba de agua” y abrir un manual o bitácora cacheada.
7. Ver en el panel la evidencia y la acción creada.

La demo debe explicar que el tag no envía nada por sí mismo: dispara la app; la app y el backend hacen
el trabajo.

## Cuándo usarlo

- Cuando el usuario ya tiene un teléfono compatible.
- Cuando el objeto físico es estable y claramente rotulado.
- Cuando reduce pasos frente a voz, SMS o código.
- Como complemento de accesibilidad, no como único canal.

## Cuándo no usarlo

- Como sustituto de conectividad.
- Como identificación oficial.
- Como mecanismo de emergencia exclusivo.
- Si el tag puede quedar en un lugar público y disparar una acción sensible.
- Si el equipo no puede probarlo con el dispositivo de la demo.

## Verificación antes de incluirlo

- [ ] Probar lectura NFC en el teléfono y navegador exactos de la demo.
- [ ] Probar con pantalla bloqueada, app cerrada y modo avión.
- [ ] Verificar que el enlace funciona sin red si el contenido está cacheado.
- [ ] Probar un tag desconocido y uno retirado.
- [ ] Confirmar que no hay datos sensibles en el tag.
- [ ] Tener un fallback visible: botón, voz, SMS o código.

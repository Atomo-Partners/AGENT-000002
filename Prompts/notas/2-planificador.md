# Notas del prompt del planificador

## v1.8 (2026-12-01)

Cambio pedido para el punto 3 de `PROPUESTA_COMENTARIOS_2026-12-01.md` (dejar explícita en el memo la decisión de la métrica ancla). La v1.7 está en `prompts/Old/prompt_planificador_v1.7.md`.

- Fase 3, decisión 1: el planificador deja escritas las métricas que consideró y descartó (`alternativas_descartadas`) y por qué eligió el año base (`anio_y_por_que`).
- Esquema de salida: `decisiones.metrica_ancla` suma esos dos campos. No son obligatorios en `Validar_planificacion` del Logic App: un plan sin ellos sigue pasando y el memo usa solo la justificación.

# Componentes del backend

[Proyecto](../../README.md) · [Backend](../backend.md) · [Flujo](flujo.md)

| Componente | Archivos y responsabilidad |
| --- | --- |
| **API HTTP** | [urls.py](../../backend/api/urls.py) enruta, [views.py](../../backend/api/views.py) llama al servicio, [serializers.py](../../backend/api/serializers.py) valida entradas y [projections.py](../../backend/api/projections.py) define los campos de salida. |
| **Identidad** | [authentication.py](../../backend/api/authentication.py) valida el token de Supabase y entrega el identificador `sub` a Django. |
| **Validación de jugadas** | [moves.py](../../backend/api/sessions/moves.py) comprueba fase, turno y fin de ronda antes de invocar el motor. [transactions.py](../../backend/api/sessions/transactions.py) comprueba acceso y revisión bajo bloqueo. |
| **Motores de juego** | [engines.py](../../backend/api/engines.py) resuelve motor por juego y versión. [games/](../../backend/api/games/) contiene las reglas de Memoria y 4 en Línea. |
| **Persistencia** | [models.py](../../backend/api/models.py) define las tablas PostgreSQL. [sessions/](../../backend/api/sessions/) coordina ingreso, rondas, ciclo de vida y vistas públicas. |
| **Perfiles** | [profiles/service.py](../../backend/api/profiles/service.py) guarda preferencias y acredita puntos al perfil asociado al `sub`. |

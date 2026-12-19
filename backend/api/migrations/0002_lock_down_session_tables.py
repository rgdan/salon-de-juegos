"""Cierra las tablas de sesion a la API de datos de Supabase.

Supabase expone por defecto las tablas del esquema `public` a los roles `anon` y
`authenticated` (llave publica). Estas tablas guardan el estado PRIVADO de las
partidas (por ejemplo el orden real de las cartas de Memoria), asi que:

- se activa Row Level Security SIN politicas: esos roles no ven ninguna fila;
- se les revocan los permisos de tabla como segunda barrera.

Django se conecta con el rol `postgres`, que ignora RLS, y sigue funcionando.
En un Postgres sin esos roles solo se activa RLS, que no afecta a quien duena la tabla.
"""

from django.db import migrations

TABLES = ("api_gamesession", "api_sessionparticipant", "api_gameround")
PUBLIC_ROLES = ("anon", "authenticated")


def lock_down(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT rolname FROM pg_roles WHERE rolname = ANY(%s)", [list(PUBLIC_ROLES)])
        roles = [row[0] for row in cursor.fetchall()]
    for table in TABLES:
        name = schema_editor.quote_name(table)
        schema_editor.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
        for role in roles:
            schema_editor.execute(f"REVOKE ALL ON TABLE {name} FROM {schema_editor.quote_name(role)}")


def unlock(apps, schema_editor):
    # Solo se revierte RLS; los permisos revocados no se devuelven a roles publicos a proposito.
    if schema_editor.connection.vendor != "postgresql":
        return
    for table in TABLES:
        schema_editor.execute(f"ALTER TABLE {schema_editor.quote_name(table)} DISABLE ROW LEVEL SECURITY")


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(lock_down, unlock),
    ]

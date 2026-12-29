"""RLS y permisos protegen el estado privado frente a los roles públicos de Supabase.
Django conserva el acceso mediante su conexión PostgreSQL como propietario de las tablas."""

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
    # La reversión desactiva RLS sin devolver permisos a los roles públicos.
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

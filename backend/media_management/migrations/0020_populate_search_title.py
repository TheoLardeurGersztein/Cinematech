import unicodedata

from django.db import migrations


def _normalize(value):
    decomposed = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def populate(apps, schema_editor):
    for name in ("Movie", "Series"):
        model = apps.get_model("media_management", name)
        for obj in model.objects.all().iterator():
            model.objects.filter(pk=obj.pk).update(search_title=_normalize(obj.title))


class Migration(migrations.Migration):
    dependencies = [("media_management", "0019_catalog_metadata")]

    operations = [migrations.RunPython(populate, migrations.RunPython.noop)]

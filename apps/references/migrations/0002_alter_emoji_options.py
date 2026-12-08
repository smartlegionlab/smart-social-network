from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('references', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='emoji',
            options={'ordering': ['description', 'id'], 'verbose_name': 'Emoji', 'verbose_name_plural': 'Emojis'},
        ),
    ]

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='siteconfig',
            name='telegram_bot_token',
        ),
        migrations.RemoveField(
            model_name='siteconfig',
            name='telegram_bot_url',
        ),
    ]

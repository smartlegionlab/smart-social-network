from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0003_user_backup_codes_user_is_email_verified_and_more'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='user',
            name='telegram_chat_id',
        ),
    ]

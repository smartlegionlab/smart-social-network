from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('smart_password_manager', '0002_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='smartpassword',
            old_name='login',
            new_name='description',
        ),
        migrations.AlterField(
            model_name='smartpassword',
            name='description',
            field=models.CharField(max_length=255, verbose_name='description'),
        ),
        migrations.AlterField(
            model_name='smartpassword',
            name='length',
            field=models.PositiveSmallIntegerField(default=16),
        ),
    ]

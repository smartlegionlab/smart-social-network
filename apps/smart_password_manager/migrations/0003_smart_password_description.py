from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('smart_password_manager', '0002_initial'),
    ]

    operations = [
        migrations.RemoveIndex(
            model_name='smartpassword',
            name='smart_passw_user_id_4dadb3_idx',
        ),
        migrations.RemoveIndex(
            model_name='smartpassword',
            name='smart_passw_public__129289_idx',
        ),
        migrations.RemoveIndex(
            model_name='smartpassword',
            name='smart_passw_login_9cfeb5_idx',
        ),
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
        migrations.AddIndex(
            model_name='smartpassword',
            index=models.Index(fields=['user', 'created_at'], name='smart_pass_user_created_idx'),
        ),
        migrations.AddIndex(
            model_name='smartpassword',
            index=models.Index(fields=['public_key'], name='smart_pass_public_key_idx'),
        ),
        migrations.AddIndex(
            model_name='smartpassword',
            index=models.Index(fields=['description'], name='smart_pass_descr_idx'),
        ),
    ]

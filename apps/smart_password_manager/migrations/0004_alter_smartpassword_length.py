import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('smart_password_manager', '0003_smart_password_description'),
    ]

    operations = [
        migrations.AlterField(
            model_name='smartpassword',
            name='length',
            field=models.PositiveSmallIntegerField(default=16, validators=[django.core.validators.MinValueValidator(12, message='Password length must be at least 12 characters'), django.core.validators.MaxValueValidator(100, message='Password length cannot exceed 100 characters')]),
        ),
    ]
